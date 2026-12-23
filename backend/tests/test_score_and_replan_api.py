import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.config import settings
from app.db import SessionLocal
from app.main import app
from app.models import AccessLog, Plan, SkillScore
from tests.fixtures.auth import world
from tests.fixtures.stars_not_clouds_events import make_tap

client = TestClient(app)


@pytest.mark.auth
@pytest.mark.parametrize(
    ("role", "environment", "baseline", "expected"),
    [
        ("admin", "production", False, 200),
        ("admin", "development", True, 200),
        ("admin", "production", True, 403),
        ("admin", "staging", True, 403),
        ("therapist", "production", False, 403),
        ("parent_a", "development", True, 403),
    ],
)
def test_manual_score_access(
    monkeypatch: pytest.MonkeyPatch, role: str, environment: str, baseline: bool, expected: int
) -> None:
    with world(client) as w:
        child_id = w.children["child_a"]
        path = f"/children/{child_id}/score"
        monkeypatch.setattr(settings, "env", environment)
        response = client.post(path, headers=w.h(role), params={"is_baseline": baseline})
        assert response.status_code == expected
        with SessionLocal() as db:
            entry = db.scalars(
                select(AccessLog).where(AccessLog.child_id == child_id, AccessLog.path == path)
            ).one()
            assert entry.user_id == w.users[role]
            assert entry.method == "POST"
            assert entry.access == "clinical"
            assert entry.granted == (expected == 200)


@pytest.mark.auth
def test_refused_reset_preserves_baseline_and_active_plan(monkeypatch: pytest.MonkeyPatch) -> None:
    with world(client) as w:
        child_id = w.children["child_a"]
        path = f"/children/{child_id}/score"
        monkeypatch.setattr(settings, "env", "production")
        with SessionLocal() as db:
            original_id = uuid.uuid4()
            db.add(
                SkillScore(
                    id=original_id,
                    child_id=child_id,
                    dimension="impulse_control",
                    score=72,
                    confidence=0.8,
                    is_baseline=True,
                )
            )
            db.commit()
        plan_id = client.post(path, headers=w.h("admin")).json()["plan"]["id"]
        refused = client.post(path, headers=w.h("admin"), params={"is_baseline": True})
        assert refused.status_code == 403
        with SessionLocal() as db:
            score = db.scalars(select(SkillScore).where(SkillScore.child_id == child_id)).one()
            assert score.id == original_id and score.is_baseline and score.score == 72
            plan = db.scalars(select(Plan).where(Plan.child_id == child_id)).one()
            assert str(plan.id) == plan_id and plan.status == "active"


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
