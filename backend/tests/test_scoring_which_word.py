import uuid

from app.models import SignalEvent
from app.scoring.which_word import score_which_word
from tests.fixtures.events import make_event


def _trial(child_id: uuid.UUID, target: str, selected: str, ms: int = 600) -> SignalEvent:
    return make_event(
        child_id,
        "which_word",
        "response",
        {"target": target, "selected": selected, "correct": False, "reaction_ms": ms},
    )


def test_no_valid_responses_returns_no_scores() -> None:
    assert score_which_word([], uuid.uuid4()) == []


def test_feeds_speech_perception_never_articulation() -> None:
    child_id = uuid.uuid4()
    scores = score_which_word([_trial(child_id, "ship", "ship")], child_id)
    assert [s.dimension for s in scores] == ["speech_perception"]


def test_correctness_derived_from_target_matching_selected() -> None:
    child_id = uuid.uuid4()
    # Client claims "correct": False on both; the server derives it from target/selected.
    events = [_trial(child_id, "ship", "ship"), _trial(child_id, "chip", "ship")]

    perception = score_which_word(events, child_id)[0]

    assert perception.evidence["correct"] == 1
    assert perception.evidence["raw_accuracy"] == 0.5


def test_score_is_chance_corrected() -> None:
    child_id = uuid.uuid4()
    hit = _trial(child_id, "pal", "pal")
    miss = _trial(child_id, "bal", "pal")

    assert score_which_word([hit, miss], child_id)[0].score == 0.0
    assert score_which_word([hit, hit, hit, miss], child_id)[0].score == 50.0
    assert score_which_word([miss, miss, miss, hit], child_id)[0].score == 0.0


def test_anticipatory_taps_cut_confidence() -> None:
    child_id = uuid.uuid4()
    calm = [_trial(child_id, "pal", "pal", 600) for _ in range(20)]
    hasty = [_trial(child_id, "pal", "pal", 100) for _ in range(20)]

    calm_confidence = score_which_word(calm, child_id)[0].confidence
    hasty_confidence = score_which_word(hasty, child_id)[0].confidence

    assert hasty_confidence < calm_confidence
