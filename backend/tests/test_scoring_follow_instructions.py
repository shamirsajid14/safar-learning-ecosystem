import uuid

from app.models import SignalEvent
from app.scoring.follow_instructions import score_follow_instructions
from tests.fixtures.events import make_event


def _trial(child_id: uuid.UUID, n_steps: int, followed: int) -> SignalEvent:
    return make_event(
        child_id,
        "follow_instructions",
        "response",
        {"n_steps": n_steps, "steps_followed": followed, "reaction_ms": 800},
    )


def _vocab(child_id: uuid.UUID, correct: bool) -> SignalEvent:
    return make_event(
        child_id, "follow_instructions", "response", {"phase": "vocab_check", "correct": correct}
    )


def test_no_valid_responses_returns_no_scores() -> None:
    assert score_follow_instructions([], uuid.uuid4()) == []


def test_partial_credit_drives_working_memory() -> None:
    child_id = uuid.uuid4()
    events = [_trial(child_id, 4, 2) for _ in range(5)]

    scores = score_follow_instructions(events, child_id)

    assert [s.dimension for s in scores] == ["working_memory"]
    assert scores[0].score == 50.0
    assert scores[0].evidence["sub_score"] == "wm_verbal"


def test_auditory_comprehension_only_when_the_vocabulary_check_passes() -> None:
    child_id = uuid.uuid4()
    trials = [_trial(child_id, 3, 3) for _ in range(5)]

    passed = score_follow_instructions(trials + [_vocab(child_id, True)], child_id)
    failed = score_follow_instructions(trials + [_vocab(child_id, False)], child_id)
    not_run = score_follow_instructions(trials, child_id)

    assert {s.dimension for s in passed} == {"working_memory", "auditory_comprehension"}
    assert {s.dimension for s in failed} == {"working_memory"}
    assert failed[0].evidence["vocab_check"] == "failed"
    assert not_run[0].evidence["vocab_check"] == "not_run"


def test_repeat_requests_are_evidence_not_a_penalty() -> None:
    child_id = uuid.uuid4()
    trials = [_trial(child_id, 3, 3) for _ in range(5)]
    hints = [make_event(child_id, "follow_instructions", "hint", {}) for _ in range(3)]

    wm = score_follow_instructions(trials + hints, child_id)[0]

    assert wm.score == 100.0
    assert wm.evidence["repeat_requests"] == 3
