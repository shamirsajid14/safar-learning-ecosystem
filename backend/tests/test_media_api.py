import asyncio
import threading
import uuid
from datetime import UTC, date, datetime, timedelta

import httpx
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
from app.media import integrity as media_integrity
from app.media import purge_child_all_media, retry_media_cleanup
from app.media.integrity import final_storage_key, lock_child_media, pending_prefix
from app.models import ActivityRun, Child, ChildSession, Consent, Guardian, MediaObject
from app.models.speech import SpeechAttempt
from app.storage import (
    delete_object_quietly,
    head_object_size,
    list_object_keys,
    presigned_upload_url,
    put_object_bytes,
    read_object_bytes,
)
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
        assert body["storage_key"].startswith(f"pending/video/{body['media_object_id']}/")
        assert body["upload_url"] is None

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
        assert retry_url.json()["storage_key"].startswith(f"pending/audio/{media_id}/")
        assert retry_url.json()["storage_key"] != storage_key
        assert retry_url.json()["upload_url"] is None
        assert retry_url.json()["already_attached"] is False
        storage_key = retry_url.json()["storage_key"]
        storage_keys.append(storage_key)

        # Attaching before bytes are uploaded fails with 409.
        assert (
            client.post(f"/media/{media_id}/attach", json={"duration_ms": 1500}).status_code == 409
        )

        # Upload real WAV bytes via proxy endpoint -> stored in MinIO/S3 staging key.
        wav = _minimal_wav_bytes()
        put_res = client.put(
            f"/media/{media_id}/content",
            content=wav,
            headers={"Content-Type": "audio/wav"},
        )
        assert put_res.status_code == 200
        assert put_res.json()["byte_size"] == len(wav)
        assert head_object_size(storage_key) == len(wav)

        # Attach promotes verified bytes to private final/ key and removes staging copy.
        attached = client.post(f"/media/{media_id}/attach", json={"duration_ms": 1500})
        assert attached.status_code == 200
        assert attached.json()["status"] == "attached"
        assert attached.json()["byte_size"] == len(wav)
        assert attached.json()["duration_ms"] == 1500
        assert attached.json()["attached_at"] is not None
        final_key = attached.json()["storage_key"]
        assert final_key == f"final/audio/{media_id}"
        storage_keys.append(final_key)
        assert head_object_size(storage_key) is None
        assert head_object_size(final_key) == len(wav)

        attach_again = client.post(f"/media/{media_id}/attach", json={"duration_ms": 1500})
        assert attach_again.status_code == 200
        assert attach_again.json()["media_object_id"] == media_id
        assert attach_again.json()["storage_key"] == final_key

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
        assert url_after_attach.json()["storage_key"] == final_key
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
        assert head_object_size(final_key) == len(wav)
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
        assert retry.json()["storage_key"].startswith(f"pending/audio/{media_id}/")
        assert retry.json()["storage_key"] != storage_key
        storage_key = retry.json()["storage_key"]
        assert client.put(content_url, content=wav, headers=headers).status_code == 200

        attached = client.post(attach_url, json={"duration_ms": 100})
        assert attached.status_code == 200
        assert attached.json()["status"] == "attached"
        final_key = attached.json()["storage_key"]
        assert final_key == f"final/audio/{media_id}"
        replay = client.post(attach_url, json={"duration_ms": 200})
        assert replay.status_code == 200
        assert replay.json() == attached.json()
        assert head_object_size(storage_key) is None
        assert head_object_size(final_key) == len(wav)
        storage_key = final_key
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


def test_attached_recording_does_not_receive_new_upload_url() -> None:
    """Task 2 + S09: Upload flow never exposes a direct storage write URL and locks final bytes."""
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
        pending_key = ticket.json()["storage_key"]
        storage_keys.append(pending_key)
        assert pending_key.startswith(f"pending/audio/{media_id}/")
        assert ticket.json()["upload_url"] is None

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
        final_key = attach_res.json()["storage_key"]
        storage_keys.append(final_key)
        assert final_key == f"final/audio/{media_id}"
        assert head_object_size(pending_key) is None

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
        assert body["storage_key"] == final_key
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
        assert read_object_bytes(final_key) == original_wav
    finally:
        for key in storage_keys:
            delete_object_quietly(key)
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
        audio_a_attached = client.post(
            f"/media/{audio_a_id}/attach",
            json={"duration_ms": 1000, "prompt_locale": "en"},
        )
        assert audio_a_attached.status_code == 200
        audio_a_key = audio_a_attached.json()["storage_key"]
        storage_keys.append(audio_a_key)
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
        video_a_attached = client.post(f"/media/{video_a_id}/attach", json={"duration_ms": 1500})
        assert video_a_attached.status_code == 200
        video_a_key = video_a_attached.json()["storage_key"]
        storage_keys.append(video_a_key)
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
        audio_b_attached = client.post(
            f"/media/{audio_b_id}/attach",
            json={"duration_ms": 1000, "prompt_locale": "en"},
        )
        assert audio_b_attached.status_code == 200
        audio_b_key = audio_b_attached.json()["storage_key"]
        storage_keys.append(audio_b_key)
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


