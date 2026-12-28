"""Media lifecycle service functions (kept out of API routers)."""

from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.media.integrity import (
    MediaCleanupReport,
    lock_child_media,
    purge_media_storage,
    retry_failed_cleanups,
)
from app.models import MediaObject
from app.speech.service import withdraw_audio


def remove_child_media(
    db: Session,
    child_id: UUID,
    kind: Literal["audio", "video"],
    *,
    now: datetime | None = None,
) -> MediaCleanupReport:
    """Delete a child's recordings of the given kind from object storage and mark them removed.

    Called inside the caller's transaction (under ``lock_child``) when a guardian turns
    off ``audio`` or ``video`` consent, or by Intern 4's deletion worker.

    - Access is blocked immediately: rows are marked ``status='removed'`` with
      ``removed_at`` set, and for audio ``withdraw_audio`` cancels speech attempts and
      clears transcripts and therapist ratings in the same transaction.
    - Both temporary staging copies (``pending/``) and private finalized copies
      (``final/`` + legacy keys) are deleted from storage.
    - If object storage is temporarily unavailable, the withdrawal still succeeds and
      ``byte_size`` remains non-null so ``retry_media_cleanup`` can finish deletion once
      storage recovers (reported via ``report.completed == False``).
    """
    removed_at = now or datetime.now(UTC)
    lock_child_media(db, child_id)
    rows = list(
        db.scalars(
            select(MediaObject)
            .where(
                MediaObject.child_id == child_id,
                MediaObject.kind == kind,
                or_(MediaObject.status != "removed", MediaObject.byte_size.is_not(None)),
            )
            .with_for_update()
        ).all()
    )

    processed_ids: list[UUID] = []
    deleted_keys: list[str] = []
    failed_ids: list[UUID] = []

    for media in rows:
        processed_ids.append(media.id)
        media.status = "removed"
        if media.removed_at is None:
            media.removed_at = removed_at

        ok, removed_keys = purge_media_storage(media)
        deleted_keys.extend(removed_keys)
        if ok:
            media.byte_size = None
        else:
            # Keep a non-null marker so retry_media_cleanup knows storage deletion is incomplete.
            if media.byte_size is None:
                media.byte_size = 1
            failed_ids.append(media.id)

    if kind == "audio":
        withdraw_audio(db, child_id)

    return MediaCleanupReport(
        processed_media_ids=tuple(processed_ids),
        deleted_keys=tuple(deleted_keys),
        failed_media_ids=tuple(failed_ids),
    )


def purge_child_all_media(
    db: Session,
    child_id: UUID,
    *,
    now: datetime | None = None,
) -> MediaCleanupReport:
    """Intern 4 (S17) deletion entrypoint: remove all audio & video media for one child.

    Caller must hold ``lock_child(db, child_id)`` and commit the transaction. Check
    ``report.completed`` before marking a deletion request completed; when ``False``,
    keep the request pending and retry via ``retry_media_cleanup(db, child_id=child_id)``.
    """
    cutoff = now or datetime.now(UTC)
    lock_child_media(db, child_id)
    audio_report = remove_child_media(db, child_id, "audio", now=cutoff)
    video_report = remove_child_media(db, child_id, "video", now=cutoff)
    retry_report = retry_failed_cleanups(db, child_id=child_id, now=cutoff)

    # Combine unique failed IDs: only IDs that still failed after the retry pass remain pending.
    still_failed = set(audio_report.failed_media_ids) | set(video_report.failed_media_ids)
    if retry_report.processed_media_ids:
        retried_ok = set(retry_report.processed_media_ids) - set(retry_report.failed_media_ids)
        still_failed -= retried_ok
        still_failed |= set(retry_report.failed_media_ids)

    processed = tuple(
        dict.fromkeys(
            audio_report.processed_media_ids
            + video_report.processed_media_ids
            + retry_report.processed_media_ids
        )
    )
    deleted = tuple(
        dict.fromkeys(
            audio_report.deleted_keys + video_report.deleted_keys + retry_report.deleted_keys
        )
    )
    return MediaCleanupReport(
        processed_media_ids=processed,
        deleted_keys=deleted,
        failed_media_ids=tuple(sorted(still_failed, key=str)),
        orphaned_pending_deleted=retry_report.orphaned_pending_deleted,
        sweep_failed=retry_report.sweep_failed,
    )


def retry_media_cleanup(
    db: Session,
    *,
    child_id: UUID | None = None,
    now: datetime | None = None,
) -> MediaCleanupReport:
    """Retry any failed media storage purges and sweep expired/late ``pending/`` objects."""
    return retry_failed_cleanups(db, child_id=child_id, now=now)


def maintain_media(db: Session, *, now: datetime | None = None) -> tuple[int, MediaCleanupReport]:
    """Abandon expired unlinked uploads, retry failed purges, and sweep late pending objects."""
    cutoff = now or datetime.now(UTC)
    stale = list(
        db.scalars(
            select(MediaObject)
            .where(
                MediaObject.status == "pending",
                MediaObject.expires_at.is_not(None),
                MediaObject.expires_at < cutoff,
            )
            .with_for_update()
        ).all()
    )
    for media in stale:
        media.status = "abandoned"
        if media.byte_size is None:
            media.byte_size = 1
    # SessionLocal disables autoflush. Include newly expired rows in this pass.
    db.flush()
    retry_report = retry_failed_cleanups(db, now=cutoff)
    if stale or retry_report.processed_media_ids:
        db.commit()
    return len(stale), retry_report
