import uuid
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db import SessionLocal
from app.main import app
from app.models import SignalEvent
from tests.fixtures.auth import world

client = TestClient(app)


@pytest.mark.auth
def test_which_word_ingestion_and_score_survive_batch_retry() -> None:
    with world(client) as w:
        child_id = w.children["child_a"]
        guardian = w.h("parent_a")
        session = client.post("/sessions", headers=guardian, json={"child_id": str(child_id)})
        assert session.status_code == 201
        session_id = session.json()["id"]
        run = client.post(
            "/activity-runs",
            headers=guardian,
            json={
                "session_id": session_id,
                "activity": "which_word",
                "activity_version": "1.0.0",
                "day_index": 1,
            },
        )
        assert run.status_code == 201
        run_id = run.json()["id"]

        pairs = [("ship", "ship"), ("chip", "chip"), ("pal", "pal"), ("bal", "pal")] * 5
        events = [
            {
                "event_id": str(uuid.uuid4()),
                "child_id": str(child_id),
                "session_id": session_id,
                "activity_run_id": run_id,
                "activity": "which_word",
                "activity_version": "1.0.0",
                "event_type": "response",
                "ts_client": datetime.now(UTC).isoformat(),
                "payload": {"target": target, "selected": selected, "reaction_ms": 600},
            }
            for target, selected in pairs
        ]
        expected_payloads = {event["event_id"]: event["payload"] for event in events}

        for accepted, duplicates in [(20, 0), (0, 20)]:
            batch = client.post("/events/batch", headers=guardian, json={"events": events})
            assert batch.status_code == 200
            assert batch.json() == {
                "accepted": accepted,
                "duplicates": duplicates,
                "rejected": 0,
                "rejected_events": [],
            }
            with SessionLocal() as db:
                rows = db.scalars(select(SignalEvent).where(SignalEvent.child_id == child_id)).all()
                assert len(rows) == 20
                assert {str(row.event_id): row.payload for row in rows} == expected_payloads
                assert {
                    (row.activity, row.activity_version, row.event_type, row.source) for row in rows
                } == {("which_word", "1.0.0", "response", "game")}

            scored = client.post(f"/children/{child_id}/score", headers=w.h("admin"))
            assert scored.status_code == 200
            [score] = scored.json()["scores"]
            assert (score["dimension"], score["score"], score["confidence"]) == (
                "speech_perception",
                50.0,
                0.6,
            )
