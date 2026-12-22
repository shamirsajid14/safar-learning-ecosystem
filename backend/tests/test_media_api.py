import asyncio
import uuid
from datetime import UTC, date, datetime, timedelta

import pytest
from botocore.exceptions import EndpointConnectionError
from fastapi import HTTPException, Request
from fastapi.testclient import TestClient

from app.api import media as media_api
from app.api.media import MAX_AUDIO_BYTES, cleanup_unlinked_media, upload_media_content
from app.auth.access import SYSTEM
from app.db import SessionLocal
from app.jobs.clear_withdrawn_ratings import run as clear_withdrawn_ratings
from app.main import app
from app.models import ActivityRun, Child, ChildSession, Consent, Guardian, MediaObject
from app.models.speech import SpeechAttempt
from app.storage import delete_object_quietly, head_object_size, put_object_bytes, read_object_bytes
from tests.fixtures.auth import world

client = TestClient(app)


def _make_child(db) -> Child:
    guardian = Guardian(
        name="Test Guardian", relationship="mother", phone=f"+92300{uuid.uuid4().int % 10**7:07d}"
    )
    db.add(guardian)
    db.flush()
    child = Child(
        guardian_id=guardian.id,
        name="Test Child",
        date_of_birth=date(2020, 1, 1),
        area="karachi",
        schooling="home_school",
        home_languages=["urdu"],
    )
    db.add(child)
    db.flush()
    return child


def _make_activity_run(db, child_id: uuid.UUID) -> ActivityRun:
    session = ChildSession(child_id=child_id)
    db.add(session)
    db.flush()
    run = ActivityRun(session_id=session.id, activity="speak_this_line", activity_version="1.0.0")
    db.add(run)
    db.flush()
    return run


def _make_consent(db, child: Child, audio: bool, video: bool) -> Consent:
    consent = Consent(
        child_id=child.id,
        guardian_id=child.guardian_id,
        version="v1",
        audio=audio,
        video=video,
    )
    db.add(consent)
    db.flush()
    return consent


def _cleanup(child_id: uuid.UUID) -> None:
    db = SessionLocal()
    try:
        db.query(MediaObject).filter_by(child_id=child_id).delete()
        db.query(Consent).filter_by(child_id=child_id).delete()
        # Deleting the session cascades to its activity_runs (FK ondelete=CASCADE, #11).
        db.query(ChildSession).filter_by(child_id=child_id).delete()
        db.commit()
        child = db.get(Child, child_id)
        if child is not None:
            guardian_id = child.guardian_id
            db.delete(child)
            db.commit()
            guardian = db.get(Guardian, guardian_id)
            if guardian is not None:
                db.delete(guardian)
                db.commit()
    finally:
        db.close()


def test_upload_url_requires_existing_child() -> None:
    response = client.post(
        "/media/upload-url",
        json={
            "child_id": str(uuid.uuid4()),
            "activity_run_id": str(uuid.uuid4()),
            "kind": "audio",
        },
    )
    assert response.status_code == 404


def test_upload_url_requires_activity_run_belonging_to_this_child() -> None:
    db = SessionLocal()
    child = _make_child(db)
    other_child = _make_child(db)
    db.commit()
    child_id, other_child_id = child.id, other_child.id
    run = _make_activity_run(db, other_child_id)
    db.commit()
    run_id = run.id
    db.close()

    try:
        # run_id genuinely exists, but under a different child - must not be usable to
        # attach media to child_id's record.
        response = client.post(
            "/media/upload-url",
            json={"child_id": str(child_id), "activity_run_id": str(run_id), "kind": "audio"},
        )
        assert response.status_code == 404
    finally:
        _cleanup(child_id)
        _cleanup(other_child_id)


def test_upload_url_requires_consent() -> None:
    db = SessionLocal()
    child = _make_child(db)
    db.commit()
    child_id = child.id
    run = _make_activity_run(db, child_id)
    db.commit()
    run_id = run.id
    db.close()

    try:
        response = client.post(
            "/media/upload-url",
            json={"child_id": str(child_id), "activity_run_id": str(run_id), "kind": "audio"},
        )
        assert response.status_code == 403
    finally:
        _cleanup(child_id)


