"""Offline cutover after retiring the old API and draining signed uploads."""

import argparse
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.media.integrity import final_storage_key, legacy_storage_key, pending_storage_key
from app.models import MediaObject
from app.storage import (
    DEFAULT_UPLOAD_URL_EXPIRY_SECONDS,
    delete_object_quietly,
    head_object_size,
    list_object_keys,
    put_object_bytes,
    read_object_bytes,
)


def _legacy_ids(db: Session) -> set[UUID]:
    ids = set(
        db.scalars(
            select(MediaObject.id).where(
                or_(
                    MediaObject.storage_key.like("audio/%"), MediaObject.storage_key.like("video/%")
                ),
                MediaObject.status.in_(("attached", "pending")),
            )
        )
    )
    # Also discover interrupted runs that committed a new pointer before deleting the source.
    for kind in ("audio", "video"):
        for key in list_object_keys(f"{kind}/"):
            try:
                mid = UUID(key.split("/", 1)[1])
            except ValueError:
                raise RuntimeError("Unrecognized legacy object. Review storage offline.") from None
            if (
                key != legacy_storage_key(kind, mid)
                or db.scalar(
                    select(MediaObject.id).where(MediaObject.id == mid, MediaObject.kind == kind)
                )
                is None
            ):
                raise RuntimeError("Unmatched legacy object. Review storage offline.")
            ids.add(mid)
    return ids


def require_transition_complete(db: Session) -> None:
    if _legacy_ids(db):
        raise RuntimeError("Legacy media remains. Run the offline media transition.")


def _transition_one(db: Session, mid: UUID) -> None:
    row = db.get(MediaObject, mid, with_for_update=True)
    if row is None:
        raise RuntimeError("Media changed during offline transition")
    source = legacy_storage_key(row.kind, mid)
    if row.status in ("attached", "pending"):
        attached = row.status == "attached"
        target = row.storage_key
        if target == source:
            target = (
                final_storage_key(row.kind, mid) if attached else pending_storage_key(row.kind, mid)
            )
        elif not (
            target == final_storage_key(row.kind, mid)
            if attached
            else target.startswith(f"pending/{row.kind}/{mid}/")
        ):
            raise RuntimeError("Unexpected media pointer")
        if head_object_size(source) is not None:
            data = read_object_bytes(source)
            if not data or (row.byte_size is not None and row.byte_size != len(data)):
                raise RuntimeError("Legacy size mismatch")
            if head_object_size(target) is None:
                if row.storage_key != source:
                    raise RuntimeError("Previously migrated object missing")
                put_object_bytes(target, data, row.content_type or "application/octet-stream")
            if read_object_bytes(target) != data:
                raise RuntimeError("Media verification failed")
            row.byte_size = len(data)
        elif attached or row.byte_size:
            raise RuntimeError("Legacy recording missing")
        row.storage_key = target
    # Never delete the only copy before the new pointer is durable.
    db.commit()
    delete_object_quietly(source)
    if head_object_size(source) is not None:
        raise RuntimeError("Legacy cleanup incomplete")


def transition(db: Session, stopped_at: datetime) -> int:
    if stopped_at.tzinfo is None or datetime.now(UTC) < stopped_at + timedelta(
        seconds=DEFAULT_UPLOAD_URL_EXPIRY_SECONDS
    ):
        raise ValueError("Provide a timezone-aware shutdown time and wait for old links to expire")
    ids = _legacy_ids(db)
    for mid in sorted(ids):
        _transition_one(db, mid)
    require_transition_complete(db)
    return len(ids)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--signer-stopped-at", type=datetime.fromisoformat, required=True)
    args = parser.parse_args()
    with SessionLocal() as session:
        print("Legacy rows processed:", transition(session, args.signer_stopped_at))
