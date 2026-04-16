from dataclasses import dataclass

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from linkagent.db import Base
from linkagent.approval_processor import ReplyDecision
from linkagent.drafting import DraftPackage
from linkagent.models import ApprovalDecision, DraftStatus
from linkagent.orchestrator import Orchestrator
from linkagent.publisher import PublishResult
from linkagent.repository import Repository
from linkagent.scoring import IdeaScore
from linkagent.sources.base import IdeaCandidate


@pytest.fixture
def session():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)

    with Session() as db_session:
        yield db_session


class FakeResearchService:
    def collect(self, sources):
        return [
            IdeaCandidate(
                title="AI review quality",
                source_url="https://example.com/idea",
                source_name="Hacker News",
                summary="Trade-offs in AI-assisted review.",
            )
        ]


class FakeScoringService:
    def score(self, idea):
        return IdeaScore(total=4.0, rationale="Strong discussion potential.")


class FakeDraftingService:
    def draft(self, title, summary):
        return DraftPackage(
            primary="Primary draft",
            alternates=["Alt one", "Alt two"],
            discussion_prompt="What are you seeing on your team?",
        )


class FakeMailer:
    def __init__(self):
        self.sent = []

    def send_draft_approval(self, token, primary, alternates):
        self.sent.append(
            {"token": token, "primary": primary, "alternates": alternates}
        )


class FakeApprovalProcessor:
    def __init__(self, decisions=None):
        self.decisions = decisions or []

    def fetch_reply_decisions(self):
        return self.decisions


class FakePublisher:
    def __init__(self, result=None):
        self.result = result or PublishResult(status="published", post_url="https://example.com/post")
        self.published_bodies = []

    def publish(self, body):
        self.published_bodies.append(body)
        return self.result


@dataclass
class FakeServices:
    research: FakeResearchService
    scoring: FakeScoringService
    drafting: FakeDraftingService
    mailer: FakeMailer
    approval_processor: FakeApprovalProcessor
    publisher: FakePublisher
    sources: list[str]


def test_run_once_creates_pending_approval_draft(session):
    services = FakeServices(
        research=FakeResearchService(),
        scoring=FakeScoringService(),
        drafting=FakeDraftingService(),
        mailer=FakeMailer(),
        approval_processor=FakeApprovalProcessor(),
        publisher=FakePublisher(),
        sources=["hacker_news"],
    )

    result = Orchestrator(services, session).run_once()
    draft = Repository(session).list_pending_drafts()[0]

    assert result.ideas_found == 1
    assert result.drafts_created == 1
    assert result.emails_sent == 1
    assert draft.approval_token == services.mailer.sent[0]["token"]


def test_process_approvals_marks_matching_draft_approved(session):
    services = FakeServices(
        research=FakeResearchService(),
        scoring=FakeScoringService(),
        drafting=FakeDraftingService(),
        mailer=FakeMailer(),
        approval_processor=FakeApprovalProcessor(
            [ReplyDecision(token="abc123", action="approve")]
        ),
        publisher=FakePublisher(),
        sources=["hacker_news"],
    )
    repo = Repository(session)
    idea = repo.create_idea("AI review quality", "https://example.com/idea")
    draft = repo.create_draft(
        idea_id=idea.id,
        body="Primary draft",
        status=DraftStatus.PENDING_APPROVAL,
        approval_token="abc123",
    )
    session.commit()

    result = Orchestrator(services, session).process_approvals()
    updated = repo.get_draft(draft.id)

    assert result.approvals_recorded == 1
    assert updated.status == DraftStatus.APPROVED
    assert updated.approvals[0].decision == ApprovalDecision.APPROVE
    assert updated.approval_token is None


def test_process_approvals_does_not_duplicate_same_reply(session):
    decisions = [ReplyDecision(token="abc123", action="approve")]
    services = FakeServices(
        research=FakeResearchService(),
        scoring=FakeScoringService(),
        drafting=FakeDraftingService(),
        mailer=FakeMailer(),
        approval_processor=FakeApprovalProcessor(decisions),
        publisher=FakePublisher(),
        sources=["hacker_news"],
    )
    repo = Repository(session)
    idea = repo.create_idea("AI review quality", "https://example.com/idea")
    repo.create_draft(
        idea_id=idea.id,
        body="Primary draft",
        status=DraftStatus.PENDING_APPROVAL,
        approval_token="abc123",
    )
    session.commit()

    orchestrator = Orchestrator(services, session)
    first = orchestrator.process_approvals()
    second = orchestrator.process_approvals()

    assert first.approvals_recorded == 1
    assert second.approvals_recorded == 0


def test_publish_approved_creates_post_and_updates_status(session):
    services = FakeServices(
        research=FakeResearchService(),
        scoring=FakeScoringService(),
        drafting=FakeDraftingService(),
        mailer=FakeMailer(),
        approval_processor=FakeApprovalProcessor(),
        publisher=FakePublisher(
            PublishResult(status="published", post_url="https://example.com/post")
        ),
        sources=["hacker_news"],
    )
    repo = Repository(session)
    idea = repo.create_idea("AI review quality", "https://example.com/idea")
    draft = repo.create_draft(
        idea_id=idea.id,
        body="Primary draft",
        status=DraftStatus.APPROVED,
    )
    session.commit()

    result = Orchestrator(services, session).publish_approved()
    updated = repo.get_draft(draft.id)

    assert result.posts_created == 1
    assert result.published == 1
    assert updated.status == DraftStatus.PUBLISHED
    assert updated.posts[0].post_url == "https://example.com/post"


def test_publish_approved_allows_live_publish_after_dry_run(session):
    services = FakeServices(
        research=FakeResearchService(),
        scoring=FakeScoringService(),
        drafting=FakeDraftingService(),
        mailer=FakeMailer(),
        approval_processor=FakeApprovalProcessor(),
        publisher=FakePublisher(PublishResult(status="dry_run")),
        sources=["hacker_news"],
    )
    repo = Repository(session)
    idea = repo.create_idea("AI review quality", "https://example.com/idea")
    draft = repo.create_draft(
        idea_id=idea.id,
        body="Primary draft",
        status=DraftStatus.APPROVED,
    )
    session.commit()

    first = Orchestrator(services, session).publish_approved()
    assert first.dry_runs == 1

    services.publisher = FakePublisher(
        PublishResult(status="published", post_url="https://example.com/post")
    )
    second = Orchestrator(services, session).publish_approved()
    updated = repo.get_draft(draft.id)

    assert second.published == 1
    assert updated.status == DraftStatus.PUBLISHED
