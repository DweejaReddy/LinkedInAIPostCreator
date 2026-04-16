from sqlalchemy import select
from sqlalchemy.orm import Session

from linkagent.models import (
    Approval,
    ApprovalDecision,
    Draft,
    DraftStatus,
    Idea,
    LearningSignal,
    Post,
)


class Repository:
    def __init__(self, session: Session):
        self.session = session

    def create_idea(
        self,
        title: str,
        source_url: str,
        summary: str = "",
        source_name: str = "",
    ) -> Idea:
        idea = Idea(
            title=title,
            source_url=source_url,
            summary=summary,
            source_name=source_name,
        )
        self.session.add(idea)
        self.session.flush()
        self.session.refresh(idea)
        return idea

    def create_draft(
        self,
        idea_id: int,
        body: str,
        status: DraftStatus = DraftStatus.PENDING_APPROVAL,
        approval_token: str | None = None,
    ) -> Draft:
        draft = Draft(
            idea_id=idea_id,
            body=body,
            status=status,
            approval_token=approval_token,
        )
        self.session.add(draft)
        self.session.flush()
        self.session.refresh(draft)
        return draft

    def list_pending_drafts(self) -> list[Draft]:
        statement = select(Draft).where(Draft.status == DraftStatus.PENDING_APPROVAL)
        return list(self.session.scalars(statement))

    def get_draft(self, draft_id: int) -> Draft | None:
        statement = select(Draft).where(Draft.id == draft_id)
        return self.session.scalar(statement)

    def get_draft_by_approval_token(self, approval_token: str) -> Draft | None:
        statement = select(Draft).where(Draft.approval_token == approval_token)
        return self.session.scalar(statement)

    def update_draft_status(self, draft_id: int, status: DraftStatus) -> Draft:
        draft = self.session.get(Draft, draft_id)
        if draft is None:
            raise ValueError(f"Unknown draft id: {draft_id}")

        draft.status = status
        self.session.flush()
        self.session.refresh(draft)
        return draft

    def clear_draft_approval_token(self, draft_id: int) -> Draft:
        draft = self.session.get(Draft, draft_id)
        if draft is None:
            raise ValueError(f"Unknown draft id: {draft_id}")

        draft.approval_token = None
        self.session.flush()
        self.session.refresh(draft)
        return draft

    def create_approval(
        self,
        draft_id: int,
        decision: ApprovalDecision,
        updated_body: str | None = None,
    ) -> Approval:
        approval = Approval(
            draft_id=draft_id,
            decision=decision,
            updated_body=updated_body,
        )
        self.session.add(approval)
        self.session.flush()
        self.session.refresh(approval)
        return approval

    def create_post(
        self,
        draft_id: int,
        body: str,
        publish_status: str = "pending",
        post_url: str | None = None,
    ) -> Post:
        post = Post(
            draft_id=draft_id,
            body=body,
            publish_status=publish_status,
            post_url=post_url,
        )
        self.session.add(post)
        self.session.flush()
        self.session.refresh(post)
        return post

    def create_learning_signal(
        self,
        metric_name: str,
        metric_value: float,
        topic_key: str = "",
        hook_key: str = "",
    ) -> LearningSignal:
        signal = LearningSignal(
            metric_name=metric_name,
            metric_value=metric_value,
            topic_key=topic_key,
            hook_key=hook_key,
        )
        self.session.add(signal)
        self.session.flush()
        self.session.refresh(signal)
        return signal

    def list_publishable_drafts(self) -> list[Draft]:
        statement = (
            select(Draft)
            .where(Draft.status == DraftStatus.APPROVED)
            .where(~Draft.posts.any(Post.publish_status == "published"))
        )
        return list(self.session.scalars(statement))
