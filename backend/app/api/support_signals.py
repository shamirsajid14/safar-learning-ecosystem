from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Child, SupportSignal
from app.schemas.support import SupportSignalIn, SupportSignalOut, SupportSignalReviewIn
from app.support.service import InvalidTransition, create_signal, review_signal

router = APIRouter(tags=["support-signals"])

# Auth is stubbed open (PROJECT.md §6): until roles land, nothing checks that `origin`
# matches the caller's role or that the reviewer is a therapist/team member.


@router.post("/children/{child_id}/support-signals", response_model=SupportSignalOut)
def raise_support_signal(
    child_id: UUID, body: SupportSignalIn, db: Session = Depends(get_db)
) -> SupportSignalOut:
    if db.get(Child, child_id) is None:
        raise HTTPException(status_code=404, detail="child not found")
    signal = create_signal(
        db,
        child_id,
        kind=body.kind,
        origin=body.origin,
        submitted_by=body.submitted_by,
        note=body.note,
        evidence=body.details,
    )
    db.commit()
    db.refresh(signal)
    return SupportSignalOut.model_validate(signal)


@router.get("/children/{child_id}/support-signals", response_model=list[SupportSignalOut])
def list_support_signals(child_id: UUID, db: Session = Depends(get_db)) -> list[SupportSignalOut]:
    rows = db.scalars(
        select(SupportSignal)
        .where(SupportSignal.child_id == child_id)
        .order_by(SupportSignal.created_at)
    ).all()
    return [SupportSignalOut.model_validate(row) for row in rows]


@router.patch("/support-signals/{signal_id}", response_model=SupportSignalOut)
def review_support_signal(
    signal_id: UUID, body: SupportSignalReviewIn, db: Session = Depends(get_db)
) -> SupportSignalOut:
    signal = db.get(SupportSignal, signal_id)
    if signal is None:
        raise HTTPException(status_code=404, detail="support signal not found")
    try:
        review_signal(db, signal, status=body.status, reviewer_id=body.reviewer_id)
    except InvalidTransition as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    db.commit()
    db.refresh(signal)
    return SupportSignalOut.model_validate(signal)
