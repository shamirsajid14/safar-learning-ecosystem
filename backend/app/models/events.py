import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base

# Decision log 2026-09-29: every event records who produced it. "game" = the app's
# scripted activities (sent by the client to POST /events/batch). "agent" = the tutor
# agent (written on the server only, with the model and prompt version that produced it).
# Scoring reads game events only; agent events stay provisional until validated against
# therapist/teacher ratings, so an LLM's judgment never silently becomes a skill score.
EVENT_SOURCES = ("game", "agent")


class SignalEvent(Base):
    __tablename__ = "signal_events"
    __table_args__ = (
        CheckConstraint("source IN ('game', 'agent')", name="ck_signal_events_source"),
        CheckConstraint(
            "(source = 'game' AND model IS NULL AND prompt_version IS NULL)"
            " OR (source = 'agent' AND model IS NOT NULL AND prompt_version IS NOT NULL)",
            name="ck_signal_events_agent_provenance",
        ),
    )

    event_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    child_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("children.id", ondelete="CASCADE"), index=True
    )
    session_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), index=True)
    activity_run_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), index=True)
    activity: Mapped[str] = mapped_column(String, index=True)
    activity_version: Mapped[str] = mapped_column(String)
    event_type: Mapped[str] = mapped_column(String)
    ts_client: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ts_server: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    payload: Mapped[dict] = mapped_column(JSONB, default=dict)
    source: Mapped[str] = mapped_column(String, default="game", server_default="game")
    model: Mapped[str | None] = mapped_column(String, nullable=True)
    prompt_version: Mapped[str | None] = mapped_column(String, nullable=True)
