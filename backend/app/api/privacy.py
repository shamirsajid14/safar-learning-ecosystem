from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import UUID4
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.access import Principal
from app.auth.deps import require_roles
from app.db import get_db
from app.models import DeletionRequest
from app.privacy.service import digest, submit
from app.schemas.privacy import DeletionIn, DeletionOut, ReceiptIn, ReceiptOut

router = APIRouter(prefix="/privacy/deletion-requests", tags=["privacy"])


def guardian(actor: Principal = Depends(require_roles("guardian"))) -> Principal:
    if actor.role != "guardian" or not actor.user_id:
        raise HTTPException(403, "Guardian required")
    return actor


@router.post("", response_model=DeletionOut, status_code=202)
def create(
    body: DeletionIn,
    request: Request,
    idempotency_key: UUID4 = Header(),
    actor: Principal = Depends(guardian),
    db: Session = Depends(get_db),
) -> DeletionRequest:
    return submit(db, actor, body, idempotency_key, request)


@router.get("", response_model=list[DeletionOut])
def history(
    actor: Principal = Depends(guardian), db: Session = Depends(get_db)
) -> list[DeletionRequest]:
    return list(
        db.scalars(
            select(DeletionRequest)
            .where(DeletionRequest.owner_id == actor.user_id)
            .order_by(DeletionRequest.created_at.desc())
        )
    )


@router.get("/{request_id}", response_model=DeletionOut)
def status(
    request_id: UUID, actor: Principal = Depends(guardian), db: Session = Depends(get_db)
) -> DeletionRequest:
    row = db.scalar(
        select(DeletionRequest).where(
            DeletionRequest.id == request_id, DeletionRequest.owner_id == actor.user_id
        )
    )
    if not row:
        raise HTTPException(404, "Request unavailable")
    return row


@router.post("/receipt", response_model=ReceiptOut)
def receipt(body: ReceiptIn, db: Session = Depends(get_db)) -> ReceiptOut:
    """Only the submitting device can confirm completion after account sign-out."""
    found = db.scalar(
        select(DeletionRequest.id).where(
            DeletionRequest.key_hash == digest(body.key),
            DeletionRequest.scope == "account",
            DeletionRequest.status == "completed",
        )
    )
    return ReceiptOut(completed=found is not None)
