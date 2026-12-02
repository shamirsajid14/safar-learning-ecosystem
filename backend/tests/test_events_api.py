import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db import SessionLocal
from app.main import app
from app.models import SignalEvent
from tests.fixtures.children import real_child
from tests.fixtures.events import make_api_event

client = TestClient(app)


def test_events_batch_is_idempotent(child_id: uuid.UUID) -> None:
    events = [make_api_event(child_id) for _ in range(2)]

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
    bad_event = make_api_event(child_id)
    bad_event["activity"] = "not_a_real_activity"
    events = [make_api_event(child_id), bad_event]

    response = client.post("/events/batch", json={"events": events})
    assert response.status_code == 200
    assert response.json() == {
        "accepted": 1,
        "duplicates": 0,
        "rejected": 1,
        "rejected_events": [{"event_id": bad_event["event_id"], "reason": "unregistered_activity"}],
    }


def test_events_batch_all_rejected_skips_insert(child_id: uuid.UUID) -> None:
    bad_event = make_api_event(child_id)
    bad_event["activity"] = "not_a_real_activity"

    response = client.post("/events/batch", json={"events": [bad_event]})
    assert response.status_code == 200
    assert response.json()["rejected_events"] == [
        {"event_id": bad_event["event_id"], "reason": "unregistered_activity"}
    ]
    assert response.json()["accepted"] == 0


@pytest.mark.parametrize("mismatch", ["session", "child", "activity", "missing_run"])
def test_events_batch_rejects_mismatched_run_context(child_id: uuid.UUID, mismatch: str) -> None:
    with real_child() as other_child_id:
        valid = make_api_event(child_id)
        invalid = {**valid, "event_id": str(uuid.uuid4())}
        if mismatch == "session":
            invalid["session_id"] = make_api_event(child_id)["session_id"]
        elif mismatch == "child":
            invalid["child_id"] = str(other_child_id)
        elif mismatch == "activity":
            invalid["activity"] = "watch_the_pond"
        else:
            invalid["activity_run_id"] = str(uuid.uuid4())

        response = client.post("/events/batch", json={"events": [valid, invalid]})
        assert response.status_code == 200
        assert response.json() == {
            "accepted": 1,
            "duplicates": 0,
            "rejected": 1,
            "rejected_events": [{"event_id": invalid["event_id"], "reason": "invalid_run_context"}],
        }

        replay = client.post("/events/batch", json={"events": [valid]})
        assert replay.status_code == 200
        assert replay.json() == {
            "accepted": 0,
            "duplicates": 1,
            "rejected": 0,
            "rejected_events": [],
        }
        with SessionLocal() as db:
            [stored] = db.scalars(
                select(SignalEvent).where(SignalEvent.child_id.in_([child_id, other_child_id]))
            ).all()
            assert str(stored.event_id) == valid["event_id"]
            assert stored.payload == valid["payload"]