def _wav_of_exact_size(total_bytes: int) -> bytes:
    """Build a valid PCM WAV payload whose total length is exactly total_bytes."""
    assert total_bytes >= 44 and (total_bytes - 44) % 2 == 0
    data_size = total_bytes - 44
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
        + (b"\x00" * data_size)
    )


def test_s09_exact_10mb_limit_accepted_and_10mb_plus_one_rejected() -> None:
    """S09: Exact 10 MB attaches to final/ and removes pending/; 10 MB + 1 byte is rejected."""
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
        # 1. Exact 10 MB boundary succeeds and promotes pending/ -> final/.
        exact_ticket = client.post(
            "/media/upload-url",
            json={
                "child_id": str(child_id),
                "activity_run_id": str(run_id),
                "kind": "audio",
                "clip_key": "exact-10mb",
                "content_type": "audio/wav",
            },
        )
        assert exact_ticket.status_code == 201
        exact_id = uuid.UUID(exact_ticket.json()["media_object_id"])
        exact_pending_key = exact_ticket.json()["storage_key"]
        storage_keys.append(exact_pending_key)
        assert exact_pending_key.startswith(pending_prefix("audio", exact_id))
        assert exact_ticket.json()["upload_url"] is None

        exact_payload = _wav_of_exact_size(MAX_AUDIO_BYTES)
        assert len(exact_payload) == MAX_AUDIO_BYTES
        put_exact = client.put(
            f"/media/{exact_id}/content",
            content=exact_payload,
            headers={"Content-Type": "audio/wav"},
        )
        assert put_exact.status_code == 200
        assert put_exact.json()["byte_size"] == MAX_AUDIO_BYTES

        attach_exact = client.post(f"/media/{exact_id}/attach", json={"duration_ms": 5000})
        assert attach_exact.status_code == 200
        exact_final_key = attach_exact.json()["storage_key"]
        storage_keys.append(exact_final_key)
        assert exact_final_key == final_storage_key("audio", exact_id)
        assert head_object_size(exact_pending_key) is None
        assert list_object_keys(pending_prefix("audio", exact_id)) == []
        assert head_object_size(exact_final_key) == MAX_AUDIO_BYTES

        # 2. 10 MB + 1 byte via /content is rejected (413) with zero objects stored.
        over_ticket = client.post(
            "/media/upload-url",
            json={
                "child_id": str(child_id),
                "activity_run_id": str(run_id),
                "kind": "audio",
                "clip_key": "over-10mb-content",
                "content_type": "audio/wav",
            },
        )
        assert over_ticket.status_code == 201
        over_id = uuid.UUID(over_ticket.json()["media_object_id"])
        over_pending_key = over_ticket.json()["storage_key"]
        storage_keys.append(over_pending_key)

        put_over = client.put(
            f"/media/{over_id}/content",
            content=b"\x00" * (MAX_AUDIO_BYTES + 1),
            headers={"Content-Type": "audio/wav"},
        )
        assert put_over.status_code == 413
        assert head_object_size(over_pending_key) is None
        assert head_object_size(final_storage_key("audio", over_id)) is None

        # 3. Even if an oversized object already exists under pending/, /attach rejects (413)
        #    and purges it rather than promoting to final/.
        put_object_bytes(over_pending_key, b"\x00" * (MAX_AUDIO_BYTES + 1), "audio/wav")
        assert head_object_size(over_pending_key) == MAX_AUDIO_BYTES + 1
        attach_over = client.post(f"/media/{over_id}/attach", json={"duration_ms": 5000})
        assert attach_over.status_code == 413
        assert head_object_size(over_pending_key) is None
        assert head_object_size(final_storage_key("audio", over_id)) is None
        with SessionLocal() as check_db:
            over_row = check_db.get(MediaObject, over_id)
            assert over_row is not None
            assert over_row.status == "abandoned"
    finally:
        for key in storage_keys:
            delete_object_quietly(key)
        _cleanup(child_id)


