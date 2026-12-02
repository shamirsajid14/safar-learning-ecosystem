"""Struggle tiers, guardian notices, 6-week re-checks, the daily job and review queues."""

import uuid
from datetime import UTC, datetime, timedelta
from statistics import NormalDist

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from app.db import SessionLocal
from app.jobs.daily import run as run_daily
from app.main import app
from app.models import (
    ActivityRun,
    ChildSession,
    GuardianNotice,
    Plan,
    Recheck,
    SafetyFlag,
    SkillScore,
    Week1Progress,
)
from app.rechecks.service import RECHECK_ACTIVITIES, schedule_if_due
from app.struggle.service import (
    TIER2_RULE,
    check_persistent_struggle,
    guardian_notices_due,
    tier1_activities,
)
from tests.fixtures.auth import world
from tests.fixtures.children import real_child
from tests.fixtures.events import make_event

client = TestClient(app)
NOW = datetime.now(UTC)


def add_session(
    child_id: uuid.UUID,
    started: datetime,
    quits: dict[str, int] | None = None,
    retries: dict[str, int] | None = None,
    mood_after: int | None = None,
) -> uuid.UUID:
    db = SessionLocal()
    try:
        session = ChildSession(child_id=child_id, started_at=started, mood_after=mood_after)
        db.add(session)
        db.flush()
        for activity, n in (quits or {}).items():
            db.add_all(
                ActivityRun(
                    session_id=session.id,
                    activity=activity,
                    activity_version="1.0.0",
                    status="quit",
                    started_at=started,
                )
                for _ in range(n)
            )
        for activity, n in (retries or {}).items():
            for _ in range(n):
                event = make_event(child_id, activity, "retry", {})
                event.session_id = session.id
                db.add(event)
        db.commit()
        return session.id
    finally:
        db.close()


def cleanup(child_id: uuid.UUID) -> None:
    db = SessionLocal()
    try:
        db.execute(delete(GuardianNotice).where(GuardianNotice.child_id == child_id))
        db.execute(delete(Recheck).where(Recheck.child_id == child_id))
        db.commit()
    finally:
        db.close()


# --- tier 1 ---------------------------------------------------------------------------


def test_tier1_counts_quits_and_retries_per_activity() -> None:
    with real_child() as child_id:
        session = add_session(
            child_id,
            NOW,
            quits={"stars_not_clouds": 3, "watch_the_pond": 2},
            retries={"which_word": 3, "oops_try_again": 5},
        )
        db = SessionLocal()
        try:
            # oops_try_again retries are the persistence the game measures, not struggle.
            assert tier1_activities(db, session) == ["stars_not_clouds", "which_word"]
        finally:
            db.close()


def test_struggle_endpoint_lists_activities_to_ease_off() -> None:
    with real_child() as child_id:
        session = add_session(child_id, NOW, quits={"copy_the_pattern": 3})
        body = client.get(f"/sessions/{session}/struggle").json()
        assert body["ease_off"] == ["copy_the_pattern"]


# --- tier 2 ---------------------------------------------------------------------------


def test_three_struggle_sessions_in_a_week_open_one_flag() -> None:
    with real_child() as child_id:
        add_session(child_id, NOW - timedelta(days=6), mood_after=-2)
        add_session(child_id, NOW - timedelta(days=3), quits={"stars_not_clouds": 3})
        add_session(child_id, NOW - timedelta(days=1), mood_after=1)  # a good day
        db = SessionLocal()
        try:
            assert check_persistent_struggle(db, child_id, NOW) is None
            add_session(child_id, NOW, mood_after=-1)
            flag = check_persistent_struggle(db, child_id, NOW)
            assert flag is not None
            db.commit()
            assert len(flag.evidence["sessions"]) == 3
            assert check_persistent_struggle(db, child_id, NOW) is None  # already open
        finally:
            db.close()


def test_struggle_older_than_a_week_does_not_count() -> None:
    with real_child() as child_id:
        for days_ago in (20, 15, 9):
            add_session(child_id, NOW - timedelta(days=days_ago), mood_after=-2)
        db = SessionLocal()
        try:
            assert check_persistent_struggle(db, child_id, NOW) is None
        finally:
            db.close()


