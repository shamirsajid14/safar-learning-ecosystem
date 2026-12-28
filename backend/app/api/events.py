import logging
from collections import Counter

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.auth.access import (
    Access,
    Principal,
    check_child_access,
    deletion_pending,
    lock_child,
    log_access,
)
from app.auth.deps import current_principal
from app.db import get_db
from app.models import ActivityRun, Child, ChildSession, SignalEvent
from app.practice_assignments import live_assignment
from app.request_id import get_request_id
from app.schemas.events import (
    REGISTERED_ACTIVITIES,
    EventBatchIn,
    EventBatchResult,
    RejectedEvent,
)
from app.schemas.practice_games import PRACTICE_GAMES, valid_practice_event

router = APIRouter(tags=["events"])
sync_logger = logging.getLogger("safar.sync")


def _log_batch_outcome(
    request: Request,
    principal: Principal,
    *,
    total: int,
    accepted: int,
    duplicates: int,
    rejected_events: list[RejectedEvent],
) -> None:
    """Log non-PII batch outcomes keyed by request_id so support can trace failed syncs."""
    reasons = dict(sorted(Counter(r.reason for r in rejected_events).items()))
    level = logging.WARNING if rejected_events else logging.INFO
    sync_logger.log(
        level,
        "events_batch request_id=%s role=%s total=%d accepted=%d duplicates=%d "
        "rejected=%d reasons=%s",
        get_request_id(request),
        principal.role,
        total,
        accepted,
        duplicates,
        len(rejected_events),
        reasons,
    )


@router.post("/events/batch", response_model=EventBatchResult)
def ingest_events(
    batch: EventBatchIn,
    request: Request,
    principal: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
) -> EventBatchResult:
    if not batch.events:
        _log_batch_outcome(
            request, principal, total=0, accepted=0, duplicates=0, rejected_events=[]
        )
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
    assigned_runs = {}
    week1_versions = {}
    if run_ids:
        run_rows = db.execute(
            select(
                ActivityRun.id,
                ActivityRun.session_id,
                ChildSession.child_id,
                ActivityRun.activity,
                ActivityRun.assignment_id,
                ActivityRun.activity_version,
                ActivityRun.day_index,
            )
            .join(ChildSession, ChildSession.id == ActivityRun.session_id)
            .where(ActivityRun.id.in_(run_ids))
        ).all()
        run_contexts = {
            run_id: (session_id, child_id, activity)
            for run_id, session_id, child_id, activity, _, _, _ in run_rows
        }

        week1_versions = {
            run_id: version for run_id, _, _, _, _, version, day in run_rows if day is not None
        }
        assigned_runs = {
            run_id: (child_id, assignment_id, version)
            for run_id, _, child_id, _, assignment_id, version, _ in run_rows
            if assignment_id is not None
        }
    # Recheck after access logging commits. Serialize ingestion with deletion.
    for child_id in sorted(allowed):
        if allowed[child_id]:
            lock_child(db, child_id)
            if deletion_pending(db, child_id) or (
                not principal.is_system and db.get(Child, child_id) is None
            ):
                allowed[child_id] = False
    denied_assignments = {
        run_id
        for run_id, (child_id, assignment_id, _) in assigned_runs.items()
        if principal.role != "guardian" or live_assignment(db, child_id, assignment_id) is None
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
        elif e.activity_run_id in denied_assignments:
            rejected_events.append(RejectedEvent(event_id=e.event_id, reason="no_access"))
        elif (
            e.activity in PRACTICE_GAMES
            and not valid_practice_event(e.activity_version, e.event_type, e.payload)
            or (
                e.activity_run_id in week1_versions
                and week1_versions[e.activity_run_id] != e.activity_version
            )
            or (
                e.activity_run_id in assigned_runs
                and assigned_runs[e.activity_run_id][2] != e.activity_version
            )
        ):
            rejected_events.append(RejectedEvent(event_id=e.event_id, reason="invalid_run_context"))
        else:
            valid_events.append(e)
    for child_id in {assigned_runs[run_id][0] for run_id in denied_assignments}:
        log_access(db, principal, child_id, Access.PLAY, request, False)
    rejected = len(rejected_events)

    if not valid_events:
        if denied_assignments:
            db.commit()
        _log_batch_outcome(
            request,
            principal,
            total=len(batch.events),
            accepted=0,
            duplicates=0,
            rejected_events=rejected_events,
        )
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

    duplicates = len(insert_rows) - accepted
    _log_batch_outcome(
        request,
        principal,
        total=len(batch.events),
        accepted=accepted,
        duplicates=duplicates,
        rejected_events=rejected_events,
    )
    return EventBatchResult(
        accepted=accepted,
        duplicates=duplicates,
        rejected=rejected,
        rejected_events=rejected_events,
    )
