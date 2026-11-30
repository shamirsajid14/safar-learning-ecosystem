from datetime import UTC, datetime
from typing import cast
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import CursorResult, update
from sqlalchemy.orm import Session

from app.auth.access import Access, Principal, authorize_child
from app.auth.deps import current_principal
from app.db import get_db
from app.models import ActivityRun, ChildSession
from app.models.sessions import WEEK1_DAYS
from app.rechecks.service import try_complete as try_complete_recheck
from app.schemas.activity_runs import ActivityRunCreateIn, ActivityRunOut, ActivityRunUpdateIn
from app.scoring.pipeline import recompute_and_replan
from app.week1.gate import try_complete_day

router = APIRouter(tags=["activity-runs"])


@router.post("/activity-runs", response_model=ActivityRunOut, status_code=201)
def create_activity_run(
    payload: ActivityRunCreateIn,
    request: Request,
    principal: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
) -> ActivityRun:
    # Checked up front for a clean 404 instead of letting the FK constraint surface as a
    # raw 500 from a bad/expired session_id.
    session = db.get(ChildSession, payload.session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    authorize_child(db, principal, session.child_id, Access.PLAY, request)

    run = ActivityRun(
        session_id=payload.session_id,
        activity=payload.activity,
        activity_version=payload.activity_version,
        day_index=payload.day_index,
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


def _advance_week1_gate(db: Session, run: ActivityRun) -> None:
    # Only week-1 runs carry a day_index; later program activities don't participate in
    # the gate. Idempotent, so it's safe to call on every terminal status, not just the
    # one that happens to finish the day.
    session = db.get(ChildSession, run.session_id)
    if session is None:
        return
    if run.day_index is None:
        # Outside week 1, a finished run may complete an open 6-week re-check.
        try_complete_recheck(db, session.child_id, datetime.now(UTC))
        return

    day_completed = try_complete_day(db, session.child_id, run.day_index)
    if day_completed and run.day_index == WEEK1_DAYS:
        # Week 1 just finished: establish the child's baseline scores and first
        # engine-generated plan (issue #39). This closes the gap GET /today's 404
        # branch used to flag — previously nothing ever called these. Periodic
        # re-evaluation every 6-8 weeks (PROJECT.md §1) is separate, still-unbuilt
        # work — that needs a scheduler, not an activity-run hook.
        recompute_and_replan(db, session.child_id, is_baseline=True)


@router.patch("/activity-runs/{run_id}", response_model=ActivityRunOut)
def update_activity_run(
    run_id: UUID,
    payload: ActivityRunUpdateIn,
    request: Request,
    principal: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
) -> ActivityRun:
    run = db.get(ActivityRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Activity run not found")
    owner = db.get(ChildSession, run.session_id)
    if owner is not None:
        authorize_child(db, principal, owner.child_id, Access.PLAY, request)

    if run.status == payload.status:
        # Same terminal status as already recorded: a retried PATCH from an offline
        # client, not a new event. No-op rather than pushing ended_at forward again.
        _advance_week1_gate(db, run)
        return run
    if run.status != "started":
        raise HTTPException(
            status_code=409,
            detail=f"Activity run is already '{run.status}', cannot set to '{payload.status}'",
        )

    # Conditional UPDATE (not run.status = ...; db.commit()) so the WHERE re-checks
    # status="started" atomically at the DB. Closes the race between the read above and
    # this write: if a concurrent request already transitioned this run, rowcount is 0
    # here instead of silently overwriting its status.
    result = cast(
        CursorResult,
        db.execute(
            update(ActivityRun)
            .where(ActivityRun.id == run_id, ActivityRun.status == "started")
            .values(status=payload.status, ended_at=datetime.now(UTC))
        ),
    )
    db.commit()
    db.refresh(run)

    if result.rowcount == 0:
        if run.status == payload.status:
            _advance_week1_gate(db, run)
            return run
        raise HTTPException(
            status_code=409,
            detail=f"Activity run is already '{run.status}', cannot set to '{payload.status}'",
        )
    _advance_week1_gate(db, run)
    return run
