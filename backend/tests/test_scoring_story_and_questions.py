import uuid
from typing import Any

from app.models import SignalEvent
from app.scoring.story_and_questions import score_story_and_questions
from tests.fixtures.events import make_event


def _answer(child_id: uuid.UUID, correct: bool, **extra: Any) -> SignalEvent:
    return make_event(child_id, "story_and_questions", "response", {"correct": correct, **extra})


def test_no_valid_responses_returns_no_scores() -> None:
    assert score_story_and_questions([], uuid.uuid4()) == []


def test_accuracy_drives_the_score() -> None:
    child_id = uuid.uuid4()
    events = [_answer(child_id, True) for _ in range(3)] + [_answer(child_id, False)]

    scores = score_story_and_questions(events, child_id)

    assert scores[0].dimension == "auditory_comprehension"
    assert scores[0].score == 75.0
    assert scores[0].evidence["replays_requested"] == 0


def test_answers_after_a_replay_are_scored_separately() -> None:
    child_id = uuid.uuid4()
    events = [_answer(child_id, False), _answer(child_id, True, after_replay=True)]

    story = score_story_and_questions(events, child_id)[0]

    assert story.score == 0.0
    assert story.evidence["after_replay_score"] == 100.0


def test_literal_and_inferential_sub_scores() -> None:
    child_id = uuid.uuid4()
    events = [
        _answer(child_id, True, question_type="literal", social=False),
        _answer(child_id, False, question_type="inferential", social=True),
    ]

    sub = score_story_and_questions(events, child_id)[0].evidence["sub_scores"]

    assert sub == {"literal": 100.0, "inferential": 0.0, "social": 0.0, "non_social": 100.0}


def test_confidence_grows_with_items() -> None:
    # [LIT] anchor alpha .70 at 30 items: ~.28 at 5 items, above .5 by 20.
    child_id = uuid.uuid4()
    five = score_story_and_questions([_answer(child_id, True) for _ in range(5)], child_id)
    twenty = score_story_and_questions([_answer(child_id, True) for _ in range(20)], child_id)
    assert five[0].confidence == 0.28
    assert twenty[0].confidence > 0.5
