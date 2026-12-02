from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.auth.access import Access, Principal, authorize_child
from app.auth.deps import current_principal
from app.db import get_db
from app.models import ChildSession
from app.schemas.sessions import SessionCreateIn, SessionOut, SessionUpdateIn, StruggleOut
from app.start_requests import IdempotencyKey, create_start
from app.struggle.service import (
    check_persistent_struggle,
    guardian_notices_due,
    tier1_activities,
)

router = APIRouter(tags=["sessions"])


@router.post(
    "/sessions",
    response_model=SessionOut,
    status_code=201,
    responses={409: {"description": "Idempotency-Key conflict"}},
)
def create_session(
    payload: SessionCreateIn,
    request: Request,
    principal: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
    idempotency_key: IdempotencyKey = None,
) -> ChildSession:
    authorize_child(db, principal, payload.child_id, Access.PLAY, request)
    return create_start(db, ChildSession, payload, principal, idempotency_key)


@router.patch("/sessions/{session_id}", response_model=SessionOut)
def update_session(
    session_id: UUID,
    payload: SessionUpdateIn,
    request: Request,
    principal: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
) -> ChildSession:
    session = db.get(ChildSession, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    authorize_child(db, principal, session.child_id, Access.PLAY, request)

    # First-write-wins: a retried PATCH (offline client, dropped response) must not push
    # ended_at forward on every replay.
    if session.ended_at is None:
        session.ended_at = datetime.now(UTC)
    if payload.mood_after is not None:
        session.mood_after = payload.mood_after
    db.flush()

    # A session just ended: check the over-time struggle signals for this child.
    now = datetime.now(UTC)
    check_persistent_struggle(db, session.child_id, now)
    guardian_notices_due(db, session.child_id, now)

    db.commit()
    db.refresh(session)
    return session


@router.get("/sessions/{session_id}/struggle", response_model=StruggleOut)
def session_struggle(
    session_id: UUID,
    request: Request,
    principal: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
) -> StruggleOut:
    """Tier 1: activities to ease off for the rest of this session."""
    session = db.get(ChildSession, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    authorize_child(db, principal, session.child_id, Access.PLAY, request)
    return StruggleOut(session_id=session_id, ease_off=tier1_activities(db, session_id))
