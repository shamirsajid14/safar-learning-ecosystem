from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class TutorMessageIn(BaseModel):
    text: str = Field(min_length=1, max_length=1000)
    # Omit to start a new conversation; the reply returns its id.
    conversation_id: UUID | None = None


class TutorMessageOut(BaseModel):
    conversation_id: UUID
    reply: str
    language: str
    # True when a time limit ended the conversation; the app should close the chat.
    ended: bool


class TutorTurnOut(BaseModel):
    """Admin transcript view, including the safety evidence behind each reply."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    speaker: str
    text: str
    language: str
    module: str | None
    handled_by: str | None
    model: str | None
    prompt_version: str | None
    safety: dict[str, Any]
    created_at: datetime
