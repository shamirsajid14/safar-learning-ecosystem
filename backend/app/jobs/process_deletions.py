"""Run one bounded pass: python -m app.jobs.process_deletions."""

from datetime import UTC, datetime
from typing import Protocol, cast
from uuid import UUID

from botocore.exceptions import BotoCoreError, ClientError
from sqlalchemy import delete, select, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app import media
from app.auth.access import lock_child
from app.auth.otp import lock_phone
from app.db import SessionLocal
from app.models import (
    AccessLog,
    Child,
    DeletionRequest,
    Guardian,
    MediaObject,
    OtpCode,
    School,
    User,
)
from app.privacy.service import enabled, revoke_access


class Report(Protocol):
    @property
    def completed(self) -> bool: ...


class Cleanup(Protocol):
    def purge_child_all_media(self, db: Session, child_id: UUID) -> Report: ...
    def retry_media_cleanup(self, db: Session, *, child_id: UUID) -> Report: ...


def _remove_account(db: Session, user: User) -> None:
    uid, gid = user.id, user.guardian_id
    db.execute(delete(AccessLog).where(AccessLog.user_id == uid))
    db.execute(delete(OtpCode).where(OtpCode.phone == user.phone))
    db.execute(delete(User).where(User.id == uid))  # refresh tokens cascade
    if gid:
        db.execute(
            delete(School).where(
                School.submitted_by_guardian_id == gid,
                ~select(Child.id).where(Child.school_id == School.id).exists(),
            )
        )
        db.execute(delete(Guardian).where(Guardian.id == gid))
    # Keep only the opaque account receipt. Previous child receipts are no
    # longer reachable by this identity and must not contain child IDs.
    db.execute(
        update(DeletionRequest)
        .where(DeletionRequest.owner_id == uid)
        .values(owner_id=None, child_ids=[])
    )


def _process(db: Session, row: DeletionRequest) -> None:
    phone = db.scalar(select(User.phone).where(User.id == row.owner_id))
    if not phone:
        raise ValueError("Missing account")
    lock_phone(db, phone)
    owner = db.scalar(select(User).where(User.id == row.owner_id).with_for_update())
    if not owner or owner.phone != phone or owner.role != "guardian":
        raise ValueError("Account changed")
    ids = sorted(row.child_ids)
    for cid in ids:
        lock_child(db, cid)
    owned = set(db.scalars(select(Child.id).where(Child.guardian_id == owner.guardian_id)))
    if not set(ids) <= owned or (row.scope == "account" and set(ids) != owned):
        raise ValueError("Ownership changed")
    revoke_access(db, ids)

    # S09 owns all object deletion, advisory locking, HEAD verification and
    # speech cleanup. Never fall back to the older single-kind helper.
    cleanup = cast(Cleanup, media)
    if ids and not all(
        callable(getattr(media, name, None))
        for name in ("purge_child_all_media", "retry_media_cleanup")
    ):
        row.status = "failed"
        return
    complete = True
    for cid in ids:
        report = (
            cleanup.retry_media_cleanup(db, child_id=cid)
            if row.retry_media
            else cleanup.purge_child_all_media(db, cid)
        )
        if not report.completed:
            complete = False
    db.flush()
    if not complete:
        # Commit the entire set of S09 markers, including partial account progress.
        row.retry_media = True
        row.status = "processing"
        return

    # Media references consents. Other child-owned rows (including speech,
    # activities, assignments, sessions, scores and plans) cascade via FKs.
    db.execute(delete(MediaObject).where(MediaObject.child_id.in_(ids)))
    db.execute(delete(AccessLog).where(AccessLog.child_id.in_(ids)))
    db.execute(delete(Child).where(Child.id.in_(ids)))
    if row.scope == "account":
        _remove_account(db, owner)
    row.status = "completed"
    row.completed_at = datetime.now(UTC)


def process_one(request_id: UUID) -> str:
    if not enabled():
        raise RuntimeError("Deletion disabled")
    with SessionLocal() as db, db.begin():
        row = db.scalar(
            select(DeletionRequest)
            .where(DeletionRequest.id == request_id, DeletionRequest.status != "completed")
            .with_for_update(skip_locked=True)
        )
        if not row:
            return "skipped"
        row.attempts += 1
        try:
            with db.begin_nested():
                _process(db, row)
                db.flush()
        except (BotoCoreError, ClientError, SQLAlchemyError, ValueError, OSError, RuntimeError):
            # The savepoint rolls back partial DB changes. Preserve previous
            # retry markers and never persist exception text or storage keys.
            row.status = "failed"
        return row.status


def run() -> None:
    if not enabled():
        raise RuntimeError("Deletion disabled")
    with SessionLocal() as db:
        ids = list(
            db.scalars(
                select(DeletionRequest.id)
                .where(DeletionRequest.status != "completed")
                .order_by(DeletionRequest.attempts, DeletionRequest.created_at)
                .limit(100)
            )
        )
    outcomes = [process_one(rid) for rid in ids]
    for status in ("completed", "processing", "failed", "skipped"):
        print(status, outcomes.count(status))
    if "failed" in outcomes:
        raise SystemExit(1)


if __name__ == "__main__":
    run()
