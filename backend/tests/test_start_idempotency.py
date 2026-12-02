import uuid
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db import SessionLocal
from app.main import app
from app.models import ActivityRun, ChildSession
from tests.fixtures.auth import World, world

pytestmark = pytest.mark.auth
client = TestClient(app)
KEY = "fictional-start-key"


def _payload(w: World, path: str) -> dict[str, Any]:
    child = str(w.children["child_a"])
    if path == "/sessions":
        return {"child_id": child}
    session = client.post(
        "/sessions",
        json={"child_id": child},
        headers={**w.h("parent_a"), "Idempotency-Key": KEY},
    )
    assert session.status_code == 201
    return {
        "session_id": session.json()["id"],
        "activity": "which_word",
        "activity_version": "1.0.0",
        "day_index": 1,
    }


def _stored_ids(path: str, body: dict[str, Any]) -> set[str]:
    if path == "/sessions":
        stmt = select(ChildSession.id).where(ChildSession.child_id == uuid.UUID(body["child_id"]))
    else:
        stmt = select(ActivityRun.id).where(ActivityRun.session_id == uuid.UUID(body["session_id"]))
    with SessionLocal() as db:
        return {str(value) for value in db.scalars(stmt)}


@pytest.mark.parametrize(
    "path,change",
    [
        ("/sessions", {"mood_before": 1}),
        ("/activity-runs", {"day_index": 2}),
    ],
)
def test_start_replays_existing_id_and_rejects_conflicting_payload(
    path: str, change: dict[str, Any]
) -> None:
    with world(client) as w:
        body = _payload(w, path)
        headers = {**w.h("parent_a"), "Idempotency-Key": KEY}
        first = client.post(path, json=body, headers=headers)
        assert first.status_code == 201
        original_id = first.json()["id"]
        assert _stored_ids(path, body) == {original_id}

        retry = client.post(path, json=body, headers=headers)
        assert retry.status_code == 201
        assert retry.json()["id"] == original_id
        conflict = client.post(path, json={**body, **change}, headers=headers)
        assert conflict.status_code == 409
        assert _stored_ids(path, body) == {original_id}

        for actor, status in [(w.h("parent_b"), 403), ({}, 401)]:
            denied = client.post(path, json=body, headers={**actor, "Idempotency-Key": KEY})
            assert denied.status_code == status
            assert "id" not in denied.json()
        assert _stored_ids(path, body) == {original_id}

        ids = {original_id}
        for new_headers in [
            {**headers, "Idempotency-Key": "new-start"},
            w.h("parent_a"),
            w.h("parent_a"),
        ]:
            new = client.post(path, json=body, headers=new_headers)
            assert new.status_code == 201
            assert new.json()["id"] not in ids
            ids.add(new.json()["id"])
        assert _stored_ids(path, body) == ids
        assert len(ids) == 4


@pytest.mark.parametrize("path", ["/sessions", "/activity-runs"])
def test_simultaneous_retries_store_only_one_start(path: str) -> None:
    with world(client) as w:
        body = _payload(w, path)
        headers = {**w.h("parent_a"), "Idempotency-Key": KEY}
        barrier = Barrier(4)

        def post() -> str:
            barrier.wait(timeout=10)
            response = client.post(path, json=body, headers=headers)
            assert response.status_code == 201
            return response.json()["id"]

        with ThreadPoolExecutor(max_workers=4) as pool:
            futures = [pool.submit(post) for _ in range(4)]
            ids = {future.result(timeout=15) for future in futures}
        assert len(ids) == 1
        assert _stored_ids(path, body) == ids


@pytest.mark.parametrize("path", ["/sessions", "/activity-runs"])
def test_keys_are_scoped_to_caller_and_replays_recheck_access(path: str) -> None:
    with world(client) as w:
        body = _payload(w, path)
        child_path = f"/children/{w.children['child_a']}"
        guardian = w.h("parent_a")
        grant = client.post(
            f"{child_path}/care-team",
            headers=guardian,
            json={"phone": w.phones["teacher"], "role": "teacher"},
        )
        assert grant.status_code == 201
        teacher = {**w.h("teacher"), "Idempotency-Key": KEY}
        owner_start = client.post(path, json=body, headers={**guardian, "Idempotency-Key": KEY})
        teacher_start = client.post(path, json=body, headers=teacher)
        assert owner_start.status_code == teacher_start.status_code == 201
        ids = {owner_start.json()["id"], teacher_start.json()["id"]}
        assert len(ids) == 2
        assert _stored_ids(path, body) == ids

        consent = {"version": "v2", "audio": False, "video": False, "teacher_share": False}
        changed = client.post(f"{child_path}/consent", headers=guardian, json=consent)
        assert changed.status_code == 200
        assert client.post(path, json=body, headers=teacher).status_code == 403

        consent["teacher_share"] = True
        changed = client.post(f"{child_path}/consent", headers=guardian, json=consent)
        assert changed.status_code == 200
        assert (
            client.post(path, json=body, headers=teacher).json()["id"] == teacher_start.json()["id"]
        )
        removed = client.delete(f"{child_path}/care-team/{grant.json()['id']}", headers=guardian)
        assert removed.status_code == 200
        assert client.post(path, json=body, headers=teacher).status_code == 403
        assert _stored_ids(path, body) == ids


def test_web_preflight_allows_idempotency_key() -> None:
    response = client.options(
        "/sessions",
        headers={
            "Origin": "http://localhost:8896",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type,idempotency-key",
        },
    )
    assert response.status_code == 200
    assert "idempotency-key" in response.headers["access-control-allow-headers"].lower()
