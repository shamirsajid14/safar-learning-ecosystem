"""Server-side writer for tutor-agent events (decision log 2026-09-29).

POST /events/batch only accepts game events from the client, so a client can never claim
an event was agent-judged (or the reverse). The tutor runs on the server and records what
it observed here, tagged with the model and prompt version that produced it. Scoring
ignores these rows until agent judgments are validated against therapist/teacher ratings.
"""

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import SignalEvent
from app.schemas.events import REGISTERED_ACTIVITIES, EventType


def record_agent_event(
    db: Session,
    *,
    child_id: uuid.UUID,
    session_id: uuid.UUID,
    activity_run_id: uuid.UUID,
    activity: str,
    activity_version: str,
    event_type: EventType,
    payload: dict[str, Any],
    model: str,
    prompt_version: str,
    event_id: uuid.UUID | None = None,
) -> uuid.UUID:
    """Insert one agent-sourced event (idempotent on event_id). Does not commit."""
    if activity not in REGISTERED_ACTIVITIES:
        raise ValueError(f"unregistered activity: {activity}")
    if not model or not prompt_version:
        raise ValueError("agent events need both model and prompt_version")
    eid = event_id or uuid.uuid4()
    db.execute(
        insert(SignalEvent)
        .values(
            event_id=eid,
            child_id=child_id,
            session_id=session_id,
            activity_run_id=activity_run_id,
            activity=activity,
            activity_version=activity_version,
            event_type=event_type,
            ts_client=datetime.now(UTC),
            payload=payload,
            source="agent",
            model=model,
            prompt_version=prompt_version,
        )
        .on_conflict_do_nothing(index_elements=["event_id"])
    )
    return eid
