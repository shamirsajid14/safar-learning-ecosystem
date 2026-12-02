from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.auth.access import Access, Principal, check_child_access
from app.auth.deps import current_principal
from app.db import get_db
from app.models import ActivityRun, ChildSession, SignalEvent
from app.schemas.events import (
    REGISTERED_ACTIVITIES,
    EventBatchIn,
    EventBatchResult,
    RejectedEvent,
)

router = APIRouter(tags=["events"])


@router.post("/events/batch", response_model=EventBatchResult)
def ingest_events(
    batch: EventBatchIn,
    request: Request,
    principal: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
) -> EventBatchResult:
    if not batch.events:
        return EventBatchResult(accepted=0, duplicates=0, rejected=0)

    # Each child in the batch is checked (and the check logged) once.
    allowed = {
        child_id: check_child_access(db, principal, child_id, Access.PLAY, request)
        for child_id in {e.child_id for e in batch.events}
    }

    run_ids = {
        event.activity_run_id
        for event in batch.events
        if allowed[event.child_id] and event.activity in REGISTERED_ACTIVITIES
    }
    run_contexts = {}
    if run_ids:
        run_rows = db.execute(
            select(
                ActivityRun.id, ActivityRun.session_id, ChildSession.child_id, ActivityRun.activity
            )
            .join(ChildSession, ChildSession.id == ActivityRun.session_id)
            .where(ActivityRun.id.in_(run_ids))
        )
        run_contexts = {
            run_id: (session_id, child_id, activity)
            for run_id, session_id, child_id, activity in run_rows
        }

    # Reject individual events so an offline queue can deliver the valid ones.
    valid_events = []
    rejected_events = []
    for e in batch.events:
        if e.activity not in REGISTERED_ACTIVITIES:
            rejected_events.append(
                RejectedEvent(event_id=e.event_id, reason="unregistered_activity")
            )
        elif not allowed[e.child_id]:
            rejected_events.append(RejectedEvent(event_id=e.event_id, reason="no_access"))
        elif run_contexts.get(e.activity_run_id) != (e.session_id, e.child_id, e.activity):
            rejected_events.append(RejectedEvent(event_id=e.event_id, reason="invalid_run_context"))
        else:
            valid_events.append(e)
    rejected = len(rejected_events)

    if not valid_events:
        return EventBatchResult(
            accepted=0, duplicates=0, rejected=rejected, rejected_events=rejected_events
        )

    insert_rows = [
        {
            "event_id": event.event_id,
            "child_id": event.child_id,
            "session_id": event.session_id,
            "activity_run_id": event.activity_run_id,
            "activity": event.activity,
            "activity_version": event.activity_version,
            "event_type": event.event_type,
            "ts_client": event.ts_client,
            "payload": event.payload,
            # The client can only ever submit game events; agent events are written
            # server-side (app/events/service.py) with their model and prompt version.
            "source": "game",
        }
        for event in valid_events
    ]

    stmt = (
        insert(SignalEvent)
        .values(insert_rows)
        .on_conflict_do_nothing(index_elements=["event_id"])
        .returning(SignalEvent.event_id)
    )
    accepted = len(db.execute(stmt).fetchall())
    db.commit()

    return EventBatchResult(
        accepted=accepted,
        duplicates=len(insert_rows) - accepted,
        rejected=rejected,
        rejected_events=rejected_events,
    )
