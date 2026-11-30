from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.support import ALLOWED_ORIGINS

SupportSignalKind = Literal["speech_concern", "sensory_need"]
# app_pattern is created server-side by a pattern detector only, never through the API.
AdultOrigin = Literal["guardian", "teacher", "therapist"]


class SupportSignalIn(BaseModel):
    """POST /children/{id}/support-signals: an adult raises a concern or gives input.
    Optional and later - never part of onboarding (rule #10)."""

    kind: SupportSignalKind
    origin: AdultOrigin
    submitted_by: UUID | None = None
    note: str | None = Field(default=None, max_length=2000)
    details: dict[str, Any] = {}

    @model_validator(mode="after")
    def origin_allowed_for_kind(self) -> "SupportSignalIn":
        if self.origin not in ALLOWED_ORIGINS[self.kind]:
            allowed = ", ".join(o for o in ALLOWED_ORIGINS[self.kind] if o != "app_pattern")
            raise ValueError(f"a {self.kind} can only come from: {allowed}")
        return self


class SupportSignalReviewIn(BaseModel):
    """PATCH /support-signals/{id}: the human review (rule #8). The reviewer is logged."""

    status: Literal["confirmed", "dismissed"]
    # Ignored for signed-in users: the reviewer is always the caller.
    reviewer_id: UUID | None = None


class SupportSignalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    child_id: UUID
    kind: str
    origin: str
    status: str
    submitted_by: UUID | None
    note: str | None
    evidence: dict[str, Any]
    reviewer_id: UUID | None
    reviewed_at: datetime | None
    created_at: datetime
