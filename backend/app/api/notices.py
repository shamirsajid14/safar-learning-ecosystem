from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.access import Access
from app.auth.deps import child_access
from app.db import get_db
from app.models import GuardianNotice
from app.schemas.reviews import GuardianNoticeOut

router = APIRouter(tags=["notices"])


@router.get(
    "/children/{child_id}/notices",
    response_model=list[GuardianNoticeOut],
    dependencies=[Depends(child_access(Access.MANAGE))],
)
def list_notices(child_id: UUID, db: Session = Depends(get_db)) -> list[GuardianNoticeOut]:
    rows = db.scalars(
        select(GuardianNotice)
        .where(GuardianNotice.child_id == child_id)
        .order_by(GuardianNotice.created_at.desc())
    ).all()
    return [GuardianNoticeOut.model_validate(r) for r in rows]


@router.post(
    "/children/{child_id}/notices/{notice_id}/read",
    response_model=GuardianNoticeOut,
    dependencies=[Depends(child_access(Access.MANAGE))],
)
def mark_read(child_id: UUID, notice_id: UUID, db: Session = Depends(get_db)) -> GuardianNoticeOut:
    notice = db.get(GuardianNotice, notice_id)
    if notice is None or notice.child_id != child_id:
        raise HTTPException(status_code=404, detail="notice not found")
    if notice.read_at is None:
        notice.read_at = datetime.now(UTC)
        db.commit()
        db.refresh(notice)
    return GuardianNoticeOut.model_validate(notice)
