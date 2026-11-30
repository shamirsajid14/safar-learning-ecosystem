import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base

# Adult- or pattern-sourced inputs the plan engine reads alongside skill scores
# (decision log 2026-10-19). Week-1 speech audio is captured but not scored, and sensory
# comfort is no longer a score, so these are the only paths into speech_language and
# routine_sensory:
#
# - speech_concern: raised by a guardian or teacher; fires `speech_need` only once a human
#   reviewer confirms it (rule #8). Low speech_perception never stands in for it.
# - sensory_need: from a guardian or therapist (the input is itself the human action, so
#   it is confirmed on arrival), or an app-detected comfort pattern that a human confirms.
#
# Never an onboarding question (rule #10): these arrive later, optionally.
SUPPORT_SIGNAL_KINDS = ("speech_concern", "sensory_need")
SUPPORT_SIGNAL_ORIGINS = ("guardian", "teacher", "therapist", "app_pattern")
SUPPORT_SIGNAL_STATUSES = ("pending_review", "confirmed", "dismissed")
ALLOWED_ORIGINS: dict[str, tuple[str, ...]] = {
    "speech_concern": ("guardian", "teacher"),
    "sensory_need": ("guardian", "therapist", "app_pattern"),
}


def _in(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN (" + ", ".join(f"'{v}'" for v in values) + ")"


class SupportSignal(Base):
    __tablename__ = "support_signals"
    __table_args__ = (
        CheckConstraint(_in("kind", SUPPORT_SIGNAL_KINDS), name="ck_support_signals_kind"),
        CheckConstraint(_in("origin", SUPPORT_SIGNAL_ORIGINS), name="ck_support_signals_origin"),
        CheckConstraint(_in("status", SUPPORT_SIGNAL_STATUSES), name="ck_support_signals_status"),
        CheckConstraint(
            " OR ".join(
                f"(kind = '{kind}' AND {_in('origin', origins)})"
                for kind, origins in ALLOWED_ORIGINS.items()
            ),
            name="ck_support_signals_kind_origin",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    child_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("children.id", ondelete="CASCADE"), index=True
    )
    kind: Mapped[str] = mapped_column(String, index=True)
    origin: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String, default="pending_review")
    # Who raised it. Nullable until auth lands (roles are stubbed open), and for app_pattern.
    submitted_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    # For app_pattern: the events/rule that produced it (rule #7). For adults: free details.
    evidence: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    reviewer_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
