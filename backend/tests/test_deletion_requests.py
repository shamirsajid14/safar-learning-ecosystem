from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from botocore.exceptions import EndpointConnectionError
from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from app import media
from app.config import settings
from app.db import SessionLocal
from app.jobs.process_deletions import process_one
from app.main import app
from app.models import Child, Consent, DeletionRequest, MediaObject, User
from app.privacy.service import digest
from app.storage import delete_object_quietly, head_object_size, put_object_bytes
from tests.fixtures.auth import onboarding_payload, world
from tests.test_media_api import _make_activity_run

pytestmark = pytest.mark.auth
client = TestClient(app)
path = "/privacy/deletion-requests"


@pytest.fixture
def family(monkeypatch):
    monkeypatch.setattr(settings, "env", "development")
    monkeypatch.setattr(settings, "privacy_deletion_enabled", True)
    with world(client) as w:
        data = client.post(
            "/onboarding", json=onboarding_payload(w.phones["parent_a"]), headers=w.h("parent_a")
        ).json()
        w.children["sibling"] = UUID(data["child_id"])
        key = uuid4()
        try:
            yield w, key
        finally:
            with SessionLocal() as db:
                db.execute(delete(DeletionRequest).where(DeletionRequest.key_hash == digest(key)))
                db.execute(
                    delete(MediaObject).where(MediaObject.child_id.in_(list(w.children.values())))
                )
                db.commit()


def submit(w, key, scope="child", targets=None, role="parent_a", code=None):
    if code is None:
        code = client.post("/auth/otp/request", json={"phone": w.phones[role]}).json()["dev_code"]
    return client.post(
        path,
        headers={**w.h(role), "Idempotency-Key": str(key)},
        json={
            "scope": scope,
            "child_ids": targets if targets is not None else [str(w.children["child_a"])],
            "code": code,
        },
    )


def test_authorization_verification_and_replay(family, monkeypatch):
    w, key = family
    assert submit(w, key, code="000000").status_code == 403
    for name in ("teacher", "therapist", "admin", "parent_b"):
        assert submit(w, key, role=name, code="000000").status_code == 403
    assert submit(w, key, "account", code="000000").status_code == 409
    response = submit(w, key)
    assert response.status_code == 202, response.text
    rid = response.json()["id"]
    assert submit(w, key, code="000000").json()["id"] == rid
    assert submit(w, key, "account", code="000000").status_code == 409
    for name in ("teacher", "therapist", "admin", "parent_b"):
        assert client.get(f"{path}/{rid}", headers=w.h(name)).status_code in (403, 404)
    assert client.get(path).status_code == 401
    assert client.get(path, headers=w.h("parent_b")).json() == []
    assert client.get(f"{path}/{rid}", headers=w.h("parent_a")).json()["status"] == "pending"
    monkeypatch.setattr(settings, "env", "production")
    with pytest.raises(RuntimeError):
        process_one(UUID(rid))
    assert submit(w, key, code="000000").status_code == 503


def test_outage_and_restart_keep_media_until_confirmed(family, monkeypatch):
    w, key = family
    cid = w.children["child_a"]
    sibling = w.children["sibling"]
    with SessionLocal() as db:
        for child in (cid, sibling):
            consent = db.scalar(select(Consent).where(Consent.child_id == child))
            run = _make_activity_run(db, child)
            db.add(
                MediaObject(
                    child_id=child,
                    activity_run_id=run.id,
                    consent_id=consent.id,
                    kind="audio",
                    status="attached",
                    byte_size=12,
                    storage_key=f"synthetic/{uuid4()}",
                )
            )
        db.commit()
    calls = []

    def purge(db, child_id):
        calls.append(("purge", child_id))
        row = db.scalar(select(MediaObject).where(MediaObject.child_id == child_id))
        row.status = "removed"
        return SimpleNamespace(completed=False)

    def retry(db, *, child_id):
        calls.append(("retry", child_id))
        return SimpleNamespace(completed=True)

    monkeypatch.setattr(media, "purge_child_all_media", purge, raising=False)
    monkeypatch.setattr(media, "retry_media_cleanup", retry, raising=False)
    rid = UUID(submit(w, key).json()["id"])
    assert process_one(rid) == "processing"
    with SessionLocal() as db:
        assert db.get(Child, cid)
        marker = db.scalar(select(MediaObject).where(MediaObject.child_id == cid))
        assert (marker.status, marker.byte_size) == ("removed", 12)
    assert client.get(f"/children/{cid}/today", headers=w.h("parent_a")).status_code == 403
    event = {
        "event_id": str(uuid4()),
        "child_id": str(cid),
        "session_id": str(uuid4()),
        "activity_run_id": str(uuid4()),
        "activity": "stars_not_clouds",
        "activity_version": "1.0.0",
        "event_type": "tap",
        "ts_client": datetime.now(UTC).isoformat(),
        "payload": {},
    }

    def reconnect():
        result = client.post("/events/batch", json={"events": [event]}, headers=w.h("parent_a"))
        assert result.json()["rejected_events"][0]["reason"] == "no_access"

    reconnect()
    assert process_one(rid) == "completed"
    assert process_one(rid) == "skipped"
    reconnect()
    assert calls == [("purge", cid), ("retry", cid)]
    with SessionLocal() as db:
        assert not db.get(Child, cid)
        assert not db.scalar(select(MediaObject).where(MediaObject.child_id == cid))
        assert (
            db.scalar(select(MediaObject).where(MediaObject.child_id == sibling)).status
            == "attached"
        )
        assert db.get(Child, sibling)


