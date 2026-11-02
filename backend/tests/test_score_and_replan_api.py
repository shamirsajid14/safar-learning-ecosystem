import uuid

from fastapi.testclient import TestClient

from app.db import SessionLocal
from app.main import app
from tests.fixtures.stars_not_clouds_events import make_tap

client = TestClient(app)


def test_score_with_no_events_returns_fallback_plan(child_id: uuid.UUID) -> None:
    response = client.post(f"/children/{child_id}/score")
    assert response.status_code == 200
    body = response.json()
    assert body["scores"] == []
    modules = {m["module"]: m["weight"] for m in body["plan"]["modules"]}
    assert modules == {"confidence_builder": 0.5, "focus_attention": 0.5}
    assert body["plan"]["created_by"] == "engine"


def test_score_computes_scores_and_regenerates_plan(child_id: uuid.UUID) -> None:
    db = SessionLocal()
    try:
        # Two full runs (160 taps), all on "cloud" -> low impulse_control with estimated
        # reliability ~.79 -> low_attention rule fires. (A short run would stay below the
        # confidence >= 0.5 gate.)
        db.add_all([make_tap(child_id, "cloud", 350) for _ in range(160)])
        db.commit()
    finally:
        db.close()

    response = client.post(f"/children/{child_id}/score")
    assert response.status_code == 200
    body = response.json()

    impulse = next(s for s in body["scores"] if s["dimension"] == "impulse_control")
    assert impulse["score"] == 0.0

    modules = {m["module"]: m["weight"] for m in body["plan"]["modules"]}
    assert modules == {"focus_attention": 1.0}
    assert body["plan"]["rationale"]["rules_fired"] == ["low_attention"]
    assert body["plan"]["version"] == 1


def test_calling_score_twice_supersedes_previous_plan(child_id: uuid.UUID) -> None:
    first = client.post(f"/children/{child_id}/score")
    assert first.json()["plan"]["version"] == 1

    second = client.post(f"/children/{child_id}/score")
    assert second.json()["plan"]["version"] == 2

    current = client.get(f"/children/{child_id}/plan")
    assert current.json()["version"] == 2


def test_is_baseline_flag_propagates_to_new_scores(child_id: uuid.UUID) -> None:
    db = SessionLocal()
    try:
        db.add_all([make_tap(child_id, "star", 400) for _ in range(3)])
        db.commit()
    finally:
        db.close()

    response = client.post(f"/children/{child_id}/score", params={"is_baseline": True})
    assert response.status_code == 200
    assert all(s["is_baseline"] for s in response.json()["scores"])
