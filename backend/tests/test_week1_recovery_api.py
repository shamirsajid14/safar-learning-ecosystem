import uuid
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from app.db import SessionLocal
from app.main import app
from app.models import AccessLog
from tests.fixtures.auth import World, world

pytestmark = pytest.mark.auth
client = TestClient(app)
TRIAL_ORDER = ["go", "nogo", "go", "go"] * 20


def _start(w: World, *, order: list[str] | None = TRIAL_ORDER, day: int = 1) -> tuple[str, str]:
    response = client.post(
        "/sessions", headers=w.h("parent_a"), json={"child_id": str(w.children["child_a"])}
    )
    assert response.status_code == 201
    session_id = response.json()["id"]
    response = client.post(
        "/activity-runs",
        headers=w.h("parent_a"),
        json={
            "session_id": session_id,
            "activity": "stars_not_clouds",
            "activity_version": "2.0.0",
            "day_index": day,
            "trial_order": order,
        },
    )
    assert response.status_code == 201
    return session_id, response.json()["id"]


def test_today_returns_open_run_order_and_accepted_ids_to_own_guardian() -> None:
    with world(client) as w:
        child_id = str(w.children["child_a"])
        session_id, run_id = _start(w)
        event_id = uuid.uuid5(uuid.UUID(run_id), "stars_not_clouds:response:0")
        event = {
            "event_id": str(event_id),
            "child_id": child_id,
            "session_id": session_id,
            "activity_run_id": run_id,
            "activity": "stars_not_clouds",
            "activity_version": "2.0.0",
            "event_type": "response",
            "ts_client": datetime.now(UTC).isoformat(),
            "payload": {"trial_type": "go", "responded": False, "reaction_ms": None},
        }
        headers = w.h("parent_a")
        sent = client.post("/events/batch", json={"events": [event]}, headers=headers)
        assert sent.json()["accepted"] == 1
        resent = client.post("/events/batch", json={"events": [event]}, headers=headers)
        assert resent.json()["duplicates"] == 1
        path = f"/children/{child_id}/today"
        assert client.get(path, headers=headers).json()["resumable_run"] == {
            "session_id": session_id,
            "run_id": run_id,
            "activity": "stars_not_clouds",
            "activity_version": "2.0.0",
            "trial_order": TRIAL_ORDER,
            "accepted_event_ids": [str(event_id)],
        }
        assert (
            client.get(f"/children/{w.children['child_b']}/today", headers=w.h("parent_b")).json()[
                "resumable_run"
            ]
            is None
        )

        refused = client.get(path, headers=w.h("parent_b"))
        assert refused.status_code == 403
        assert refused.json() == {"detail": "no access to this child"}
        assert (
            client.patch(f"/sessions/{session_id}", json={}, headers=w.h("parent_b")).status_code
            == 403
        )
        assert (
            client.patch(
                f"/activity-runs/{run_id}", json={"status": "quit"}, headers=w.h("parent_b")
            ).status_code
            == 403
        )
        with SessionLocal() as db:
            assert (
                db.query(AccessLog)
                .filter_by(path=path, user_id=w.users["parent_b"], access="view", granted=False)
                .count()
                == 1
            )


@pytest.mark.parametrize("status", ["completed", "skipped", "quit"])
def test_finished_activity_does_not_restore_a_sibling_open_run(status: str) -> None:
    with world(client) as w:
        headers = w.h("parent_a")
        _, run_id = _start(w)
        _start(w)
        result = client.patch(f"/activity-runs/{run_id}", headers=headers, json={"status": status})
        assert result.status_code == 200
        today = client.get(f"/children/{w.children['child_a']}/today", headers=headers).json()
        assert today["resumable_run"] is None
        assert today["finished_activities"] == ["stars_not_clouds"]


def test_today_ignores_legacy_runs_closed_sessions_and_other_days() -> None:
    with world(client) as w:
        headers = w.h("parent_a")
        _start(w, order=None)
        _start(w, day=4)
        session_id, _ = _start(w)
        assert client.patch(f"/sessions/{session_id}", json={}, headers=headers).status_code == 200
        today = client.get(f"/children/{w.children['child_a']}/today", headers=headers).json()
        assert today["resumable_run"] is None
        assert today["finished_activities"] == []


def test_trial_order_must_match_week1_stars_v2_contract() -> None:
    with world(client) as w:
        headers = w.h("parent_a")
        session_id = client.post(
            "/sessions", headers=headers, json={"child_id": str(w.children["child_a"])}
        ).json()["id"]
        body = {
            "session_id": session_id,
            "activity": "stars_not_clouds",
            "activity_version": "2.0.0",
            "day_index": 1,
            "trial_order": TRIAL_ORDER,
        }
        for invalid in (
            {"activity": "which_word"},
            {"activity_version": "1.0.0"},
            {"day_index": None},
            {"trial_order": ["go"] * 80},
            {"trial_order": ["go", "nogo"]},
        ):
            assert (
                client.post("/activity-runs", json={**body, **invalid}, headers=headers).status_code
                == 422
            )
