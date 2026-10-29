"""Struggle tiers, guardian notices, 6-week re-checks, the daily job and review queues."""

import uuid
from datetime import UTC, datetime, timedelta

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
