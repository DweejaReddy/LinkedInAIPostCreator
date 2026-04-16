import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from linkagent.db import Base
from linkagent.models import ApprovalDecision, DraftStatus, Idea
from linkagent.repository import Repository


@pytest.fixture
def session():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)

    with Session() as db_session:
        yield db_session


def test_repository_persists_idea_and_draft(session):
    repo = Repository(session)

    idea = repo.create_idea(
        title="AI code review trade-offs",
        source_url="https://example.com/1",
    )
    draft = repo.create_draft(
        idea_id=idea.id,
        body="Draft text",
        status=DraftStatus.PENDING_APPROVAL,
    )

    assert draft.idea_id == idea.id
    assert repo.list_pending_drafts()[0].id == draft.id


def test_repository_updates_draft_status(session):
    repo = Repository(session)

    idea = repo.create_idea(
        title="Operational trade-offs",
        source_url="https://example.com/2",
    )
    draft = repo.create_draft(
        idea_id=idea.id,
        body="Initial draft",
        status=DraftStatus.PENDING_APPROVAL,
    )

    updated = repo.update_draft_status(draft.id, DraftStatus.APPROVED)

    assert updated.status == DraftStatus.APPROVED


def test_repository_changes_can_be_rolled_back(session):
    repo = Repository(session)

    idea = repo.create_idea(
        title="Rollback-safe idea",
        source_url="https://example.com/3",
    )

    session.rollback()

    assert session.get(Idea, idea.id) is None


def test_repository_creates_related_records(session):
    repo = Repository(session)

    idea = repo.create_idea(
        title="System design debate",
        source_url="https://example.com/4",
    )
    draft = repo.create_draft(
        idea_id=idea.id,
        body="Discussion draft",
        status=DraftStatus.PENDING_APPROVAL,
    )
    approval = repo.create_approval(
        draft_id=draft.id,
        decision=ApprovalDecision.APPROVE,
    )
    post = repo.create_post(
        draft_id=draft.id,
        body="Published body",
        publish_status="published",
        post_url="https://linkedin.example/post/1",
    )
    signal = repo.create_learning_signal(
        metric_name="comment_rate",
        metric_value=0.42,
        topic_key="system-design",
        hook_key="hot-take",
    )

    session.flush()
    session.expire_all()

    loaded_draft = repo.get_draft(draft.id)

    assert loaded_draft.approvals[0].id == approval.id
    assert loaded_draft.posts[0].id == post.id
    assert signal.metric_name == "comment_rate"