def test_upload_url_checks_the_kind_specific_consent_flag() -> None:
    db = SessionLocal()
    child = _make_child(db)
    db.commit()
    run = _make_activity_run(db, child.id)
    _make_consent(db, child, audio=True, video=False)
    db.commit()
    child_id, run_id = child.id, run.id
    db.close()

    try:
        video_response = client.post(
            "/media/upload-url",
            json={"child_id": str(child_id), "activity_run_id": str(run_id), "kind": "video"},
        )
        assert video_response.status_code == 403

        audio_response = client.post(
            "/media/upload-url",
            json={"child_id": str(child_id), "activity_run_id": str(run_id), "kind": "audio"},
        )
        assert audio_response.status_code == 201
    finally:
        _cleanup(child_id)


def test_upload_url_succeeds_and_persists_a_media_object() -> None:
    db = SessionLocal()
    child = _make_child(db)
    db.commit()
    run = _make_activity_run(db, child.id)
    consent = _make_consent(db, child, audio=True, video=True)
    db.commit()
    child_id, run_id, consent_id = child.id, run.id, consent.id
    db.close()

    try:
        response = client.post(
            "/media/upload-url",
            json={"child_id": str(child_id), "activity_run_id": str(run_id), "kind": "video"},
        )
        assert response.status_code == 201
        body = response.json()
        assert body["storage_key"].startswith("video/")
        assert body["media_object_id"] == body["storage_key"].split("/", 1)[1]
        assert "upload_url" in body and body["upload_url"].startswith("http")

        db = SessionLocal()
        try:
            media = db.get(MediaObject, uuid.UUID(body["media_object_id"]))
            assert media is not None
            assert media.child_id == child_id
            assert media.activity_run_id == run_id
            assert media.consent_id == consent_id
            assert media.kind == "video"
        finally:
            db.close()
    finally:
        _cleanup(child_id)


def test_upload_url_ignores_a_revoked_consent() -> None:
    db = SessionLocal()
    child = _make_child(db)
    db.commit()
    run = _make_activity_run(db, child.id)
    consent = _make_consent(db, child, audio=True, video=True)
    db.commit()
    consent.revoked_at = datetime.now(UTC)
    db.commit()
    child_id, run_id = child.id, run.id
    db.close()

    try:
        response = client.post(
            "/media/upload-url",
            json={"child_id": str(child_id), "activity_run_id": str(run_id), "kind": "audio"},
        )
        assert response.status_code == 403
    finally:
        _cleanup(child_id)


def _minimal_wav_bytes() -> bytes:
    # Valid 44-byte RIFF/WAVE header + 160 bytes of 16 kHz mono silence (5 ms).
    pcm = b"\x00\x00" * 80
    data_size = len(pcm)
    return (
        b"RIFF"
        + (36 + data_size).to_bytes(4, "little")
        + b"WAVEfmt "
        + (16).to_bytes(4, "little")
        + (1).to_bytes(2, "little")
        + (1).to_bytes(2, "little")
        + (16000).to_bytes(4, "little")
        + (32000).to_bytes(4, "little")
        + (2).to_bytes(2, "little")
        + (16).to_bytes(2, "little")
        + b"data"
        + data_size.to_bytes(4, "little")
        + pcm
    )


def test_b05_rejects_non_audio_activity_and_invalid_content_type() -> None:
    db = SessionLocal()
    child = _make_child(db)
    db.commit()
    session = ChildSession(child_id=child.id)
    db.add(session)
    db.flush()
    stars_run = ActivityRun(
        session_id=session.id, activity="stars_not_clouds", activity_version="2.0.0"
    )
    speak_run = ActivityRun(
        session_id=session.id, activity="speak_this_line", activity_version="1.0.0"
    )
    db.add_all([stars_run, speak_run])
    _make_consent(db, child, audio=True, video=False)
    db.commit()
    child_id, stars_id, speak_id = child.id, stars_run.id, speak_run.id
    db.close()

    try:
        bad_activity = client.post(
            "/media/upload-url",
            json={
                "child_id": str(child_id),
                "activity_run_id": str(stars_id),
                "kind": "audio",
                "clip_key": "trial-0",
            },
        )
        assert bad_activity.status_code == 422

        bad_mime = client.post(
            "/media/upload-url",
            json={
                "child_id": str(child_id),
                "activity_run_id": str(speak_id),
                "kind": "audio",
                "clip_key": "trial-0",
                "content_type": "application/pdf",
            },
        )
        assert bad_mime.status_code == 422
    finally:
        _cleanup(child_id)


