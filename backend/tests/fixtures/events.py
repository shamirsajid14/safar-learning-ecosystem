import uuid
from datetime import UTC, datetime
from typing import Any

from app.db import SessionLocal
from app.models import ActivityRun, ChildSession, SignalEvent


def make_api_event(child_id: uuid.UUID) -> dict[str, Any]:
    with SessionLocal() as db:
        session = ChildSession(child_id=child_id)
        db.add(session)
        db.flush()
        run = ActivityRun(
            session_id=session.id, activity="stars_not_clouds", activity_version="1.0.0"
        )
        db.add(run)
        db.flush()
        event = {
            "event_id": str(uuid.uuid4()),
            "child_id": str(child_id),
            "session_id": str(session.id),
            "activity_run_id": str(run.id),
            "activity": run.activity,
            "activity_version": run.activity_version,
            "event_type": "tap",
            "ts_client": datetime.now(UTC).isoformat(),
            "payload": {"target": "cloud", "reaction_ms": 412},
        }
        db.commit()
    return event


def make_event(
    child_id: uuid.UUID,
    activity: str,
    event_type: str,
    payload: dict[str, Any] | None = None,
    activity_run_id: uuid.UUID | None = None,
) -> SignalEvent:
    return SignalEvent(
        event_id=uuid.uuid4(),
        child_id=child_id,
        session_id=uuid.uuid4(),
        activity_run_id=activity_run_id or uuid.uuid4(),
        activity=activity,
        activity_version="1.0.0",
        event_type=event_type,
        ts_client=datetime.now(UTC),
        payload=payload or {},
    )
