import uuid

from app.models import SignalEvent
from app.scoring.copy_the_pattern import score_copy_the_pattern
from tests.fixtures.events import make_event


def _trial(child_id: uuid.UUID, length: int, correct: bool, run: uuid.UUID) -> SignalEvent:
    return make_event(
        child_id,
        "copy_the_pattern",
        "response",
        {"sequence_length": length, "correct_order": correct},
        activity_run_id=run,
    )


def test_no_valid_responses_returns_no_scores() -> None:
    assert score_copy_the_pattern([], uuid.uuid4()) == []


def test_longest_correct_sequence_drives_the_score() -> None:
    child_id = uuid.uuid4()
    run = uuid.uuid4()
    events = [_trial(child_id, length, True, run) for length in [2, 5, 3]]

    wm = score_copy_the_pattern(events, child_id)[0]

    assert wm.dimension == "working_memory"
    assert wm.score == 50.0  # span 5 / max 10
    assert wm.evidence["sub_score"] == "wm_visuospatial"


def test_incorrect_order_does_not_count_toward_span() -> None:
    child_id = uuid.uuid4()
    run = uuid.uuid4()
    events = [_trial(child_id, 9, False, run), _trial(child_id, 3, True, run)]

    assert score_copy_the_pattern(events, child_id)[0].evidence["span_per_run"] == [3]


def test_span_is_averaged_across_the_two_runs() -> None:
    child_id = uuid.uuid4()
    day_3, day_7 = uuid.uuid4(), uuid.uuid4()
    events = [_trial(child_id, 4, True, day_3), _trial(child_id, 6, True, day_7)]

    wm = score_copy_the_pattern(events, child_id)[0]

    assert wm.evidence["mean_span"] == 5.0
    assert wm.score == 50.0


def test_one_run_stays_at_half_confidence() -> None:
    child_id = uuid.uuid4()
    run = uuid.uuid4()
    events = [_trial(child_id, 2 + i // 2, True, run) for i in range(10)]
    assert score_copy_the_pattern(events, child_id)[0].confidence == 0.5
