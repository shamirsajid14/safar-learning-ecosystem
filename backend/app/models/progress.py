import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, func, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Recheck(Base):
    """A scheduled progress check (decision log 2026-10-05: every 6 weeks). The child
    replays the repeated week-1 tasks; scores are then recomputed against the child's own
    baseline (rule #3) and the plan regenerated."""

    __tablename__ = "rechecks"
    __table_args__ = (
        Index(
            "ix_rechecks_one_open_per_child",
            "child_id",
            unique=True,
            postgresql_where=text("completed_at IS NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    child_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("children.id", ondelete="CASCADE"), index=True
    )
    sequence: Mapped[int] = mapped_column(Integer)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class GuardianNotice(Base):
    """A learning-struggle notice for the guardian (decision log 2026-10-05): sent only
    after the app has already eased off and tried again, and worded as an area to
    practise, never a label (rule #1). Safety concerns never become notices; they go to
    the owner's team as safety flags."""

    __tablename__ = "guardian_notices"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    child_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("children.id", ondelete="CASCADE"), index=True
    )
    kind: Mapped[str] = mapped_column(String)
    activity: Mapped[str] = mapped_column(String)
    area: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