# --- guardian notices -----------------------------------------------------------------


def test_notice_only_after_struggle_on_two_different_days() -> None:
    with real_child() as child_id:
        try:
            add_session(child_id, NOW - timedelta(hours=2), quits={"watch_the_pond": 3})
            add_session(child_id, NOW, quits={"watch_the_pond": 3})
            db = SessionLocal()
            try:
                # Same day twice: the app is still trying other approaches.
                if (NOW - timedelta(hours=2)).date() == NOW.date():
                    assert guardian_notices_due(db, child_id, NOW) == []
                add_session(child_id, NOW - timedelta(days=3), quits={"watch_the_pond": 3})
                notices = guardian_notices_due(db, child_id, NOW)
                assert [(n.activity, n.area) for n in notices] == [
                    ("watch_the_pond", "sustained_attention")
                ]
                db.commit()
                assert guardian_notices_due(db, child_id, NOW) == []  # not again so soon
            finally:
                db.close()

            listed = client.get(f"/children/{child_id}/notices").json()
            assert [n["area"] for n in listed] == ["sustained_attention"]
            read = client.post(f"/children/{child_id}/notices/{listed[0]['id']}/read")
            assert read.json()["read_at"] is not None
        finally:
            cleanup(child_id)


# --- re-checks ------------------------------------------------------------------------


def finish_week1(child_id: uuid.UUID, days_ago: int) -> None:
    db = SessionLocal()
    try:
        db.add_all(
            Week1Progress(
                child_id=child_id, day_index=d, completed_at=NOW - timedelta(days=days_ago)
            )
            for d in range(1, 8)
        )
        db.commit()
    finally:
        db.close()


def test_recheck_opens_after_six_weeks() -> None:
    with real_child() as child_id:
        try:
            finish_week1(child_id, days_ago=41)
            db = SessionLocal()
            try:
                assert schedule_if_due(db, child_id, NOW) is None
                assert schedule_if_due(db, child_id, NOW + timedelta(days=2)) is not None
                db.commit()
                assert schedule_if_due(db, child_id, NOW + timedelta(days=2)) is None
            finally:
                db.close()
        finally:
            cleanup(child_id)


def test_recheck_runs_through_today_and_recomputes_when_done() -> None:
    with real_child() as child_id:
        try:
            finish_week1(child_id, days_ago=43)
            db = SessionLocal()
            try:
                assert run_daily(db, NOW)["rechecks"] >= 1
            finally:
                db.close()

            today = client.get(f"/children/{child_id}/today").json()
            assert today["phase"] == "recheck"
            assert today["recheck_sequence"] == 1
            assert today["activities"] == list(RECHECK_ACTIVITIES)

            session = client.post("/sessions", json={"child_id": str(child_id)}).json()
            for i, activity in enumerate(RECHECK_ACTIVITIES):
                run = client.post(
                    "/activity-runs",
                    json={
                        "session_id": session["id"],
                        "activity": activity,
                        "activity_version": "1.0.0",
                    },
                ).json()
                status = "skipped" if i == 0 else "completed"  # a skip still finishes it
                client.patch(f"/activity-runs/{run['id']}", json={"status": status})

            db = SessionLocal()
            try:
                recheck = db.scalars(select(Recheck).where(Recheck.child_id == child_id)).one()
                assert recheck.completed_at is not None
                assert db.scalars(select(Plan).where(Plan.child_id == child_id)).first()
            finally:
                db.close()
            assert client.get(f"/children/{child_id}/today").json()["phase"] == "plan"
        finally:
            cleanup(child_id)


def post_responses(child_id: uuid.UUID, run: dict, payloads: list[dict]) -> None:
    activity = run["activity"]
    events = [
        {
            "event_id": str(uuid.uuid5(uuid.UUID(run["id"]), f"{activity}:response:{i}")),
            "child_id": str(child_id),
            "session_id": run["session_id"],
            "activity_run_id": run["id"],
            "activity": activity,
            "activity_version": run["activity_version"],
            "event_type": "response",
            "ts_client": NOW.isoformat(),
            "payload": payload,
        }
        for i, payload in enumerate(payloads)
    ]
    response = client.post("/events/batch", json={"events": events})
    assert response.status_code == 200
    assert response.json() == {
        "accepted": len(payloads),
        "duplicates": 0,
        "rejected": 0,
        "rejected_events": [],
    }


