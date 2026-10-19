import uuid
from collections.abc import Iterator
from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError

from app.db import SessionLocal
from app.main import app
from app.models import Child, Guardian, Plan, PlanModule, SupportSignal

client = TestClient(app)


@pytest.fixture
def child_id() -> Iterator[uuid.UUID]:
    db = SessionLocal()
    guardian = Guardian(
        name="Test Guardian", relationship="mother", phone=f"+92300{uuid.uuid4().int % 10**7:07d}"
    )
    db.add(guardian)
    db.flush()
    child = Child(
        guardian_id=guardian.id,
        name="Test Child",
        date_of_birth=date(2018, 1, 1),
        area="karachi",
        schooling="home_school",
        home_languages=["urdu"],
    )
    db.add(child)
    db.commit()
    ids = (child.id, guardian.id)
    db.close()
    try:
        yield ids[0]
    finally:
        db = SessionLocal()
        try:
            plan_ids = [p.id for p in db.query(Plan).filter_by(child_id=ids[0]).all()]
            db.query(PlanModule).filter(PlanModule.plan_id.in_(plan_ids)).delete(
                synchronize_session=False
            )
            db.query(Plan).filter_by(child_id=ids[0]).delete()
            db.query(SupportSignal).filter_by(child_id=ids[0]).delete()
            db.query(Child).filter_by(id=ids[0]).delete()
            db.query(Guardian).filter_by(id=ids[1]).delete()
            db.commit()
        finally:
            db.close()


def _raise(child_id: uuid.UUID, kind: str, origin: str) -> dict:
    response = client.post(
        f"/children/{child_id}/support-signals",
        json={"kind": kind, "origin": origin, "note": "noticed at home"},
    )
    assert response.status_code == 200, response.text
    return response.json()


def _modules_after_recompute(child_id: uuid.UUID) -> tuple[dict[str, float], dict]:
    body = client.post(f"/children/{child_id}/score").json()
    return {m["module"]: m["weight"] for m in body["plan"]["modules"]}, body["plan"]["rationale"]


def test_speech_concern_waits_for_human_review_before_it_reaches_the_plan(
    child_id: uuid.UUID,
) -> None:
    signal = _raise(child_id, "speech_concern", "teacher")
    assert signal["status"] == "pending_review"

    modules, _ = _modules_after_recompute(child_id)
    assert "speech_language" not in modules

    reviewer = uuid.uuid4()
    reviewed = client.patch(
        f"/support-signals/{signal['id']}",
        json={"status": "confirmed", "reviewer_id": str(reviewer)},
    )
    assert reviewed.status_code == 200
    assert reviewed.json()["reviewer_id"] == str(reviewer)
    assert reviewed.json()["reviewed_at"] is not None

    modules, rationale = _modules_after_recompute(child_id)
    assert modules == {"speech_language": 1.0}
    assert rationale["rules_fired"] == ["speech_need"]
    assert rationale["support_signals"] == {"speech_concern": [signal["id"]]}


def test_guardian_sensory_input_is_confirmed_on_arrival(child_id: uuid.UUID) -> None:
    signal = _raise(child_id, "sensory_need", "guardian")
    assert signal["status"] == "confirmed"

    modules, rationale = _modules_after_recompute(child_id)
    assert modules == {"routine_sensory": 1.0}
    assert rationale["rules_fired"] == ["sensory_need"]


def test_app_pattern_needs_human_confirmation(child_id: uuid.UUID) -> None:
    # No pattern detector exists yet; insert directly the way one would.
    db = SessionLocal()
    try:
        pattern = SupportSignal(
            child_id=child_id,
            kind="sensory_need",
            origin="app_pattern",
            status="pending_review",
            evidence={"calm_mode_toggles": 9},
        )
        db.add(pattern)
        db.commit()
        pattern_id = pattern.id
    finally:
        db.close()

    modules, _ = _modules_after_recompute(child_id)
    assert "routine_sensory" not in modules

    client.patch(
        f"/support-signals/{pattern_id}",
        json={"status": "confirmed", "reviewer_id": str(uuid.uuid4())},
    )
    modules, _ = _modules_after_recompute(child_id)
    assert modules == {"routine_sensory": 1.0}


def test_a_dismissed_signal_stops_firing(child_id: uuid.UUID) -> None:
    signal = _raise(child_id, "sensory_need", "therapist")
    client.patch(
        f"/support-signals/{signal['id']}",
        json={"status": "dismissed", "reviewer_id": str(uuid.uuid4())},
    )
    modules, _ = _modules_after_recompute(child_id)
    assert "routine_sensory" not in modules


def test_dismissed_is_terminal(child_id: uuid.UUID) -> None:
    signal = _raise(child_id, "speech_concern", "guardian")
    body = {"status": "dismissed", "reviewer_id": str(uuid.uuid4())}
    assert client.patch(f"/support-signals/{signal['id']}", json=body).status_code == 200

    again = client.patch(
        f"/support-signals/{signal['id']}",
        json={"status": "confirmed", "reviewer_id": str(uuid.uuid4())},
    )
    assert again.status_code == 409


@pytest.mark.parametrize(
    ("kind", "origin"),
    [("speech_concern", "therapist"), ("sensory_need", "teacher"), ("sensory_need", "app_pattern")],
)
def test_origin_must_fit_kind(child_id: uuid.UUID, kind: str, origin: str) -> None:
    response = client.post(
        f"/children/{child_id}/support-signals", json={"kind": kind, "origin": origin}
    )
    assert response.status_code == 422


def test_db_rejects_a_kind_origin_mismatch(child_id: uuid.UUID) -> None:
    db = SessionLocal()
    try:
        db.add(
            SupportSignal(
                child_id=child_id, kind="speech_concern", origin="app_pattern", evidence={}
            )
        )
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
    finally:
        db.close()


def test_unknown_child_404s() -> None:
    response = client.post(
        f"/children/{uuid.uuid4()}/support-signals",
        json={"kind": "sensory_need", "origin": "guardian"},
    )
    assert response.status_code == 404


def test_list_returns_the_childs_signals(child_id: uuid.UUID) -> None:
    _raise(child_id, "sensory_need", "guardian")
    _raise(child_id, "speech_concern", "teacher")
    listed = client.get(f"/children/{child_id}/support-signals").json()
    assert [s["kind"] for s in listed] == ["sensory_need", "speech_concern"]
