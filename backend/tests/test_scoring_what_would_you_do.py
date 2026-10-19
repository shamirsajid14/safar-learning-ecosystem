import uuid

from app.models import SignalEvent
from app.scoring.what_would_you_do import SCENE_RUBRIC, score_what_would_you_do
from tests.fixtures.events import make_event

# A test-only rubric; the real one comes from the Pakistani reviewer panel.
RUBRIC = {
    "sharing_toy": frozenset({"assertive_prosocial", "help_seeking"}),
    "teased_in_class": frozenset({"help_seeking", "assertive_prosocial"}),
}


def _choice(child_id: uuid.UUID, scene: str, function: str) -> SignalEvent:
    return make_event(
        child_id,
        "what_would_you_do",
        "response",
        {"scene_id": scene, "context_type": "peer", "chosen_function": function},
    )


def test_feeds_social_problem_solving() -> None:
    child_id = uuid.uuid4()
    events = [_choice(child_id, "sharing_toy", "help_seeking")]

    scores = score_what_would_you_do(events, child_id, rubric=RUBRIC)

    assert [s.dimension for s in scores] == ["social_problem_solving"]
    assert scores[0].score == 100.0


def test_score_is_share_of_context_appropriate_choices() -> None:
    child_id = uuid.uuid4()
    events = [
        _choice(child_id, "sharing_toy", "retaliate"),
        _choice(child_id, "teased_in_class", "help_seeking"),
        _choice(child_id, "unrated_scene", "withdraw"),
    ]

    sps = score_what_would_you_do(events, child_id, rubric=RUBRIC)[0]

    assert sps.score == 50.0
    assert sps.evidence["n_scenes_unrated"] == 1
    assert sps.evidence["response_profile"] == {
        "assertive_prosocial": 0,
        "help_seeking": 1,
        "withdraw": 1,
        "retaliate": 1,
    }


def test_no_score_until_the_reviewer_panel_fills_the_rubric() -> None:
    child_id = uuid.uuid4()
    events = [_choice(child_id, "sharing_toy", "help_seeking")]

    assert SCENE_RUBRIC == {}
    assert score_what_would_you_do(events, child_id) == []


def test_unknown_response_function_is_ignored() -> None:
    child_id = uuid.uuid4()
    events = [_choice(child_id, "sharing_toy", "cry")]
    assert score_what_would_you_do(events, child_id, rubric=RUBRIC) == []