def stars_responses(n_withheld: int) -> list[dict]:
    # Each run contributes 20 go hits and 20 no-go trials.
    trials = [("go", True)] * 20 + [("nogo", True)] * (20 - n_withheld)
    trials += [("nogo", False)] * n_withheld
    return [
        {
            "trial_type": trial_type,
            "responded": responded,
            "reaction_ms": 600 if responded else None,
        }
        for trial_type, responded in trials
    ]


def recheck_snapshot(child_id: uuid.UUID) -> tuple[list[tuple], list[tuple], list[tuple]]:
    with SessionLocal() as db:
        rechecks = db.execute(
            select(Recheck.id, Recheck.sequence, Recheck.due_at, Recheck.completed_at)
            .where(Recheck.child_id == child_id)
            .order_by(Recheck.sequence)
        )
        scores = db.execute(
            select(
                SkillScore.id,
                SkillScore.dimension,
                SkillScore.score,
                SkillScore.confidence,
                SkillScore.is_baseline,
            )
            .where(SkillScore.child_id == child_id)
            .order_by(SkillScore.is_baseline.desc(), SkillScore.dimension, SkillScore.id)
        )
        plans = db.execute(
            select(Plan.id, Plan.version, Plan.status, Plan.created_by)
            .where(Plan.child_id == child_id)
            .order_by(Plan.version)
        )
        return (
            [tuple(row) for row in rechecks],
            [tuple(row) for row in scores],
            [tuple(row) for row in plans],
        )