def test_b05_audio_upload_attach_retry_idempotency_and_cleanup() -> None:
    db = SessionLocal()
    child = _make_child(db)
    db.commit()
    run = _make_activity_run(db, child.id)
    _make_consent(db, child, audio=True, video=False)
    db.commit()
    child_id, run_id = child.id, run.id
    db.close()

    storage_keys: list[str] = []
    try:
        status_res = client.get(f"/children/{child_id}/audio-consent")
        assert status_res.status_code == 200
        status_body = status_res.json()
        assert status_body["audio_consent_active"] is True
        assert status_body["default_content_type"] == "audio/wav"
        assert "speak_this_line" in status_body["allowed_activities"]

        # Request upload URL twice with the same clip_key -> returns exact same media_object_id.
        first = client.post(
            "/media/upload-url",
            json={
                "child_id": str(child_id),
                "activity_run_id": str(run_id),
                "kind": "audio",
                "clip_key": "prompt-1",
                "content_type": "audio/wav",
            },
        )
        assert first.status_code == 201
        media_id = first.json()["media_object_id"]
        storage_key = first.json()["storage_key"]
        storage_keys.append(storage_key)

        retry_url = client.post(
            "/media/upload-url",
            json={
                "child_id": str(child_id),
                "activity_run_id": str(run_id),
                "kind": "audio",
                "clip_key": "prompt-1",
                "content_type": "audio/wav",
            },
        )
        assert retry_url.status_code == 201
        assert retry_url.json()["media_object_id"] == media_id
        assert retry_url.json()["storage_key"] == storage_key
        assert retry_url.json()["already_attached"] is False

        # Attaching before bytes are uploaded fails with 409.
        assert (
            client.post(f"/media/{media_id}/attach", json={"duration_ms": 1500}).status_code == 409
        )

        # Upload real WAV bytes via proxy endpoint -> stored in MinIO/S3.
        wav = _minimal_wav_bytes()
        put_res = client.put(
            f"/media/{media_id}/content",
            content=wav,
            headers={"Content-Type": "audio/wav"},
        )
        assert put_res.status_code == 200
        assert put_res.json()["byte_size"] == len(wav)
        assert head_object_size(storage_key) == len(wav)

        # Attach succeeds and retrying attach or upload-url does not create a second row.
        attached = client.post(f"/media/{media_id}/attach", json={"duration_ms": 1500})
        assert attached.status_code == 200
        assert attached.json()["status"] == "attached"
        assert attached.json()["byte_size"] == len(wav)
        assert attached.json()["duration_ms"] == 1500
        assert attached.json()["attached_at"] is not None

        attach_again = client.post(f"/media/{media_id}/attach", json={"duration_ms": 1500})
        assert attach_again.status_code == 200
        assert attach_again.json()["media_object_id"] == media_id

        url_after_attach = client.post(
            "/media/upload-url",
            json={
                "child_id": str(child_id),
                "activity_run_id": str(run_id),
                "kind": "audio",
                "clip_key": "prompt-1",
            },
        )
        assert url_after_attach.status_code == 201
        assert url_after_attach.json()["already_attached"] is True
        assert url_after_attach.json()["media_object_id"] == media_id
        assert url_after_attach.json()["upload_url"] is None

        with SessionLocal() as check_db:
            rows = check_db.query(MediaObject).filter_by(activity_run_id=run_id).all()
            assert len(rows) == 1

        # Expired unlinked upload is abandoned and purged from MinIO by cleanup_unlinked_media.
        unlinked = client.post(
            "/media/upload-url",
            json={
                "child_id": str(child_id),
                "activity_run_id": str(run_id),
                "kind": "audio",
                "clip_key": "prompt-stale",
            },
        ).json()
        stale_id = uuid.UUID(unlinked["media_object_id"])
        stale_key = unlinked["storage_key"]
        storage_keys.append(stale_key)
        assert (
            client.put(
                f"/media/{stale_id}/content",
                content=wav,
                headers={"Content-Type": "audio/wav"},
            ).status_code
            == 200
        )
        with SessionLocal() as stale_db:
            stale_row = stale_db.get(MediaObject, stale_id)
            assert stale_row is not None
            stale_row.expires_at = datetime.now(UTC) - timedelta(minutes=5)
            stale_db.commit()
            cleaned = cleanup_unlinked_media(stale_db)
            assert cleaned >= 1
            stale_db.refresh(stale_row)
            assert stale_row.status == "abandoned"
        assert head_object_size(stale_key) is None
        assert head_object_size(storage_key) == len(wav)
    finally:
        for key in storage_keys:
            delete_object_quietly(key)
        _cleanup(child_id)


