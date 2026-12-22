"""Media lifecycle service functions (kept out of API routers)."""

from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import MediaObject
from app.speech.service import withdraw_audio
from app.storage import delete_object_quietly


def remove_child_media(
    db: Session,
    child_id: UUID,
    kind: Literal["audio", "video"],
    *,
    now: datetime | None = None,
) -> int:
    """Delete a child's recordings of the given kind from object storage and mark them removed.

    Called inside the caller's transaction (under ``lock_child``) when a guardian turns
    off ``audio`` or ``video`` consent. Rows remain in ``media_objects`` with
    ``status='removed'`` and ``removed_at`` set so audit history and any therapist
    ratings on ``speech_attempts`` are preserved while the raw media files are deleted.
    """
    removed_at = now or datetime.now(UTC)
    rows = list(
        db.scalars(
            select(MediaObject)
            .where(
                MediaObject.child_id == child_id,
                MediaObject.kind == kind,
                MediaObject.status != "removed",
            )
            .with_for_update()
        ).all()
    )
    for media in rows:
        delete_object_quietly(media.storage_key)
        media.status = "removed"
        media.removed_at = removed_at

    if kind == "audio":
        withdraw_audio(db, child_id)

    return len(rows)
