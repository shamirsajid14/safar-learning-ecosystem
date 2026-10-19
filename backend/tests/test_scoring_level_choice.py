import uuid

from app.models import SignalEvent
from app.scoring.level_choice import score_level_choice
from tests.fixtures.events import make_event


def _round(child_id: uuid.UUID, run: uuid.UUID, level: str, success: bool) -> SignalEvent:
    return make_event(
        child_id,
        "level_choice",
        "response",
        {"phase": "round", "level": level, "success": success},
        activity_run_id=run,
    )


def _choice(child_id: uuid.UUID, run: uuid.UUID, chosen: str, door: int = 0) -> SignalEvent:
    return make_event(
        child_id,
        "level_choice",
        "response",
        {"phase": "choice", "choice_point": 1, "chosen_level": chosen, "door_position": door},
        activity_run_id=run,
    )


def test_no_choices_returns_no_scores() -> None:
    child_id = uuid.uuid4()
    assert score_level_choice([_round(child_id, uuid.uuid4(), "fun", True)], child_id) == []


def test_choosing_at_or_one_above_the_supported_level_scores_highest() -> None:
    child_id = uuid.uuid4()
    run = uuid.uuid4()
    # Succeeds at "fun" -> supported level is "fun".
    rounds = [_round(child_id, run, "practice", True), _round(child_id, run, "fun", True)]

    at_level = score_level_choice(rounds + [_choice(child_id, run, "fun")], child_id)[0]
    one_above = score_level_choice(rounds + [_choice(child_id, run, "big_challenge")], child_id)[0]
    one_below = score_level_choice(rounds + [_choice(child_id, run, "practice")], child_id)[0]

    assert at_level.dimension == "self_confidence"
    assert at_level.score == 100.0
    assert one_above.score == 100.0
    assert one_below.score == 50.0
    assert at_level.evidence["facet"] == "challenge_calibration"


def test_extreme_choices_score_lowest() -> None:
    child_id = uuid.uuid4()
    struggling, strong = uuid.uuid4(), uuid.uuid4()
    events = [
        # No success anywhere -> supported "practice"; picking big_challenge is +2.
        _round(child_id, struggling, "practice", False),
        _choice(child_id, struggling, "big_challenge"),
        # Succeeds at big_challenge; picking practice is -2.
        _round(child_id, strong, "big_challenge", True),
        _choice(child_id, strong, "practice"),
    ]

    calibration = score_level_choice(events, child_id)[0]

    assert calibration.score == 0.0
    assert [c["distance"] for c in calibration.evidence["choices"]] == [2, -2]


def test_choices_compare_against_their_own_days_rounds() -> None:
    child_id = uuid.uuid4()
    day_3, day_5 = uuid.uuid4(), uuid.uuid4()
    events = [
        _round(child_id, day_3, "big_challenge", True),
        # Day 5 has no rounds logged yet -> supported "practice" for that choice.
        _choice(child_id, day_5, "practice"),
    ]
    assert score_level_choice(events, child_id)[0].score == 100.0


def test_same_door_every_time_is_flagged_in_evidence() -> None:
    child_id = uuid.uuid4()
    run = uuid.uuid4()
    events = [_choice(child_id, run, "fun", door=0) for _ in range(3)]
    assert score_level_choice(events, child_id)[0].evidence["same_door_every_time"] is True
