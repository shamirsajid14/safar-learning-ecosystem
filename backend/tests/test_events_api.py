import uuid
from datetime import UTC, datetime

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _make_event(event_id: uuid.UUID, child_id: uuid.UUID) -> dict:
    return {
        "event_id": str(event_id),
        "child_id": str(child_id),
        "session_id": str(uuid.uuid4()),
        "activity_run_id": str(uuid.uuid4()),
        "activity": "stars_not_clouds",
        "activity_version": "1.0.0",
        "event_type": "tap",
        "ts_client": datetime.now(UTC).isoformat(),
        "payload": {"target": "cloud", "correct": False, "reaction_ms": 412},
    }


def test_events_batch_is_idempotent(child_id: uuid.UUID) -> None:
    events = [_make_event(uuid.uuid4(), child_id) for _ in range(2)]

    first = client.post("/events/batch", json={"events": events})
    assert first.status_code == 200
    assert first.json() == {
        "accepted": 2,
        "duplicates": 0,
        "rejected": 0,
        "rejected_events": [],
    }

    second = client.post("/events/batch", json={"events": events})
    assert second.status_code == 200
    assert second.json() == {
        "accepted": 0,
        "duplicates": 2,
        "rejected": 0,
        "rejected_events": [],
    }


def test_events_batch_empty() -> None:
    response = client.post("/events/batch", json={"events": []})
    assert response.status_code == 200
    assert response.json() == {
        "accepted": 0,
        "duplicates": 0,
        "rejected": 0,
        "rejected_events": [],
    }


def test_events_batch_rejects_unregistered_activity(child_id: uuid.UUID) -> None:
    bad_event = _make_event(uuid.uuid4(), child_id)
    bad_event["activity"] = "not_a_real_activity"
    events = [_make_event(uuid.uuid4(), child_id), bad_event]

    response = client.post("/events/batch", json={"events": events})
    assert response.status_code == 200
    assert response.json() == {
        "accepted": 1,
        "duplicates": 0,
        "rejected": 1,
        "rejected_events": [{"event_id": bad_event["event_id"], "reason": "unregistered_activity"}],
    }


def test_events_batch_all_rejected_skips_insert(child_id: uuid.UUID) -> None:
    bad_event = _make_event(uuid.uuid4(), child_id)
    bad_event["activity"] = "not_a_real_activity"

    response = client.post("/events/batch", json={"events": [bad_event]})
    assert response.status_code == 200
    assert response.json()["rejected_events"] == [
        {"event_id": bad_event["event_id"], "reason": "unregistered_activity"}
    ]
    assert response.json()["accepted"] == 0
