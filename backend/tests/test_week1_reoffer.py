import uuid

from fastapi.testclient import TestClient

from app.db import SessionLocal
from app.main import app
from app.models import ActivityRun, ChildSession, Week1Progress
from app.week1.gate import activities_to_reoffer
from tests.fixtures.children import real_child

client = TestClient(app)


def _run(child_id: uuid.UUID, activity: str, day: int, status: str) -> None:
    db = SessionLocal()
    try:
        session = ChildSession(child_id=child_id, device_info={})
        db.add(session)
        db.flush()
        db.add(
            ActivityRun(
                session_id=session.id,
                activity=activity,
                activity_version="1.0.0",
                day_index=day,
                status=status,
            )
        )
        db.commit()
    finally:
        db.close()


def _reoffer(child_id: uuid.UUID, day: int) -> list[str]:
    db = SessionLocal()
    try:
        return activities_to_reoffer(db, child_id, day)
    finally:
        db.close()


def test_a_skipped_activity_is_reoffered_on_a_later_day() -> None:
    with real_child() as child_id:
        _run(child_id, "which_word", 1, "skipped")
        assert _reoffer(child_id, 1) == []  # not on the same day
        assert _reoffer(child_id, 2) == ["which_word"]


def test_a_reoffer_happens_only_once() -> None:
    with real_child() as child_id:
        _run(child_id, "which_word", 1, "skipped")
        # The re-offered run is logged on day 2, where which_word isn't scheduled.
        _run(child_id, "which_word", 2, "skipped")
        assert _reoffer(child_id, 3) == []


def test_completed_or_quit_activities_are_not_reoffered() -> None:
    with real_child() as child_id:
        _run(child_id, "which_word", 1, "completed")
        _run(child_id, "sensory_setup", 1, "quit")  # chose to stop: a comfort signal
        assert _reoffer(child_id, 2) == []


def test_a_repeat_later_in_the_week_covers_an_earlier_skip() -> None:
    with real_child() as child_id:
        _run(child_id, "stars_not_clouds", 1, "skipped")
        _run(child_id, "stars_not_clouds", 4, "completed")
        assert _reoffer(child_id, 5) == []


def test_nothing_is_reoffered_on_a_day_that_schedules_it_anyway() -> None:
    with real_child() as child_id:
        _run(child_id, "stars_not_clouds", 1, "skipped")
        assert _reoffer(child_id, 4) == []  # day 4 plays it as the scheduled repeat


def test_today_lists_reoffers_after_the_schedule() -> None:
    with real_child() as child_id:
        _run(child_id, "which_word", 1, "skipped")
        db = SessionLocal()
        try:
            db.add(Week1Progress(child_id=child_id, day_index=1))
            db.commit()
        finally:
            db.close()

        body = client.get(f"/children/{child_id}/today").json()

        assert body["day_index"] == 2
        assert body["reoffer"] == ["which_word"]