def test_six_week_recheck_preserves_baseline_and_replans_once(child_id: uuid.UUID) -> None:
    child_path = f"/children/{child_id}"
    session = client.post("/sessions", json={"child_id": str(child_id)})
    assert session.status_code == 201
    baseline_run = client.post(
        "/activity-runs",
        json={
            "session_id": session.json()["id"],
            "activity": "stars_not_clouds",
            "activity_version": "2.0.0",
            "day_index": 1,
        },
    )
    assert baseline_run.status_code == 201
    post_responses(child_id, baseline_run.json(), stars_responses(n_withheld=0))
    assert (
        client.patch(
            f"/activity-runs/{baseline_run.json()['id']}", json={"status": "completed"}
        ).status_code
        == 200
    )
    finish_week1(child_id, days_ago=42)
    baseline = client.post(f"{child_path}/score", params={"is_baseline": True})
    assert baseline.status_code == 200
    first_plan_id = baseline.json()["plan"]["id"]
    rechecks, [baseline_score], plans = recheck_snapshot(child_id)
    assert rechecks == []
    assert baseline_score[1:] == ("impulse_control", 0.0, 0.48, True)
    assert plans == [(uuid.UUID(first_plan_id), 1, "active", "engine")]
    assert baseline.json()["plan"]["rationale"]["rules_fired"] == ["fallback_no_rules_fired"]

    with SessionLocal() as db:
        assert schedule_if_due(db, child_id, NOW - timedelta(microseconds=1)) is None
        db.commit()
    assert recheck_snapshot(child_id)[0] == []
    today = client.get(f"{child_path}/today")
    assert today.status_code == 200
    assert (today.json()["phase"], today.json()["plan_id"]) == ("plan", first_plan_id)

    with SessionLocal() as db:
        opened = schedule_if_due(db, child_id, NOW)
        assert opened is not None
        opened_id = opened.id
        db.commit()
    with SessionLocal() as db:
        assert schedule_if_due(db, child_id, NOW) is None
        db.commit()
    assert recheck_snapshot(child_id)[0] == [(opened_id, 1, NOW, None)]

    session = client.post("/sessions", json={"child_id": str(child_id)})
    assert session.status_code == 201
    activities = list(RECHECK_ACTIVITIES)
    versions = {
        "stars_not_clouds": "2.0.0",
        "watch_the_pond": "2.0.0",
        "how_does_she_feel": "2.0.0",
        "oops_try_again": "1.1.0",
    }
    responses = {
        "stars_not_clouds": stars_responses(n_withheld=2),
        "level_choice": [
            {"phase": "round", "level": "practice", "success": True},
            {"phase": "choice", "choice_point": 1, "chosen_level": "practice", "door_position": 0},
        ],
    }
    for i, activity in enumerate(activities):
        today = client.get(f"{child_path}/today")
        assert today.status_code == 200
        assert today.json()["phase"] == "recheck"
        assert today.json()["recheck_sequence"] == 1
        assert today.json()["activities"] == activities[i:]

        run = client.post(
            "/activity-runs",
            json={
                "session_id": session.json()["id"],
                "activity": activity,
                "activity_version": versions.get(activity, "1.0.0"),
            },
        )
        assert run.status_code == 201
        if activity in responses:
            post_responses(child_id, run.json(), responses[activity])

        # The other games are skipped and contribute no score evidence.
        completion_path = f"/activity-runs/{run.json()['id']}"
        completion = {"status": "completed" if activity in responses else "skipped"}
        finished = client.patch(completion_path, json=completion)
        assert finished.status_code == 200
        if i < len(activities) - 1:
            assert recheck_snapshot(child_id) == (
                [(opened_id, 1, NOW, None)],
                [baseline_score],
                plans,
            )

    completed = recheck_snapshot(child_id)
    [recheck], [saved_baseline, impulse_score, confidence_score], [old_plan, new_plan] = completed
    assert recheck[:3] == (opened_id, 1, NOW)
    assert recheck[3] is not None
    assert saved_baseline == baseline_score
    # Pool both runs: 40 hits and 38 false alarms, each out of 40 trials.
    z = NormalDist().inv_cdf
    expected_score = round(100 * (z(40.5 / 41) - z(38.5 / 41)) / 3, 1)
    assert impulse_score[0] != baseline_score[0]
    assert impulse_score[1:] == ("impulse_control", expected_score, 0.65, False)
    assert confidence_score[1:] == ("self_confidence", 100.0, 0.14, False)
    assert old_plan == (uuid.UUID(first_plan_id), 1, "superseded", "engine")
    assert new_plan[0] != old_plan[0]
    assert new_plan[1:] == (2, "active", "engine")

    plan = client.get(f"{child_path}/plan")
    assert plan.status_code == 200
    assert plan.json()["id"] == str(new_plan[0])
    assert plan.json()["rationale"]["rules_fired"] == ["low_attention"]
    assert plan.json()["modules"] == [{"module": "focus_attention", "weight": 1.0}]
    today = client.get(f"{child_path}/today")
    assert today.status_code == 200
    assert (today.json()["phase"], today.json()["plan_id"]) == ("plan", plan.json()["id"])

    retried = client.patch(completion_path, json=completion)
    assert retried.status_code == 200
    assert finished.json()["ended_at"] is not None
    assert retried.json()["ended_at"] == finished.json()["ended_at"]
    assert recheck_snapshot(child_id) == completed


# --- review queues --------------------------------------------------------------------


@pytest.mark.auth
def test_admin_team_works_the_safety_flag_queue() -> None:
    with world(client) as w:
        child = w.children["child_a"]
        db = SessionLocal()
        try:
            flag = SafetyFlag(child_id=child, rule=TIER2_RULE, evidence={})
            db.add(flag)
            db.commit()
            flag_id = flag.id
        finally:
            db.close()

        assert client.get("/safety-flags", headers=w.h("parent_a")).status_code == 403
        queue = client.get("/safety-flags", headers=w.h("admin")).json()
        assert str(flag_id) in {f["id"] for f in queue}

        path = f"/safety-flags/{flag_id}"
        reviewed = client.patch(
            path, json={"status": "referred", "note": "called the school"}, headers=w.h("admin")
        ).json()
        assert reviewed["status"] == "referred"
        assert reviewed["reviewer_id"] == str(w.users["admin"])
        assert reviewed["evidence"]["reviews"][0]["note"] == "called the school"
        again = client.patch(path, json={"status": "dismissed"}, headers=w.h("admin"))
        assert again.status_code == 409

        assert client.get("/support-signals", headers=w.h("admin")).status_code == 200
        assert client.get("/support-signals", headers=w.h("parent_a")).status_code == 403
