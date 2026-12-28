import asyncio
from datetime import UTC, datetime, timedelta
from threading import Event
from uuid import uuid4

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.config import settings
from app.db import SessionLocal
from app.jobs import daily, transition_media
from app.media import integrity
from app.media.service import purge_child_all_media
from app.models import MediaObject
from app.security.rate_limit import RateLimitMiddleware
from app.storage import delete_object_quietly, head_object_size, put_object_bytes, read_object_bytes
from tests.test_media_api import _cleanup, _make_activity_run, _make_child, _make_consent


@pytest.fixture
def legacy_clip():
    with SessionLocal() as db:
        child = _make_child(db)
        cid = child.id
        mid = uuid4()
        source = integrity.legacy_storage_key("audio", mid)
        target = integrity.final_storage_key("audio", mid)
        db.add(
            MediaObject(
                id=mid,
                child_id=cid,
                activity_run_id=_make_activity_run(db, cid).id,
                consent_id=_make_consent(db, child, True, False).id,
                storage_key=source,
                kind="audio",
                status="attached",
                byte_size=9,
            )
        )
        db.commit()
    try:
        put_object_bytes(source, b"synthetic", "audio/wav")
        yield mid, source, target
    finally:
        for key in (source, target):
            delete_object_quietly(key)
        _cleanup(cid)


def test_cutover_waits_verifies_and_resumes_after_commit(legacy_clip, monkeypatch):
    mid, source, target = legacy_clip
    now = datetime.now(UTC)
    stopped = now - timedelta(minutes=6)
    with SessionLocal() as db:
        with pytest.raises(ValueError):
            transition_media.transition(db, now)
        with pytest.raises(RuntimeError, match="Legacy media remains"):
            transition_media.require_transition_complete(db)
        put_object_bytes(target, b"different", "audio/wav")
        with pytest.raises(RuntimeError, match="verification"):
            transition_media.transition(db, stopped)
        db.rollback()
        assert db.get(MediaObject, mid).storage_key == source
        assert read_object_bytes(source) == b"synthetic"
        delete_object_quietly(target)
        with monkeypatch.context() as patch:
            patch.setattr(transition_media, "delete_object_quietly", lambda key: None)
            with pytest.raises(RuntimeError, match="cleanup incomplete"):
                transition_media.transition(db, stopped)
        assert db.get(MediaObject, mid).storage_key == target
    with SessionLocal() as db:
        assert transition_media.transition(db, stopped) == 1
        assert head_object_size(source) is None
        assert read_object_bytes(target) == b"synthetic"
        assert transition_media.transition(db, stopped) == 0


@pytest.mark.parametrize("status", ["pending", "removed"])
def test_cutover_preserves_pending_and_never_restores_removed(legacy_clip, status):
    mid, source, target = legacy_clip
    with SessionLocal() as db:
        row = db.get(MediaObject, mid)
        row.status = status
        db.commit()
        transition_media.transition(db, datetime.now(UTC) - timedelta(minutes=6))
        db.refresh(row)
        assert row.status == status
        assert head_object_size(source) is None
        assert head_object_size(target) is None
        if status == "pending":
            try:
                assert row.storage_key.startswith(integrity.pending_prefix("audio", mid))
                assert read_object_bytes(row.storage_key) == b"synthetic"
            finally:
                delete_object_quietly(row.storage_key)


def test_daily_persists_failed_purge_then_recovers(legacy_clip, monkeypatch):
    mid, source, _ = legacy_clip
    with SessionLocal() as db:
        row = db.get(MediaObject, mid)
        row.status = "pending"
        row.expires_at = datetime.now(UTC) - timedelta(minutes=1)
        db.commit()
    with monkeypatch.context() as patch:
        patch.setattr(integrity, "delete_object_quietly", lambda key: None)
        with pytest.raises(SystemExit, match="Incomplete media"):
            daily.main()
    with SessionLocal() as db:
        row = db.get(MediaObject, mid)
        assert row.status == "abandoned" and row.byte_size is not None
    daily.main()
    with SessionLocal() as db:
        assert db.get(MediaObject, mid).byte_size is None
    assert head_object_size(source) is None


def test_initial_purge_reports_failed_inventory(legacy_clip, monkeypatch):
    mid, _, _ = legacy_clip
    with SessionLocal() as db:
        cid = db.get(MediaObject, mid).child_id
        monkeypatch.setattr(integrity, "sweep_stale_pending_objects", lambda *a, **kw: (False, []))
        report = purge_child_all_media(db, cid)
        assert report.sweep_failed and not report.completed
        assert report.pending_retry_count == 1


def test_slow_rate_limit_does_not_block_concurrent_request():
    started, release = Event(), Event()

    class SlowStore:
        def hit(self, bucket_key, **kwargs):
            if not started.is_set():
                started.set()
                if not release.wait(5):
                    raise TimeoutError("event loop blocked")
            return 1, 10

    app = FastAPI()
    cfg = settings.model_copy(update={"rate_limit_enabled": True})
    app.add_middleware(RateLimitMiddleware, store=SlowStore(), cfg=cfg)

    @app.get("/test")
    async def endpoint():
        return True

    async def run():
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            first = asyncio.create_task(client.get("/test"))
            try:
                assert await asyncio.to_thread(started.wait, 3)
                assert (await asyncio.wait_for(client.get("/test"), 3)).status_code == 200
            finally:
                release.set()
                assert (await first).status_code == 200

    asyncio.run(run())
