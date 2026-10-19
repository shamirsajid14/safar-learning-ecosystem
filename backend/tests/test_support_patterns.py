import uuid
from datetime import UTC, datetime, timedelta

from app.db import SessionLocal
from app.models import SafetyFlag, SignalEvent, SkillScore, SupportSignal
from app.scoring.pipeline import recompute_and_replan
from app.support.patterns import MIN_REDUCTIONS, detect_comfort_patterns
from tests.fixtures.children import real_child


def _setting(
    child_id: uuid.UUID, session_id: uuid.UUID, minute: int, setting: str, value: str
) -> SignalEvent:
    return SignalEvent(
        event_id=uuid.uuid4(),
        child_id=child_id,
        session_id=session_id,
        activity_run_id=uuid.uuid4(),
        activity="sensory_setup",
        activity_version="1.0.0",
        event_type="setting_changed",
        ts_client=datetime(2026, 10, 1, tzinfo=UTC) + timedelta(minutes=minute),
        payload={"setting": setting, "value": value},
    )


def _log_reductions(child_id: uuid.UUID, per_session: int, sessions: int) -> None:
    db = SessionLocal()
    try:
        # Day-1 setup session: lots of changes out of novelty - excluded from the pattern.
        first = uuid.uuid4()
        events = [_setting(child_id, first, i, "calm_mode", "on") for i in range(10)]
        minute = 100
        for _ in range(sessions):
            session = uuid.uuid4()
            for _ in range(per_session):
                events.append(_setting(child_id, session, minute, "volume", "down"))
                minute += 1
        db.add_all(events)
        db.commit()
    finally:
        db.close()


def test_frequent_reductions_across_sessions_open_a_pending_signal() -> None:
    with real_child() as child_id:
        _log_reductions(child_id, per_session=2, sessions=3)
        db = SessionLocal()
        try:
            opened = detect_comfort_patterns(db, child_id)
            db.commit()
            assert len(opened) == 1
            assert opened[0].origin == "app_pattern"
            assert opened[0].status == "pending_review"  # a human must confirm it
            assert opened[0].evidence["n_reductions"] == MIN_REDUCTIONS
            assert opened[0].evidence["n_sessions"] == 3

            # Idempotent while pending.
            assert detect_comfort_patterns(db, child_id) == []
        finally:
            db.close()


def test_first_session_novelty_alone_never_opens_a_signal() -> None:
    with real_child() as child_id:
        _log_reductions(child_id, per_session=0, sessions=0)
        db = SessionLocal()
        try:
            assert detect_comfort_patterns(db, child_id) == []
        finally:
            db.close()


def test_reductions_concentrated_in_one_session_do_not_count() -> None:
    with real_child() as child_id:
        _log_reductions(child_id, per_session=8, sessions=1)
        db = SessionLocal()
        try:
            assert detect_comfort_patterns(db, child_id) == []
        finally:
            db.close()


def test_a_dismissed_pattern_reopens_only_after_it_grows() -> None:
    with real_child() as child_id:
        _log_reductions(child_id, per_session=2, sessions=3)
        db = SessionLocal()
        try:
            signal = detect_comfort_patterns(db, child_id)[0]
            signal.status = "dismissed"
            db.commit()
            assert detect_comfort_patterns(db, child_id) == []
        finally:
            db.close()

        _log_reductions(child_id, per_session=2, sessions=3)
        db = SessionLocal()
        try:
            assert len(detect_comfort_patterns(db, child_id)) == 1
            db.commit()
        finally:
            db.close()


def test_pipeline_runs_safety_flags_and_pattern_detection_after_recompute() -> None:
    with real_child() as child_id:
        _log_reductions(child_id, per_session=2, sessions=3)
        db = SessionLocal()
        try:
            # A very low, confident self_confidence score -> the safety rule must fire.
            db.add(
                SkillScore(
                    child_id=child_id,
                    dimension="self_confidence",
                    score=5.0,
                    confidence=0.9,
                    is_baseline=False,
                    evidence={},
                )
            )
            db.commit()

            _, plan = recompute_and_replan(db, child_id)

            flags = db.query(SafetyFlag).filter_by(child_id=child_id).all()
            assert [f.rule for f in flags] == ["very_low_self_confidence"]
            pending = db.query(SupportSignal).filter_by(child_id=child_id).all()
            assert [(s.origin, s.status) for s in pending] == [("app_pattern", "pending_review")]
            # Pending patterns never reach the plan.
            assert "sensory_need" not in plan.rationale["rules_fired"]
        finally:
            db.close()
