import uuid

from app.models import SignalEvent
from app.scoring.how_does_she_feel import score_how_does_she_feel
from tests.fixtures.events import make_event


def _trial(
    child_id: uuid.UUID, target: str, selected: str, run: uuid.UUID | None = None
) -> SignalEvent:
    return make_event(
        child_id,
        "how_does_she_feel",
        "response",
        {"target": target, "selected": selected, "reaction_ms": 900},
        activity_run_id=run,
    )


def test_no_valid_responses_returns_no_scores() -> None:
    assert score_how_does_she_feel([], uuid.uuid4()) == []


def test_accuracy_drives_one_aggregate_score() -> None:
    child_id = uuid.uuid4()
    events = [_trial(child_id, "happy", "happy") for _ in range(3)] + [
        _trial(child_id, "scared", "scared"),
        _trial(child_id, "scared", "sad"),
    ]

    emotion = score_how_does_she_feel(events, child_id)[0]

    assert emotion.dimension == "emotion_recognition"
    assert emotion.score == 80.0
    assert emotion.evidence["per_emotion_accuracy"] == {"happy": 1.0, "scared": 0.5}


def test_client_correct_flag_is_ignored() -> None:
    child_id = uuid.uuid4()
    event = make_event(
        child_id,
        "how_does_she_feel",
        "response",
        {"target": "angry", "selected": "sad", "correct": True},
    )
    assert score_how_does_she_feel([event], child_id)[0].score == 0.0


def test_one_session_is_below_the_gate_and_both_sessions_clear_it() -> None:
    child_id = uuid.uuid4()
    run_a, run_b = uuid.uuid4(), uuid.uuid4()
    set_a = [_trial(child_id, "happy", "happy", run_a) for _ in range(15)]
    set_b = [_trial(child_id, "happy", "happy", run_b) for _ in range(15)]

    assert score_how_does_she_feel(set_a, child_id)[0].confidence < 0.5
    assert score_how_does_she_feel(set_a + set_b, child_id)[0].confidence >= 0.5
