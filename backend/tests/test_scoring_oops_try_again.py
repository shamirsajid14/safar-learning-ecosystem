import uuid

from app.scoring.oops_try_again import score_oops_try_again
from tests.fixtures.events import make_event


def test_no_retries_or_quits_returns_no_scores() -> None:
    assert score_oops_try_again([], uuid.uuid4()) == []


def test_persistence_index_counts_setbacks_followed_by_a_retry() -> None:
    child_id = uuid.uuid4()
    day_3, day_5, day_7 = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    retry = {"setback_id": "s1", "time_to_retry_ms": 1000}
    events = [
        # Setback 1: retried three times - still one setback with a retry.
        *[make_event(child_id, "oops_try_again", "retry", retry, day_3) for _ in range(3)],
        # Setback 2: retried once.
        make_event(child_id, "oops_try_again", "retry", {"setback_id": "s2"}, day_5),
        # Setback 3: chose "do something else" - a comfort signal, never a fail.
        make_event(child_id, "oops_try_again", "quit", {"setback_id": "s3"}, day_7),
    ]

    persistence = score_oops_try_again(events, child_id)[0]

    assert persistence.dimension == "self_confidence"
    assert persistence.score == 66.7
    assert persistence.evidence["n_setbacks"] == 3
    assert persistence.evidence["retries_counted"] == 4
    assert persistence.evidence["avg_time_to_retry_ms"] == 1000.0
    # [DP] r0 .5 at the 3 week-1 setbacks.
    assert persistence.confidence == 0.5


def test_v1_events_without_setback_id_count_as_their_own_setback() -> None:
    child_id = uuid.uuid4()
    events = [make_event(child_id, "oops_try_again", "retry", {}) for _ in range(3)] + [
        make_event(child_id, "oops_try_again", "quit", {})
    ]
    assert score_oops_try_again(events, child_id)[0].score == 75.0


def test_current_preplay_skip_leaves_no_score_and_real_setbacks_still_count() -> None:
    child_id = uuid.uuid4()
    preplay = make_event(child_id, "oops_try_again", "skip", {})
    retried = make_event(child_id, "oops_try_again", "retry", {"setback_id": "tower-3"})
    moved_on = make_event(child_id, "oops_try_again", "skip", {"setback_id": "tower-5"})
    events = [preplay, retried, moved_on]
    for event in events:
        event.activity_version = "1.1.0"

    assert score_oops_try_again([preplay], child_id) == []
    score = score_oops_try_again(events, child_id)[0]
    assert score.score == 50.0
    assert score.evidence["n_setbacks"] == 2
    assert score.evidence["event_ids"] == [str(retried.event_id), str(moved_on.event_id)]


def test_setbacks_on_low_mood_days_count_half() -> None:
    child_id = uuid.uuid4()
    calm_day, low_day = uuid.uuid4(), uuid.uuid4()
    retried = make_event(child_id, "oops_try_again", "retry", {"setback_id": "s1"})
    retried.session_id = calm_day
    gave_up = make_event(child_id, "oops_try_again", "quit", {"setback_id": "s2"})
    gave_up.session_id = low_day

    plain = score_oops_try_again([retried, gave_up], child_id)[0]
    assert plain.score == 50.0

    weighted = score_oops_try_again([retried, gave_up], child_id, low_mood_sessions={low_day})[0]
    # 1 / (1 + 0.5): the low-mood "do something else" weighs half as much.
    assert weighted.score == 66.7
    assert weighted.evidence["low_mood_setbacks"] == 1
    assert weighted.evidence["n_setbacks"] == 2
