from uuid import uuid4

from pydantic import BaseModel

from linkagent.models import ApprovalDecision, DraftStatus
from linkagent.repository import Repository


class RunOnceResult(BaseModel):
    ideas_found: int
    drafts_created: int
    emails_sent: int


class ProcessApprovalsResult(BaseModel):
    decisions_found: int
    approvals_recorded: int
    drafts_updated: int


class PublishApprovedResult(BaseModel):
    drafts_considered: int
    posts_created: int
    published: int
    dry_runs: int


class Orchestrator:
    def __init__(self, services, session):
        self.services = services
        self.session = session
        self.repository = Repository(session)

    def run_once(self) -> RunOnceResult:
        ideas = self.services.research.collect(self.services.sources)
        if not ideas:
            return RunOnceResult(ideas_found=0, drafts_created=0, emails_sent=0)

        scored_ideas = [
            (idea, self.services.scoring.score(idea))
            for idea in ideas
        ]
        best_idea, _ = max(scored_ideas, key=lambda item: item[1].total)
        draft_package = self.services.drafting.draft(
            title=best_idea.title,
            summary=best_idea.summary,
        )
        token = uuid4().hex[:8]
        idea_record = self.repository.create_idea(
            title=best_idea.title,
            source_url=best_idea.source_url,
            summary=best_idea.summary,
            source_name=best_idea.source_name,
        )
        self.repository.create_draft(
            idea_id=idea_record.id,
            body=draft_package.primary,
            status=DraftStatus.PENDING_APPROVAL,
            approval_token=token,
        )
        self.services.mailer.send_draft_approval(
            token=token,
            primary=draft_package.primary,
            alternates=draft_package.alternates,
        )
        self.session.commit()
        return RunOnceResult(ideas_found=len(ideas), drafts_created=1, emails_sent=1)

    def process_approvals(self) -> ProcessApprovalsResult:
        decisions = self.services.approval_processor.fetch_reply_decisions()
        approvals_recorded = 0
        drafts_updated = 0

        for decision in decisions:
            draft = self.repository.get_draft_by_approval_token(decision.token)
            if draft is None:
                continue

            action = decision.action.lower()
            if action == "approve":
                approval_decision = ApprovalDecision.APPROVE
                next_status = DraftStatus.APPROVED
            elif action == "rewrite":
                approval_decision = ApprovalDecision.REWRITE
                next_status = DraftStatus.REJECTED
            else:
                approval_decision = ApprovalDecision.REJECT
                next_status = DraftStatus.REJECTED

            self.repository.create_approval(
                draft_id=draft.id,
                decision=approval_decision,
            )
            self.repository.update_draft_status(draft.id, next_status)
            self.repository.clear_draft_approval_token(draft.id)
            approvals_recorded += 1
            drafts_updated += 1

        self.session.commit()
        return ProcessApprovalsResult(
            decisions_found=len(decisions),
            approvals_recorded=approvals_recorded,
            drafts_updated=drafts_updated,
        )

    def publish_approved(self) -> PublishApprovedResult:
        drafts = self.repository.list_publishable_drafts()
        posts_created = 0
        published = 0
        dry_runs = 0

        for draft in drafts:
            result = self.services.publisher.publish(draft.body)
            self.repository.create_post(
                draft_id=draft.id,
                body=draft.body,
                publish_status=result.status,
                post_url=result.post_url,
            )
            posts_created += 1

            if result.status == "published":
                self.repository.update_draft_status(draft.id, DraftStatus.PUBLISHED)
                published += 1
            elif result.status == "dry_run":
                dry_runs += 1

        self.session.commit()
        return PublishApprovedResult(
            drafts_considered=len(drafts),
            posts_created=posts_created,
            published=published,
            dry_runs=dry_runs,
        )