def test_s09_late_presigned_pending_upload_cannot_overwrite_final_or_restore_removed() -> None:
    """S09: A pre-issued pending PUT link cannot mutate final/ or revive a removed recording."""
    db = SessionLocal()
    child = _make_child(db)
    db.commit()
    run = _make_activity_run(db, child.id)
    _make_consent(db, child, audio=True, video=False)
    db.commit()
    child_id, run_id = child.id, run.id
    db.close()

    storage_keys: list[str] = []
    original_wav = _minimal_wav_bytes()
    tampered_bytes = b"TAMPERED-LATE-WRITE" * 16
    try:
        # Case A: Late write after finalization cannot alter final/ and is swept by cleanup.
        t1 = client.post(
            "/media/upload-url",
            json={
                "child_id": str(child_id),
                "activity_run_id": str(run_id),
                "kind": "audio",
                "clip_key": "late-after-final",
                "content_type": "audio/wav",
            },
        )
        assert t1.status_code == 201
        id1 = uuid.UUID(t1.json()["media_object_id"])
        pending_key1 = t1.json()["storage_key"]
        storage_keys.append(pending_key1)
        # Simulate a client holding a pre-issued upload link for the temporary pending key.
        late_put_url1 = presigned_upload_url(pending_key1, content_type="audio/wav")

        assert (
            client.put(
                f"/media/{id1}/content",
                content=original_wav,
                headers={"Content-Type": "audio/wav"},
            ).status_code
            == 200
        )
        attached1 = client.post(f"/media/{id1}/attach", json={"duration_ms": 1200})
        assert attached1.status_code == 200
        final_key1 = attached1.json()["storage_key"]
        storage_keys.append(final_key1)
        assert final_key1 == final_storage_key("audio", id1)
        assert head_object_size(pending_key1) is None

        # Replay the late PUT to the pre-issued pending link.
        late_resp1 = httpx.put(
            late_put_url1, content=tampered_bytes, headers={"Content-Type": "audio/wav"}, timeout=10
        )
        assert late_resp1.status_code in (200, 204)
        # Finalized recording is completely untouched.
        assert read_object_bytes(final_key1) == original_wav

        # Cleanup sweeps the late temporary object while preserving final/.
        with SessionLocal() as cleanup_db:
            cleaned = cleanup_unlinked_media(cleanup_db)
            assert cleaned >= 1
        assert list_object_keys(pending_prefix("audio", id1)) == []
        assert read_object_bytes(final_key1) == original_wav

        # Case B: Late write after consent withdrawal cannot restore the removed recording.
        t2 = client.post(
            "/media/upload-url",
            json={
                "child_id": str(child_id),
                "activity_run_id": str(run_id),
                "kind": "audio",
                "clip_key": "late-after-withdraw",
                "content_type": "audio/wav",
            },
        )
        assert t2.status_code == 201
        id2 = uuid.UUID(t2.json()["media_object_id"])
        pending_key2 = t2.json()["storage_key"]
        storage_keys.append(pending_key2)
        late_put_url2 = presigned_upload_url(pending_key2, content_type="audio/wav")

        assert (
            client.put(
                f"/media/{id2}/content",
                content=original_wav,
                headers={"Content-Type": "audio/wav"},
            ).status_code
            == 200
        )
        attached2 = client.post(f"/media/{id2}/attach", json={"duration_ms": 1200})
        assert attached2.status_code == 200
        final_key2 = attached2.json()["storage_key"]
        storage_keys.append(final_key2)

        withdraw = client.post(
            f"/children/{child_id}/consent",
            json={"version": "v1", "audio": False, "video": False, "teacher_share": False},
        )
        assert withdraw.status_code == 200
        assert head_object_size(final_key1) is None
        assert head_object_size(final_key2) is None

        # Late write lands only in pending/, never revives access or creates final/.
        late_resp2 = httpx.put(
            late_put_url2, content=tampered_bytes, headers={"Content-Type": "audio/wav"}, timeout=10
        )
        assert late_resp2.status_code in (200, 204)
        assert head_object_size(final_key2) is None
        assert client.post(f"/media/{id2}/attach", json={"duration_ms": 1200}).status_code == 403

        with SessionLocal() as retry_db:
            report = retry_media_cleanup(retry_db, child_id=child_id)
            retry_db.commit()
        assert report.completed is True
        assert pending_key2 in report.orphaned_pending_deleted
        assert list_object_keys(pending_prefix("audio", id2)) == []
        assert head_object_size(final_key2) is None
    finally:
        for key in storage_keys:
            delete_object_quietly(key)
        _cleanup(child_id)


