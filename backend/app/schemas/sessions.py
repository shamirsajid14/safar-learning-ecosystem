from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.sessions import MOOD_VALENCE_MAX, MOOD_VALENCE_MIN

# Mood valence, -2..+2 (models/sessions.py). Context only, never scored.
MoodValence = Annotated[int, Field(ge=MOOD_VALENCE_MIN, le=MOOD_VALENCE_MAX)]


class SessionCreateIn(BaseModel):
    child_id: UUID
    device_info: dict[str, Any] = {}
    mood_before: MoodValence | None = None


class SessionUpdateIn(BaseModel):
    """PATCH /sessions/{id}: ends the session and/or records mood after.

    Ending is first-write-wins (a retried PATCH after a dropped response must not push
    ended_at forward again), but mood_after can be updated on every call since it is just
    metadata, not a state transition.
    """

    mood_after: MoodValence | None = None


class SessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    child_id: UUID
    started_at: datetime
    ended_at: datetime | None
    device_info: dict[str, Any]
    mood_before: int | None
    mood_after: int | None


class StruggleOut(BaseModel):
    session_id: UUID
    # Tier 1 (decision log 2026-10-05): ease off these for the rest of the session.
    ease_off: list[str]
