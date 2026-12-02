import uuid
from datetime import UTC, datetime
from statistics import NormalDist

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db import SessionLocal
from app.main import app
from app.models import SignalEvent, SkillScore
from tests.fixtures.auth import world

client = TestClient(app)


@pytest.mark.auth
def test_watch_the_pond_ingestion_and_score_survive_batch_retry() -> None:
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
                "activity": "watch_the_pond",
                "activity_version": "2.0.0",
                "day_index": 2,
            },
        )
        assert run.status_code == 201
        run_id = run.json()["id"]

        trials = (
            [("target", True, False)] * 2
            + [("target", False, False), ("nontarget", True, False)]
            + [("nontarget", False, False)] * 6
            + [("target", False, True)]
        )
        events = [
            {
                "event_id": str(uuid.uuid4()),
                "child_id": str(child_id),
                "session_id": session_id,
                "activity_run_id": run_id,
                "activity": "watch_the_pond",
                "activity_version": "2.0.0",
                "event_type": "response",
                "ts_client": datetime.now(UTC).isoformat(),
                "payload": {
                    "trial_type": trial_type,
                    "responded": responded,
                    "reaction_ms": 600 if responded else None,
                    "time_bucket": bucket,
                    "distractor": distractor,
                },
            }
            for bucket, (trial_type, responded, distractor) in enumerate(trials)
        ]
        expected_payloads = {event["event_id"]: event["payload"] for event in events}

        # Clean trials: 2 hits in 3 targets and 1 false alarm in 7 nontargets.
        z = NormalDist().inv_cdf
        sensitivity = z(2.5 / 4) - z(1.5 / 8)
        expected_score = round(100 * sensitivity / 3, 1)
        # Ten clean trials for Spearman–Brown, with no quit penalty.
        length_factor = 10 / 80
        expected_confidence = round(0.65 * length_factor / (0.35 + 0.65 * length_factor), 2)

        for accepted, duplicates in [(11, 0), (0, 11)]:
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
                assert len(rows) == 11
                assert {str(row.event_id): row.payload for row in rows} == expected_payloads
                assert {
                    (row.activity, row.activity_version, row.event_type, row.source) for row in rows
                } == {("watch_the_pond", "2.0.0", "response", "game")}
                assert {str(row.session_id) for row in rows} == {session_id}
                assert {str(row.activity_run_id) for row in rows} == {run_id}

            scored = client.post(f"/children/{child_id}/score", headers=w.h("admin"))
            assert scored.status_code == 200
            [score] = scored.json()["scores"]
            assert (score["dimension"], score["score"], score["confidence"]) == (
                "sustained_attention",
                expected_score,
                expected_confidence,
            )
            with SessionLocal() as db:
                stored_score = db.scalars(
                    select(SkillScore).where(
                        SkillScore.child_id == child_id,
                        SkillScore.dimension == "sustained_attention",
                        SkillScore.computed_at == datetime.fromisoformat(score["computed_at"]),
                    )
                ).one()
                evidence = stored_score.evidence
            assert evidence["payload_version"] == 2
            assert evidence["n_clean_trials"] == 10
            assert evidence["n_distractor_trials"] == 1
            assert evidence["omission_rate"] == 0.333
            assert evidence["commission_rate"] == 0.143
            assert evidence["distractor_cost"] == 80.0