def test_s09_concurrent_consent_withdrawal_locks_child_and_blocks_attach() -> None:
    """S09: Finalization and consent withdrawal genuinely serialize via lock_child_media."""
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
        ticket = client.post(
            "/media/upload-url",
            json={
                "child_id": str(child_id),
                "activity_run_id": str(run_id),
                "kind": "audio",
                "clip_key": "race-withdraw",
                "content_type": "audio/wav",
            },
        )
        assert ticket.status_code == 201
        media_id = uuid.UUID(ticket.json()["media_object_id"])
        pending_key = ticket.json()["storage_key"]
        storage_keys.append(pending_key)
        storage_keys.append(final_storage_key("audio", media_id))

        wav = _minimal_wav_bytes()
        assert (
            client.put(
                f"/media/{media_id}/content",
                content=wav,
                headers={"Content-Type": "audio/wav"},
            ).status_code
            == 200
        )

        # Hold the exclusive per-child media advisory lock in Transaction 1 while turning
        # audio consent off; Transaction 2 (/attach) must wait until Transaction 1 commits,
        # then observe revoked consent (403) and leave zero objects in MinIO.
        lock_acquired = threading.Event()
        attach_started = threading.Event()
        attach_result: dict[str, int] = {}

        def _run_attach() -> None:
            lock_acquired.wait(timeout=5)
            attach_started.set()
            resp = client.post(f"/media/{media_id}/attach", json={"duration_ms": 1000})
            attach_result["status_code"] = resp.status_code

        thread = threading.Thread(target=_run_attach)
        thread.start()

        with SessionLocal() as withdraw_db:
            lock_child_media(withdraw_db, child_id)
            lock_acquired.set()
            attach_started.wait(timeout=5)
            # Confirm /attach is blocked on lock_child_media while withdrawal is in flight.
            thread.join(timeout=0.25)
            assert thread.is_alive(), "/attach must block until concurrent withdrawal finishes"
            consent = withdraw_db.query(Consent).filter_by(child_id=child_id).first()
            assert consent is not None
            consent.audio = False
            withdraw_db.commit()

        thread.join(timeout=10)
        assert not thread.is_alive()
        assert attach_result.get("status_code") == 403
        assert head_object_size(pending_key) is None
        assert head_object_size(final_storage_key("audio", media_id)) is None
        with SessionLocal() as check_db:
            row = check_db.get(MediaObject, media_id)
            assert row is not None
            assert row.status == "abandoned"
    finally:
        for key in storage_keys:
            delete_object_quietly(key)
        _cleanup(child_id)