def test_audio_upload_recovers_after_object_storage_is_unreachable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with SessionLocal() as db:
        child = _make_child(db)
        run = _make_activity_run(db, child.id)
        _make_consent(db, child, audio=True, video=False)
        child_id, run_id = child.id, run.id
        db.commit()

    ticket_body = {
        "child_id": str(child_id),
        "activity_run_id": str(run_id),
        "kind": "audio",
        "clip_key": "storage-retry",
    }
    storage_key = None
    try:
        ticket = client.post("/media/upload-url", json=ticket_body)
        assert ticket.status_code == 201
        media_id = uuid.UUID(ticket.json()["media_object_id"])
        storage_key = ticket.json()["storage_key"]
        content_url = f"/media/{media_id}/content"
        attach_url = f"/media/{media_id}/attach"
        wav = _minimal_wav_bytes()
        headers = {"Content-Type": "audio/wav"}

        def storage_unavailable(*_args: object) -> None:
            raise EndpointConnectionError(endpoint_url="http://unavailable.test")

        with monkeypatch.context() as patch:
            patch.setattr(media_api, "put_object_bytes", storage_unavailable)
            with TestClient(app, raise_server_exceptions=False) as resilient_client:
                failed = resilient_client.put(content_url, content=wav, headers=headers)
            assert failed.status_code == 500

        assert head_object_size(storage_key) is None
        with SessionLocal() as db:
            media = db.get(MediaObject, media_id)
            assert media is not None
            assert media.status == "pending"
            assert media.byte_size is None

        retry = client.post("/media/upload-url", json=ticket_body)
        assert retry.status_code == 201
        assert retry.json()["media_object_id"] == str(media_id)
        assert retry.json()["storage_key"] == storage_key
        assert client.put(content_url, content=wav, headers=headers).status_code == 200

        attached = client.post(attach_url, json={"duration_ms": 100})
        assert attached.status_code == 200
        assert attached.json()["status"] == "attached"
        replay = client.post(attach_url, json={"duration_ms": 200})
        assert replay.status_code == 200
        assert replay.json() == attached.json()
        assert head_object_size(storage_key) == len(wav)
    finally:
        if storage_key is not None:
            delete_object_quietly(storage_key)
        _cleanup(child_id)


def test_b05_mid_upload_consent_revocation_blocks_attach_and_purges_blob() -> None:
    db = SessionLocal()
    child = _make_child(db)
    db.commit()
    run = _make_activity_run(db, child.id)
    _make_consent(db, child, audio=True, video=False)
    db.commit()
    child_id, run_id = child.id, run.id
    db.close()

    storage_key: str | None = None
    try:
        res = client.post(
            "/media/upload-url",
            json={
                "child_id": str(child_id),
                "activity_run_id": str(run_id),
                "kind": "audio",
                "clip_key": "prompt-revoke",
            },
        )
        assert res.status_code == 201
        media_id = res.json()["media_object_id"]
        storage_key = res.json()["storage_key"]

        wav = _minimal_wav_bytes()
        assert (
            client.put(
                f"/media/{media_id}/content",
                content=wav,
                headers={"Content-Type": "audio/wav"},
            ).status_code
            == 200
        )
        assert head_object_size(storage_key) == len(wav)

        # Guardian turns off audio consent before /attach completes.
        with SessionLocal() as revoke_db:
            c = revoke_db.query(Consent).filter_by(child_id=child_id).first()
            assert c is not None
            c.audio = False
            revoke_db.commit()

        denied = client.post(f"/media/{media_id}/attach", json={"duration_ms": 1200})
        assert denied.status_code == 403
        assert head_object_size(storage_key) is None

        with SessionLocal() as check_db:
            row = check_db.get(MediaObject, uuid.UUID(media_id))
            assert row is not None
            assert row.status == "abandoned"
    finally:
        if storage_key is not None:
            delete_object_quietly(storage_key)
        _cleanup(child_id)


