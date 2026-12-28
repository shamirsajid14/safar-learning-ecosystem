"""S09 media integrity: pending/final key separation, verified promotion, and retryable cleanup."""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from botocore.exceptions import BotoCoreError, ClientError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import MediaObject
from app.storage import (
    delete_object_quietly,
    head_object_size,
    list_object_keys,
    put_object_bytes,
    read_object_bytes,
)

logger = logging.getLogger("safar.media.integrity")

PENDING_PREFIX = "pending"
FINAL_PREFIX = "final"
_STORAGE_ERRORS = (BotoCoreError, ClientError, OSError)


class MediaIntegrityError(Exception):
    """Domain error raised when a pending upload fails verification during finalization."""

    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


@dataclass(frozen=True)
class MediaCleanupReport:
    """Structured cleanup outcome shared between Intern 1 (S09) and Intern 4 (S17)."""

    processed_media_ids: tuple[UUID, ...]
    deleted_keys: tuple[str, ...]
    failed_media_ids: tuple[UUID, ...]
    orphaned_pending_deleted: tuple[str, ...] = ()
    sweep_failed: bool = False

    @property
    def completed(self) -> bool:
        return self.pending_retry_count == 0

    @property
    def pending_retry_count(self) -> int:
        return len(self.failed_media_ids) + int(self.sweep_failed)


def lock_child_media(db: Session, child_id: UUID) -> None:
    """Serialize media upload/finalization and consent withdrawal/deletion for one child.

    Uses a transaction-scoped exclusive PostgreSQL advisory lock (matching ``lock_phone``
    in ``app.auth.otp``) because ``lock_child`` acquires ``FOR KEY SHARE`` which does not
    block concurrent ``FOR KEY SHARE`` transactions.
    """
    db.execute(select(func.pg_advisory_xact_lock(func.hashtextextended(f"media:{child_id}", 0))))


def pending_prefix(kind: str, media_id: UUID) -> str:
    return f"{PENDING_PREFIX}/{kind}/{media_id}/"


def pending_storage_key(kind: str, media_id: UUID) -> str:
    return f"{PENDING_PREFIX}/{kind}/{media_id}/{uuid.uuid4()}"


def final_storage_key(kind: str, media_id: UUID) -> str:
    return f"{FINAL_PREFIX}/{kind}/{media_id}"


def legacy_storage_key(kind: str, media_id: UUID) -> str:
    return f"{kind}/{media_id}"


def parse_pending_key(storage_key: str) -> tuple[str, UUID] | None:
    parts = storage_key.split("/")
    if len(parts) != 4 or parts[0] != PENDING_PREFIX:
        return None
    kind, raw_id = parts[1], parts[2]
    if kind not in ("audio", "video"):
        return None
    try:
        return kind, UUID(raw_id)
    except ValueError:
        return None


def verify_pending_object(media: MediaObject, *, max_bytes: int) -> bytes:
    """Verify pending upload exists and is within the exact byte limit before promotion."""
    stored_size = head_object_size(media.storage_key)
    if stored_size is None or stored_size <= 0:
        raise MediaIntegrityError(409, "Uploaded audio file was not found in storage yet.")
    if stored_size > max_bytes:
        raise MediaIntegrityError(
            413,
            f"Audio clip exceeds the {max_bytes // (1024 * 1024)} MB limit.",
        )
    try:
        data = read_object_bytes(media.storage_key, max_bytes=max_bytes)
    except ValueError as exc:
        raise MediaIntegrityError(
            413,
            f"Audio clip exceeds the {max_bytes // (1024 * 1024)} MB limit.",
        ) from exc
    if not data:
        raise MediaIntegrityError(409, "Uploaded audio file was not found in storage yet.")
    return data


def promote_verified_bytes(media: MediaObject, verified_bytes: bytes, content_type: str) -> str:
    """Copy verified bytes into the immutable private final key and remove staging copies."""
    target_key = final_storage_key(media.kind, media.id)
    previous_key = media.storage_key
    put_object_bytes(target_key, verified_bytes, content_type)

    # Best-effort cleanup of staging keys; any leftover staging key is also swept by
    # sweep_stale_pending_objects so a transient delete error never blocks finalization.
    staging_keys = {previous_key} if previous_key != target_key else set()
    try:
        staging_keys.update(list_object_keys(pending_prefix(media.kind, media.id)))
    except _STORAGE_ERRORS:
        logger.warning("Could not list staging keys after promotion (media_id=%s)", media.id)

    for key in sorted(staging_keys):
        if key == target_key:
            continue
        try:
            delete_object_quietly(key)
        except _STORAGE_ERRORS:
            logger.warning("Deferred staging key deletion after promotion (media_id=%s)", media.id)

    media.storage_key = target_key
    media.byte_size = len(verified_bytes)
    return target_key