def test_s09_storage_outage_during_withdrawal_blocks_access_and_retries_cleanly(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """S09: Outage during withdrawal blocks access immediately and retries cleanly for Intern 4."""
    db = SessionLocal()
    child = _make_child(db)
    db.commit()
    session = ChildSession(child_id=child.id)
    db.add(session)
    db.flush()
    run = ActivityRun(session_id=session.id, activity="speak_this_line", activity_version="2.0.0")
    db.add(run)
    _make_consent(db, child, audio=True, video=True)
    db.commit()
    child_id, run_id = child.id, run.id
    db.close()

    storage_keys: list[str] = []
    wav = _minimal_wav_bytes()
    video_bytes = b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 32
    try:
        # Attach one audio clip (with SpeechAttempt) and one video clip.
        audio_t = client.post(
            "/media/upload-url",
            json={
                "child_id": str(child_id),
                "activity_run_id": str(run_id),
                "kind": "audio",
                "clip_key": "outage-audio",
                "content_type": "audio/wav",
            },
        )
        assert audio_t.status_code == 201
        audio_id = uuid.UUID(audio_t.json()["media_object_id"])
        storage_keys.append(audio_t.json()["storage_key"])
        assert (
            client.put(
                f"/media/{audio_id}/content",
                content=wav,
                headers={"Content-Type": "audio/wav"},
            ).status_code
            == 200
        )
        audio_attached = client.post(
            f"/media/{audio_id}/attach", json={"duration_ms": 1000, "prompt_locale": "en"}
        )
        assert audio_attached.status_code == 200
        audio_final_key = audio_attached.json()["storage_key"]
        storage_keys.append(audio_final_key)

        with SessionLocal() as rating_db:
            attempt = rating_db.get(SpeechAttempt, audio_id)
            assert attempt is not None
            attempt.transcript = "The sun is bright today."
            attempt.rating = "whole_line"
            attempt.status = "ready"
            rating_db.commit()

        video_t = client.post(
            "/media/upload-url",
            json={
                "child_id": str(child_id),
                "activity_run_id": str(run_id),
                "kind": "video",
                "clip_key": "outage-video",
                "content_type": "video/mp4",
            },
        )
        assert video_t.status_code == 201
        video_id = uuid.UUID(video_t.json()["media_object_id"])
        video_pending_key = video_t.json()["storage_key"]
        storage_keys.append(video_pending_key)
        put_object_bytes(video_pending_key, video_bytes, "video/mp4")
        video_attached = client.post(f"/media/{video_id}/attach", json={"duration_ms": 1500})
        assert video_attached.status_code == 200
        video_final_key = video_attached.json()["storage_key"]
        storage_keys.append(video_final_key)

        # Inventory before withdrawal: both final/ objects exist, zero pending/ objects exist.
        assert head_object_size(audio_final_key) == len(wav)
        assert head_object_size(video_final_key) == len(video_bytes)
        assert list_object_keys(pending_prefix("audio", audio_id)) == []
        assert list_object_keys(pending_prefix("video", video_id)) == []

        def _storage_outage(*_args: object, **_kwargs: object) -> None:
            raise EndpointConnectionError(endpoint_url="http://minio-outage.test")

        # 1. Withdraw audio consent during a simulated MinIO outage.
        with monkeypatch.context() as patch:
            patch.setattr(media_integrity, "delete_object_quietly", _storage_outage)
            withdraw_res = client.post(
                f"/children/{child_id}/consent",
                json={"version": "v1", "audio": False, "video": True, "teacher_share": False},
            )
        assert withdraw_res.status_code == 200

        # Access is blocked immediately even though MinIO deletion is still pending retry.
        with SessionLocal() as check_db:
            audio_row = check_db.get(MediaObject, audio_id)
            assert audio_row is not None
            assert audio_row.status == "removed"
            assert audio_row.removed_at is not None
            assert audio_row.byte_size is not None  # Retry marker retained
            attempt = check_db.get(SpeechAttempt, audio_id)
            assert attempt is not None
            assert attempt.status == "cancelled"
            assert attempt.transcript is None
            assert attempt.rating is None
        assert head_object_size(audio_final_key) == len(wav)

        # 2. Once storage recovers, retry_media_cleanup removes the lingering object cleanly.
        with SessionLocal() as retry_db:
            retry_report = retry_media_cleanup(retry_db, child_id=child_id)
            retry_db.commit()
        assert retry_report.completed is True
        assert retry_report.pending_retry_count == 0
        assert audio_id in retry_report.processed_media_ids
        assert audio_final_key in retry_report.deleted_keys
        assert head_object_size(audio_final_key) is None
        assert head_object_size(video_final_key) == len(video_bytes)
        with SessionLocal() as check_db:
            audio_row = check_db.get(MediaObject, audio_id)
            assert audio_row is not None
            assert audio_row.byte_size is None

        # 3. Intern 4's purge_child_all_media reports pending retries during an outage, then
        #    completes cleanly when storage recovers.
        with monkeypatch.context() as patch:
            patch.setattr(media_integrity, "delete_object_quietly", _storage_outage)
            with SessionLocal() as outage_db:
                outage_report = purge_child_all_media(outage_db, child_id)
                outage_db.commit()
        assert outage_report.completed is False
        assert outage_report.pending_retry_count == 1
        assert outage_report.failed_media_ids == (video_id,)
        assert head_object_size(video_final_key) == len(video_bytes)

        # Recover via cleanup_unlinked_media (admin sweep) and verify zero objects remain.
        with SessionLocal() as sweep_db:
            swept = cleanup_unlinked_media(sweep_db)
            assert swept >= 1
        assert head_object_size(audio_final_key) is None
        assert head_object_size(video_final_key) is None
        assert list_object_keys(pending_prefix("audio", audio_id)) == []
        assert list_object_keys(pending_prefix("video", video_id)) == []
        with SessionLocal() as check_db:
            final_report = retry_media_cleanup(check_db, child_id=child_id)
            check_db.commit()
            assert final_report.completed is True
            assert final_report.pending_retry_count == 0
            video_row = check_db.get(MediaObject, video_id)
            assert video_row is not None
            assert video_row.status == "removed"
            assert video_row.byte_size is None
    finally:
        for key in storage_keys:
            delete_object_quietly(key)
        _cleanup(child_id)