@pytest.mark.auth
def test_b05_auth_isolation_for_audio_consent_and_cleanup() -> None:
    with world(client) as w:
        child_a = str(w.children["child_a"])
        # Guardian of child_a can check audio consent; other family, teacher, therapist, admin denied.
        assert (
            client.get(f"/children/{child_a}/audio-consent", headers=w.h("parent_a")).status_code
            == 200
        )
        for role_key in ("parent_b", "teacher", "therapist", "admin"):
            assert (
                client.get(f"/children/{child_a}/audio-consent", headers=w.h(role_key)).status_code
                == 403
            )
        assert client.get(f"/children/{child_a}/audio-consent").status_code == 401

        # Admin-only cleanup endpoint denies non-admins (403) and unauthed (401).
        for role_key in ("parent_a", "teacher", "therapist"):
            assert (
                client.post("/admin/media/cleanup-unlinked", headers=w.h(role_key)).status_code
                == 403
            )
        assert client.post("/admin/media/cleanup-unlinked").status_code == 401
        assert client.post("/admin/media/cleanup-unlinked", headers=w.h("admin")).status_code == 200


def test_attached_recording_does_not_receive_new_upload_url(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Task 2: Once a recording is attached, requesting upload-url must never issue a new URL."""
    db = SessionLocal()
    child = _make_child(db)
    db.commit()
    run = _make_activity_run(db, child.id)
    _make_consent(db, child, audio=True, video=False)
    db.commit()
    child_id, run_id = child.id, run.id
    db.close()

    storage_key: str | None = None
    try:
        ticket = client.post(
            "/media/upload-url",
            json={
                "child_id": str(child_id),
                "activity_run_id": str(run_id),
                "kind": "audio",
                "clip_key": "prompt-locked",
                "content_type": "audio/wav",
            },
        )
        assert ticket.status_code == 201
        media_id = ticket.json()["media_object_id"]
        storage_key = ticket.json()["storage_key"]
        assert ticket.json()["upload_url"] is not None

        original_wav = _minimal_wav_bytes()
        put_res = client.put(
            f"/media/{media_id}/content",
            content=original_wav,
            headers={"Content-Type": "audio/wav"},
        )
        assert put_res.status_code == 200
        attach_res = client.post(f"/media/{media_id}/attach", json={"duration_ms": 1200})
        assert attach_res.status_code == 200
        assert attach_res.json()["status"] == "attached"

        def _forbid_presign(*_args: object, **_kwargs: object) -> str:
            raise AssertionError("presigned_upload_url must not be called for attached media")

        monkeypatch.setattr("app.api.media.presigned_upload_url", _forbid_presign)

        after_attach = client.post(
            "/media/upload-url",
            json={
                "child_id": str(child_id),
                "activity_run_id": str(run_id),
                "kind": "audio",
                "clip_key": "prompt-locked",
                "content_type": "audio/wav",
            },
        )
        assert after_attach.status_code == 201
        body = after_attach.json()
        assert body["media_object_id"] == media_id
        assert body["status"] == "attached"
        assert body["already_attached"] is True
        assert body["upload_url"] is None

        # Attempting to upload different bytes to /content after attach leaves stored bytes intact.
        tampered_wav = original_wav + b"\xff" * 64
        put_again = client.put(
            f"/media/{media_id}/content",
            content=tampered_wav,
            headers={"Content-Type": "audio/wav"},
        )
        assert put_again.status_code == 200
        assert put_again.json()["status"] == "attached"
        assert put_again.json()["byte_size"] == len(original_wav)
        assert read_object_bytes(storage_key) == original_wav
    finally:
        if storage_key is not None:
            delete_object_quietly(storage_key)
        _cleanup(child_id)


def test_oversized_upload_is_rejected_early_without_reading_full_body() -> None:
    """Task 3: Reject >10 MB uploads before buffering the full stream in memory."""
    db = SessionLocal()
    child = _make_child(db)
    db.commit()
    run = _make_activity_run(db, child.id)
    _make_consent(db, child, audio=True, video=False)
    db.commit()
    child_id, run_id = child.id, run.id
    db.close()

    storage_key: str | None = None
    try:
        ticket = client.post(
            "/media/upload-url",
            json={
                "child_id": str(child_id),
                "activity_run_id": str(run_id),
                "kind": "audio",
                "clip_key": "prompt-oversize",
                "content_type": "audio/wav",
            },
        )
        assert ticket.status_code == 201
        media_id = uuid.UUID(ticket.json()["media_object_id"])
        storage_key = ticket.json()["storage_key"]

        # Case 1: Declared Content-Length > 10 MB must reject with 413 reading ZERO chunks.
        header_chunks_read = 0

        async def _header_receive() -> dict[str, object]:
            nonlocal header_chunks_read
            header_chunks_read += 1
            return {"type": "http.request", "body": b"x" * 1024, "more_body": False}

        header_scope = {
            "type": "http",
            "method": "PUT",
            "path": f"/media/{media_id}/content",
            "headers": [
                (b"content-type", b"audio/wav"),
                (b"content-length", str(MAX_AUDIO_BYTES + 1).encode()),
            ],
        }
        with SessionLocal() as req_db, pytest.raises(HTTPException) as exc_info:
            asyncio.run(
                upload_media_content(
                    media_id, Request(header_scope, _header_receive), SYSTEM, req_db
                )
            )
        assert exc_info.value.status_code == 413
        assert header_chunks_read == 0
        assert head_object_size(storage_key) is None

        # Case 2: Chunked stream without Content-Length must stop right after passing 10 MB.
        chunk_size = 1024 * 1024  # 1 MB per chunk
        total_chunks = 20  # 20 MB total if fully drained
        stream_chunks_read = 0

        async def _stream_receive() -> dict[str, object]:
            nonlocal stream_chunks_read
            stream_chunks_read += 1
            return {
                "type": "http.request",
                "body": b"a" * chunk_size,
                "more_body": stream_chunks_read < total_chunks,
            }

        stream_scope = {
            "type": "http",
            "method": "PUT",
            "path": f"/media/{media_id}/content",
            "headers": [(b"content-type", b"audio/wav")],
        }
        with SessionLocal() as req_db, pytest.raises(HTTPException) as stream_exc:
            asyncio.run(
                upload_media_content(
                    media_id, Request(stream_scope, _stream_receive), SYSTEM, req_db
                )
            )
        assert stream_exc.value.status_code == 413
        assert stream_chunks_read == 11  # Stopped immediately on the 11th 1 MB chunk, not 20
        assert head_object_size(storage_key) is None
    finally:
        if storage_key is not None:
            delete_object_quietly(storage_key)
        _cleanup(child_id)


def test_expired_and_abandoned_uploads_are_refused() -> None:
    """Task 3: Expired or abandoned uploads are refused on both /content and /attach."""
    db = SessionLocal()
    child = _make_child(db)
    db.commit()
    run = _make_activity_run(db, child.id)
    _make_consent(db, child, audio=True, video=False)
    db.commit()
    child_id, run_id = child.id, run.id
    db.close()

    storage_keys: list[str] = []
    wav = _minimal_wav_bytes()
    try:
        # 1. Expired before PUT /content -> refused (409), marked abandoned, nothing stored.
        t1 = client.post(
            "/media/upload-url",
            json={
                "child_id": str(child_id),
                "activity_run_id": str(run_id),
                "kind": "audio",
                "clip_key": "prompt-expired-content",
                "content_type": "audio/wav",
            },
        )
        assert t1.status_code == 201
        id1 = uuid.UUID(t1.json()["media_object_id"])
        key1 = t1.json()["storage_key"]
        storage_keys.append(key1)

        with SessionLocal() as exp_db:
            row1 = exp_db.get(MediaObject, id1)
            assert row1 is not None
            row1.expires_at = datetime.now(UTC) - timedelta(minutes=1)
            exp_db.commit()

        put_expired = client.put(
            f"/media/{id1}/content",
            content=wav,
            headers={"Content-Type": "audio/wav"},
        )
        assert put_expired.status_code == 409
        assert head_object_size(key1) is None
        with SessionLocal() as check_db:
            r1 = check_db.get(MediaObject, id1)
            assert r1 is not None
            assert r1.status == "abandoned"

        # Calling PUT /content again on the now-abandoned row is also refused (409).
        put_abandoned = client.put(
            f"/media/{id1}/content",
            content=wav,
            headers={"Content-Type": "audio/wav"},
        )
        assert put_abandoned.status_code == 409
        assert head_object_size(key1) is None

        # 2. Uploaded in time, then expired before POST /attach -> refused (409) & blob purged.
        t2 = client.post(
            "/media/upload-url",
            json={
                "child_id": str(child_id),
                "activity_run_id": str(run_id),
                "kind": "audio",
                "clip_key": "prompt-expired-attach",
                "content_type": "audio/wav",
            },
        )
        assert t2.status_code == 201
        id2 = uuid.UUID(t2.json()["media_object_id"])
        key2 = t2.json()["storage_key"]
        storage_keys.append(key2)

        assert (
            client.put(
                f"/media/{id2}/content",
                content=wav,
                headers={"Content-Type": "audio/wav"},
            ).status_code
            == 200
        )
        assert head_object_size(key2) == len(wav)

        with SessionLocal() as exp_db:
            row2 = exp_db.get(MediaObject, id2)
            assert row2 is not None
            row2.expires_at = datetime.now(UTC) - timedelta(minutes=1)
            exp_db.commit()

        attach_expired = client.post(f"/media/{id2}/attach", json={"duration_ms": 1200})
        assert attach_expired.status_code == 409
        assert head_object_size(key2) is None
        with SessionLocal() as check_db:
            r2 = check_db.get(MediaObject, id2)
            assert r2 is not None
            assert r2.status == "abandoned"
    finally:
        for key in storage_keys:
            delete_object_quietly(key)
        _cleanup(child_id)


def test_turning_consent_off_deletes_recordings_and_marks_removed() -> None:
    """Task 4: Turning off audio/video consent deletes blobs from MinIO and marks rows removed."""
    db = SessionLocal()
    child_a = _make_child(db)
    child_b = _make_child(db)
    db.commit()
    session_a = ChildSession(child_id=child_a.id)
    session_b = ChildSession(child_id=child_b.id)
    db.add_all([session_a, session_b])
    db.flush()
    run_a = ActivityRun(
        session_id=session_a.id, activity="speak_this_line", activity_version="2.0.0"
    )
    run_b = ActivityRun(
        session_id=session_b.id, activity="speak_this_line", activity_version="2.0.0"
    )
    db.add_all([run_a, run_b])
    _make_consent(db, child_a, audio=True, video=True)
    _make_consent(db, child_b, audio=True, video=True)
    db.commit()
    child_a_id, child_b_id = child_a.id, child_b.id
    run_a_id, run_b_id = run_a.id, run_b.id
    db.close()

    storage_keys: list[str] = []
    wav = _minimal_wav_bytes()
    video_bytes = b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 32
    try:
        # Child A uploads + attaches audio (creating a SpeechAttempt) and uploads a video blob.
        audio_a_ticket = client.post(
            "/media/upload-url",
            json={
                "child_id": str(child_a_id),
                "activity_run_id": str(run_a_id),
                "kind": "audio",
                "clip_key": "line-1",
                "content_type": "audio/wav",
            },
        )
        assert audio_a_ticket.status_code == 201
        audio_a_id = uuid.UUID(audio_a_ticket.json()["media_object_id"])
        audio_a_key = audio_a_ticket.json()["storage_key"]
        storage_keys.append(audio_a_key)

        assert (
            client.put(
                f"/media/{audio_a_id}/content",
                content=wav,
                headers={"Content-Type": "audio/wav"},
            ).status_code
            == 200
        )
        assert (
            client.post(
                f"/media/{audio_a_id}/attach",
                json={"duration_ms": 1000, "prompt_locale": "en"},
            ).status_code
            == 200
        )
        assert head_object_size(audio_a_key) == len(wav)

        # Simulate a completed transcript + therapist rating on Child A's SpeechAttempt.
        with SessionLocal() as rating_db:
            attempt = rating_db.get(SpeechAttempt, audio_a_id)
            assert attempt is not None
            attempt.transcript = "The sun is bright today."
            attempt.rating = "whole_line"
            attempt.status = "ready"
            rating_db.commit()

        video_a_ticket = client.post(
            "/media/upload-url",
            json={
                "child_id": str(child_a_id),
                "activity_run_id": str(run_a_id),
                "kind": "video",
                "clip_key": "vid-1",
                "content_type": "video/mp4",
            },
        )
        assert video_a_ticket.status_code == 201
        video_a_id = uuid.UUID(video_a_ticket.json()["media_object_id"])
        video_a_key = video_a_ticket.json()["storage_key"]
        storage_keys.append(video_a_key)
        put_object_bytes(video_a_key, video_bytes, "video/mp4")
        assert (
            client.post(f"/media/{video_a_id}/attach", json={"duration_ms": 1500}).status_code
            == 200
        )
        assert head_object_size(video_a_key) == len(video_bytes)

        # Child B uploads + attaches audio (must remain untouched when Child A turns consent off).
        audio_b_ticket = client.post(
            "/media/upload-url",
            json={
                "child_id": str(child_b_id),
                "activity_run_id": str(run_b_id),
                "kind": "audio",
                "clip_key": "line-1",
                "content_type": "audio/wav",
            },
        )
        assert audio_b_ticket.status_code == 201
        audio_b_id = uuid.UUID(audio_b_ticket.json()["media_object_id"])
        audio_b_key = audio_b_ticket.json()["storage_key"]
        storage_keys.append(audio_b_key)
        assert (
            client.put(
                f"/media/{audio_b_id}/content",
                content=wav,
                headers={"Content-Type": "audio/wav"},
            ).status_code
            == 200
        )
        assert (
            client.post(
                f"/media/{audio_b_id}/attach",
                json={"duration_ms": 1000, "prompt_locale": "en"},
            ).status_code
            == 200
        )
        assert head_object_size(audio_b_key) == len(wav)
        with SessionLocal.begin() as rating_db:
            other = rating_db.get(SpeechAttempt, audio_b_id)
            assert other is not None
            other.rating = "part_of_line"

        # 1. Parent turns OFF audio consent for Child A (video stays ON).
        off_audio = client.post(
            f"/children/{child_a_id}/consent",
            json={"version": "v1", "audio": False, "video": True, "teacher_share": False},
        )
        assert off_audio.status_code == 200

        # Only Child A's audio and associated review are removed.
        assert head_object_size(audio_a_key) is None
        with SessionLocal() as check_db:
            audio_row = check_db.get(MediaObject, audio_a_id)
            assert audio_row is not None
            assert audio_row.status == "removed"
            assert audio_row.removed_at is not None

            attempt = check_db.get(SpeechAttempt, audio_a_id)
            assert attempt is not None
            assert attempt.status == "cancelled"
            assert attempt.transcript is None
            assert attempt.rating is None
            assert check_db.get(SpeechAttempt, audio_b_id).rating == "part_of_line"

            video_row = check_db.get(MediaObject, video_a_id)
            assert video_row is not None
            assert video_row.status == "attached"

        # Child A's video and Child B's audio are untouched.
        assert head_object_size(video_a_key) == len(video_bytes)
        assert head_object_size(audio_b_key) == len(wav)

        # 2. Parent turns OFF video consent for Child A -> video blob deleted & marked removed.
        off_video = client.post(
            f"/children/{child_a_id}/consent",
            json={"version": "v1", "audio": False, "video": False, "teacher_share": False},
        )
        assert off_video.status_code == 200
        assert head_object_size(video_a_key) is None
        with SessionLocal() as check_db:
            video_row = check_db.get(MediaObject, video_a_id)
            assert video_row is not None
            assert video_row.status == "removed"
            assert video_row.removed_at is not None

        # 3. Re-enabling audio consent later cannot revive or re-attach the removed clip.
        on_again = client.post(
            f"/children/{child_a_id}/consent",
            json={"version": "v1", "audio": True, "video": False, "teacher_share": False},
        )
        assert on_again.status_code == 200
        # Simulate a pre-4A review still stored on an already removed recording.
        # Roll back the cleanup so this test cannot alter unrelated historical rows.
        with SessionLocal() as db:
            old = db.get(SpeechAttempt, audio_a_id)
            old.rating = "whole_line"
            old.reviewed_at = datetime.now(UTC)
            db.flush()
            for _ in range(2):
                clear_withdrawn_ratings(db)
                db.expire_all()
                assert old.rating is None and old.reviewed_at is None
                assert db.get(SpeechAttempt, audio_b_id).rating == "part_of_line"
        assert (
            client.post(
                "/media/upload-url",
                json={
                    "child_id": str(child_a_id),
                    "activity_run_id": str(run_a_id),
                    "kind": "audio",
                    "clip_key": "line-1",
                    "content_type": "audio/wav",
                },
            ).status_code
            == 409
        )
        assert (
            client.put(
                f"/media/{audio_a_id}/content",
                content=wav,
                headers={"Content-Type": "audio/wav"},
            ).status_code
            == 409
        )
        assert (
            client.post(
                f"/media/{audio_a_id}/attach",
                json={"duration_ms": 1000, "prompt_locale": "en"},
            ).status_code
            == 409
        )
        assert head_object_size(audio_a_key) is None
    finally:
        for key in storage_keys:
            delete_object_quietly(key)
        _cleanup(child_a_id)
        _cleanup(child_b_id)
