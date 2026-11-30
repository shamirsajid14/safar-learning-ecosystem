from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.access import Access, Principal, teacher_share_allowed
from app.auth.deps import child_access
from app.db import get_db
from app.models import AccessLog, CareTeamGrant, User
from app.schemas.auth import AccessLogOut, CareTeamGrantIn, CareTeamGrantOut

router = APIRouter(tags=["care-team"])


@router.post("/children/{child_id}/care-team", response_model=CareTeamGrantOut, status_code=201)
def grant_access(
    child_id: UUID,
    body: CareTeamGrantIn,
    principal: Principal = Depends(child_access(Access.MANAGE)),
    db: Session = Depends(get_db),
) -> CareTeamGrantOut:
    # Only the guardian manages the care team: sharing a child's data is their call.
    if principal.user_id is None:
        raise HTTPException(status_code=403, detail="a signed-in guardian must grant access")
    staff = db.scalar(
        select(User).where(User.phone == body.phone, User.role == body.role, User.is_active)
    )
    if staff is None:
        raise HTTPException(status_code=404, detail=f"no active {body.role} with this phone")
    if body.role == "teacher" and not teacher_share_allowed(db, child_id):
        raise HTTPException(
            status_code=409, detail="the child's consent does not allow sharing with a teacher"
        )
    existing = db.scalar(
        select(CareTeamGrant).where(
            CareTeamGrant.child_id == child_id,
            CareTeamGrant.user_id == staff.id,
            CareTeamGrant.revoked_at.is_(None),
        )
    )
    if existing is not None:
        return CareTeamGrantOut.model_validate(existing)
    grant = CareTeamGrant(
        child_id=child_id, user_id=staff.id, role=body.role, granted_by=principal.user_id
    )
    db.add(grant)
    db.commit()
    db.refresh(grant)
    return CareTeamGrantOut.model_validate(grant)


@router.get("/children/{child_id}/care-team", response_model=list[CareTeamGrantOut])
def list_care_team(
    child_id: UUID,
    _principal: Principal = Depends(child_access(Access.MANAGE)),
    db: Session = Depends(get_db),
) -> list[CareTeamGrantOut]:
    rows = db.scalars(
        select(CareTeamGrant)
        .where(CareTeamGrant.child_id == child_id)
        .order_by(CareTeamGrant.granted_at)
    ).all()
    return [CareTeamGrantOut.model_validate(r) for r in rows]


@router.delete("/children/{child_id}/care-team/{grant_id}", response_model=CareTeamGrantOut)
def revoke_access(
    child_id: UUID,
    grant_id: UUID,
    _principal: Principal = Depends(child_access(Access.MANAGE)),
    db: Session = Depends(get_db),
) -> CareTeamGrantOut:
    grant = db.get(CareTeamGrant, grant_id)
    if grant is None or grant.child_id != child_id:
        raise HTTPException(status_code=404, detail="grant not found")
    if grant.revoked_at is None:
        grant.revoked_at = datetime.now(UTC)
        db.commit()
        db.refresh(grant)
    return CareTeamGrantOut.model_validate(grant)


@router.get("/children/{child_id}/access-log", response_model=list[AccessLogOut])
def access_log(
    child_id: UUID,
    limit: int = 200,
    _principal: Principal = Depends(child_access(Access.MANAGE)),
    db: Session = Depends(get_db),
) -> list[AccessLogOut]:
    rows = db.scalars(
        select(AccessLog)
        .where(AccessLog.child_id == child_id)
        .order_by(AccessLog.at.desc())
        .limit(min(limit, 1000))
    ).all()
    return [AccessLogOut.model_validate(r) for r in rows]
