import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    SmallInteger,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class TutorTurn(Base):
    """Every message in a tutor conversation, the child's and the tutor's (rule #7).

    D8 (2026-10-26): the model provider keeps nothing (zero data retention), so this table
    is the only record of what was said. It is readable by the admin team only: a child's
    disclosure must never be shown to a guardian who may be the person they disclosed
    about (decision log 2026-10-05).

    For tutor turns, `handled_by` says whether the reply came from the model ("model") or
    a fixed safe template ("template:<name>"), and `safety` holds the input screen and
    the output check behind it.
    """

    __tablename__ = "tutor_turns"
    __table_args__ = (
        CheckConstraint("speaker IN ('child', 'tutor')", name="ck_tutor_turns_speaker"),
        CheckConstraint(
            "review_rating IS NULL OR review_rating BETWEEN 1 AND 5",
            name="ck_tutor_turns_review_rating",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    child_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("children.id", ondelete="CASCADE"), index=True
    )
    conversation_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), index=True)
    module: Mapped[str | None] = mapped_column(String, nullable=True)
    speaker: Mapped[str] = mapped_column(String)
    text: Mapped[str] = mapped_column(Text)
    language: Mapped[str] = mapped_column(String)
    handled_by: Mapped[str | None] = mapped_column(String, nullable=True)
    model: Mapped[str | None] = mapped_column(String, nullable=True)
    prompt_version: Mapped[str | None] = mapped_column(String, nullable=True)
    safety: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    input_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    output_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    # Adult-trial review of a tutor reply (decision log 2026-09-29: adults before children).
    review_rating: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    review_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
