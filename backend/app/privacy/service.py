from datetime import UTC, datetime
from hashlib import sha256
from uuid import UUID

from fastapi import HTTPException, Request
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.auth import otp
from app.auth.access import Access, Principal, lock_child, log_access
from app.config import settings
from app.models import CareTeamGrant, Child, Consent, DeletionRequest, User
from app.schemas.privacy import DeletionIn


def enabled() -> bool:
    return settings.is_development and settings.privacy_deletion_enabled


def digest(key: UUID) -> str:
    return sha256(key.bytes).hexdigest()


def revoke_access(db: Session, ids: list[UUID]) -> None:
    now = datetime.now(UTC)
    for model in (CareTeamGrant, Consent):
        db.execute(
            update(model)
            .where(model.child_id.in_(ids), model.revoked_at.is_(None))
            .values(revoked_at=now)
        )


def submit(
    db: Session, actor: Principal, body: DeletionIn, key: UUID, request: Request
) -> DeletionRequest:
    if not enabled():
        raise HTTPException(503, "Deletion is disabled")
    if actor.role != "guardian" or not actor.phone or not actor.user_id:
        raise HTTPException(403, "Guardian required")
    otp.lock_phone(db, actor.phone)
    user = db.scalar(
        select(User)
        .where(User.id == actor.user_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if not user or not user.is_active or user.role != "guardian" or user.phone != actor.phone:
        raise HTTPException(403, "Guardian required")
    targets = sorted(body.child_ids)
    existing = db.scalar(select(DeletionRequest).where(DeletionRequest.key_hash == digest(key)))
    if existing:
        if (
            existing.owner_id != user.id
            or existing.scope != body.scope
            or existing.child_ids != targets
        ):
            raise HTTPException(409, "Request key already used")
        return existing
    current = db.scalars(
        select(DeletionRequest).where(
            DeletionRequest.owner_id == user.id, DeletionRequest.status != "completed"
        )
    ).all()
    for row in current:
        if row.scope == body.scope and row.child_ids == targets:
            return row
        if "account" in (row.scope, body.scope) or set(row.child_ids).intersection(targets):
            raise HTTPException(409, "A deletion is already in progress")
    owned = set(db.scalars(select(Child.id).where(Child.guardian_id == user.guardian_id)))
    if not set(targets).issubset(owned):
        for child_id in set(targets) - owned:
            if db.get(Child, child_id):
                log_access(db, actor, child_id, Access.MANAGE, request, False)
        db.commit()
        raise HTTPException(403, "Child unavailable")
    if body.scope == "account" and owned != set(targets):
        raise HTTPException(409, "Refresh the list of children before confirming")
    try:
        otp.verify_code(db, actor.phone, body.code.get_secret_value())
    except otp.OtpError as exc:
        db.commit()
        raise HTTPException(403, "Invalid or expired verification code") from exc
    for child_id in targets:
        lock_child(db, child_id)
        log_access(db, actor, child_id, Access.MANAGE, request, True)
    revoke_access(db, targets)
    row = DeletionRequest(
        owner_id=user.id, key_hash=digest(key), scope=body.scope, child_ids=targets
    )
    db.add(row)
    db.commit()
    return row
