from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.access import Access, Principal, check_child_access
from app.auth.deps import current_principal
from app.db import get_db
from app.models import CareTeamGrant, Child, Guardian
from app.onboarding.age import age_band
from app.schemas.auth import GuardianProfileOut
from app.schemas.children import MyChildOut

router = APIRouter(tags=["children"])


@router.get("/me/guardian-profile", response_model=GuardianProfileOut)
def my_guardian_profile(
    principal: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
) -> GuardianProfileOut:
    if principal.role != "guardian":
        raise HTTPException(status_code=403, detail="not available for this role")

    if principal.guardian_id is None:
        raise HTTPException(status_code=404, detail="guardian profile not found")

    guardian = db.get(Guardian, principal.guardian_id)
    if guardian is None:
        raise HTTPException(status_code=404, detail="guardian profile not found")

    return GuardianProfileOut.model_validate(guardian)


@router.get("/me/children", response_model=list[MyChildOut])
def my_children(
    request: Request,
    principal: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
) -> list[MyChildOut]:
    """The children the caller can see: a guardian's own children, or the children a
    teacher or therapist has been given access to. Each one goes through the normal
    access check, so it is in the audit log and a teacher whose teacher_share consent
    was turned off doesn't see that child. Admins use the review queues instead."""
    if principal.role == "guardian":
        if principal.guardian_id is None:
            return []  # signed in, not onboarded yet
        candidates = db.scalars(
            select(Child)
            .where(Child.guardian_id == principal.guardian_id)
            .order_by(Child.created_at)
        ).all()
    elif principal.role in ("teacher", "therapist"):
        candidates = db.scalars(
            select(Child)
            .join(CareTeamGrant, CareTeamGrant.child_id == Child.id)
            .where(
                CareTeamGrant.user_id == principal.user_id,
                CareTeamGrant.revoked_at.is_(None),
            )
            .order_by(Child.name)
        ).all()
    else:
        raise HTTPException(status_code=403, detail="not available for this role")

    today = datetime.now(UTC).date()
    visible = []
    for child in candidates:
        child_id, name = child.id, child.name  # read before the check commits
        dob, avatar, langs = child.date_of_birth, child.avatar, list(child.home_languages)
        schooling = child.schooling
        if check_child_access(db, principal, child_id, Access.VIEW, request):
            visible.append(
                MyChildOut(
                    id=child_id,
                    name=name,
                    date_of_birth=dob,
                    age_band=age_band(dob, today),
                    avatar=avatar,
                    schooling=schooling,
                    home_languages=langs,
                )
            )
    return visible