def purge_media_storage(media: MediaObject) -> tuple[bool, list[str]]:
    """Delete final, legacy, and all pending staging objects for a single MediaObject.

    Returns ``(ok, deleted_keys)``. On transient storage failures, catches the error and
    returns ``ok=False`` so consent withdrawal can block access immediately and retry later.
    """
    deleted: list[str] = []
    try:
        candidates: set[str] = {
            media.storage_key,
            final_storage_key(media.kind, media.id),
            legacy_storage_key(media.kind, media.id),
        }
        candidates.update(list_object_keys(pending_prefix(media.kind, media.id)))
        for key in sorted(candidates):
            existed = head_object_size(key) is not None
            delete_object_quietly(key)
            if head_object_size(key) is not None:
                return False, deleted
            if existed:
                deleted.append(key)
        return True, deleted
    except _STORAGE_ERRORS:
        logger.warning("Storage purge failed and queued for retry (media_id=%s)", media.id)
        return False, deleted


def sweep_stale_pending_objects(
    db: Session,
    *,
    child_id: UUID | None = None,
    now: datetime | None = None,
) -> tuple[bool, list[str]]:
    """Remove orphaned or late-arriving temporary objects under ``pending/``."""
    cutoff = now or datetime.now(UTC)
    deleted: list[str] = []
    try:
        pending_keys = list_object_keys(f"{PENDING_PREFIX}/")
    except _STORAGE_ERRORS:
        logger.warning("Could not list pending/ objects during cleanup sweep")
        return False, deleted

    if not pending_keys:
        return True, deleted

    parsed: dict[str, UUID | None] = {}
    referenced_ids: set[UUID] = set()
    for key in pending_keys:
        info = parse_pending_key(key)
        media_id = info[1] if info is not None else None
        parsed[key] = media_id
        if media_id is not None:
            referenced_ids.add(media_id)

    existing_by_id: dict[UUID, MediaObject] = {}
    if referenced_ids:
        rows = db.scalars(select(MediaObject).where(MediaObject.id.in_(referenced_ids))).all()
        existing_by_id = {row.id: row for row in rows}

    all_ok = True
    for key in pending_keys:
        media_id = parsed[key]
        row = existing_by_id.get(media_id) if media_id is not None else None
        if child_id is not None and (row is None or row.child_id != child_id):
            continue
        should_delete = (
            row is None
            or row.status in ("attached", "removed", "abandoned")
            or row.storage_key != key
            or (row.expires_at is not None and row.expires_at <= cutoff)
        )
        if not should_delete:
            continue
        try:
            delete_object_quietly(key)
            if head_object_size(key) is not None:
                all_ok = False
                continue
            deleted.append(key)
        except _STORAGE_ERRORS:
            all_ok = False
            logger.warning("Deferred deletion of stale pending object")
    return all_ok, deleted


def retry_failed_cleanups(
    db: Session,
    *,
    child_id: UUID | None = None,
    now: datetime | None = None,
) -> MediaCleanupReport:
    """Retry storage deletion for removed/abandoned rows and sweep late temporary objects."""
    stmt = (
        select(MediaObject)
        .where(
            MediaObject.status.in_(("removed", "abandoned")),
            MediaObject.byte_size.is_not(None),
        )
        .with_for_update()
    )
    if child_id is not None:
        stmt = stmt.where(MediaObject.child_id == child_id)
    pending_rows = list(db.scalars(stmt).all())

    processed_ids: list[UUID] = []
    deleted_keys: list[str] = []
    failed_ids: list[UUID] = []
    for media in pending_rows:
        processed_ids.append(media.id)
        ok, removed_keys = purge_media_storage(media)
        deleted_keys.extend(removed_keys)
        if ok:
            media.byte_size = None
        else:
            failed_ids.append(media.id)

    swept, orphaned = sweep_stale_pending_objects(db, child_id=child_id, now=now)
    return MediaCleanupReport(
        processed_media_ids=tuple(processed_ids),
        deleted_keys=tuple(deleted_keys),
        failed_media_ids=tuple(failed_ids),
        orphaned_pending_deleted=tuple(orphaned),
        sweep_failed=not swept,
    )
