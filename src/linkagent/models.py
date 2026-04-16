from datetime import UTC, datetime
from enum import Enum

from sqlalchemy import DateTime, Enum as SqlEnum, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from linkagent.db import Base


class DraftStatus(str, Enum):
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    REJECTED = "rejected"
    PUBLISHED = "published"


class ApprovalDecision(str, Enum):
    APPROVE = "approve"
    REJECT = "reject"
    REWRITE = "rewrite"


def utc_now() -> datetime:
    return datetime.now(UTC)


class Idea(Base):
    __tablename__ = "ideas"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(255))
    source_url: Mapped[str] = mapped_column(String(1024), unique=True)
    summary: Mapped[str] = mapped_column(Text(), default="")
    source_name: Mapped[str] = mapped_column(String(255), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    drafts: Mapped[list["Draft"]] = relationship(back_populates="idea")


class Draft(Base):
    __tablename__ = "drafts"

    id: Mapped[int] = mapped_column(primary_key=True)
    idea_id: Mapped[int] = mapped_column(ForeignKey("ideas.id"))
    body: Mapped[str] = mapped_column(Text())
    approval_token: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)
    status: Mapped[DraftStatus] = mapped_column(SqlEnum(DraftStatus))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    idea: Mapped[Idea] = relationship(back_populates="drafts")
    approvals: Mapped[list["Approval"]] = relationship(back_populates="draft")
    posts: Mapped[list["Post"]] = relationship(back_populates="draft")


class Approval(Base):
    __tablename__ = "approvals"

    id: Mapped[int] = mapped_column(primary_key=True)
    draft_id: Mapped[int] = mapped_column(ForeignKey("drafts.id"))
    decision: Mapped[ApprovalDecision] = mapped_column(SqlEnum(ApprovalDecision))
    updated_body: Mapped[str | None] = mapped_column(Text(), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    draft: Mapped[Draft] = relationship(back_populates="approvals")


class Post(Base):
    __tablename__ = "posts"

    id: Mapped[int] = mapped_column(primary_key=True)
    draft_id: Mapped[int] = mapped_column(ForeignKey("drafts.id"))
    body: Mapped[str] = mapped_column(Text())
    post_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    publish_status: Mapped[str] = mapped_column(String(64), default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    draft: Mapped[Draft] = relationship(back_populates="posts")


class LearningSignal(Base):
    __tablename__ = "learning_signals"

    id: Mapped[int] = mapped_column(primary_key=True)
    topic_key: Mapped[str] = mapped_column(String(255), default="")
    hook_key: Mapped[str] = mapped_column(String(255), default="")
    metric_name: Mapped[str] = mapped_column(String(255))
    metric_value: Mapped[float] = mapped_column(Float(), default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