def test_account_waits_for_every_child(family, monkeypatch):
    w, key = family
    ids = [str(w.children[k]) for k in ("sibling", "child_a")]
    rid = UUID(submit(w, key, "account", ids).json()["id"])
    assert (
        client.post(
            "/onboarding", json=onboarding_payload(w.phones["parent_a"]), headers=w.h("parent_a")
        ).status_code
        == 409
    )
    monkeypatch.delattr(media, "purge_child_all_media", raising=False)
    assert process_one(rid) == "failed"
    called = []

    def purge(db, child_id):
        called.append(child_id)
        return SimpleNamespace(completed=len(called) > 1)

    monkeypatch.setattr(media, "purge_child_all_media", purge, raising=False)
    monkeypatch.setattr(
        media,
        "retry_media_cleanup",
        lambda db, *, child_id: SimpleNamespace(completed=True),
        raising=False,
    )
    assert process_one(rid) == "processing"
    assert set(called) == set(map(UUID, ids))
    with SessionLocal() as db:
        assert all(db.get(Child, UUID(cid)) for cid in ids)
    assert process_one(rid) == "completed"
    assert client.get(path, headers=w.h("parent_a")).status_code == 401
    assert client.post(path + "/receipt", json={"key": str(key)}).json() == {"completed": True}
    assert client.post(path + "/receipt", json={"key": str(uuid4())}).json() == {"completed": False}
    with SessionLocal() as db:
        assert not db.get(User, w.users["parent_a"])
        assert db.get(Child, w.children["child_b"])
        req = db.get(DeletionRequest, rid)
        assert req.child_ids == [] and req.owner_id is None


def test_s09_combined_storage_outage(family, monkeypatch):
    """Runs automatically on the combined S09/S17 checkout."""
    from app.media import integrity

    w, key = family
    target, sibling = w.children["child_a"], w.children["sibling"]
    keys = {}

    def outage(*args, **kwargs):
        raise EndpointConnectionError(endpoint_url="http://minio-outage.test")

    try:
        with SessionLocal() as db:
            for child in (target, sibling):
                consent = db.scalar(select(Consent).where(Consent.child_id == child))
                mid = uuid4()
                keys[child] = f"final/audio/{mid}"
                put_object_bytes(keys[child], b"synthetic", "audio/wav")
                db.add(
                    MediaObject(
                        id=mid,
                        child_id=child,
                        consent_id=consent.id,
                        activity_run_id=_make_activity_run(db, child).id,
                        storage_key=keys[child],
                        kind="audio",
                        status="attached",
                        byte_size=9,
                    )
                )
            db.commit()
        rid = UUID(submit(w, key).json()["id"])
        with monkeypatch.context() as patch:
            patch.setattr(integrity, "delete_object_quietly", outage)
            assert process_one(rid) == "processing"
        with SessionLocal() as db:
            marker = db.scalar(select(MediaObject).where(MediaObject.child_id == target))
            assert marker.status == "removed" and marker.byte_size is not None
            assert db.get(Child, target)
        assert head_object_size(keys[target]) == 9
        # The per-object purge succeeds, but the final inventory fails.
        real_list = integrity.list_object_keys

        def fail_sweep(prefix):
            if prefix == "pending/":
                outage()
            return real_list(prefix)

        with monkeypatch.context() as patch:
            patch.setattr(integrity, "list_object_keys", fail_sweep)
            assert process_one(rid) == "processing"
        with SessionLocal() as db:
            assert db.get(Child, target) is not None
            assert db.get(DeletionRequest, rid).completed_at is None
        assert head_object_size(keys[target]) is None
        assert process_one(rid) == "completed"
        assert head_object_size(keys[target]) is None
        assert head_object_size(keys[sibling]) == 9
    finally:
        for storage_key in keys.values():
            delete_object_quietly(storage_key)
