import uuid

import pytest
from sqlalchemy import delete

from app.db import SessionLocal
from app.models import SignalEvent, SkillScore
from app.scoring.dimensions import SCORED_DIMENSIONS, SKILL_DIMENSIONS
from app.scoring.service import EXTRACTORS, combine_components, recompute_scores
from tests.fixtures.events import make_event


def _score(dimension: str, score: float, confidence: float, activity: str) -> SkillScore:
    return SkillScore(
        child_id=uuid.uuid4(),
        dimension=dimension,
        score=score,
        confidence=confidence,
        is_baseline=False,
        evidence={"activity": activity},
    )


def test_twelve_keys_nine_scored() -> None:
    assert len(SKILL_DIMENSIONS) == 12
    assert len(SCORED_DIMENSIONS) == 9
    assert SKILL_DIMENSIONS["articulation"] == "captured"
    assert SKILL_DIMENSIONS["expressive_language"] == "captured"
    assert SKILL_DIMENSIONS["social_communication"] == "reserved"
    assert "distractibility" not in SKILL_DIMENSIONS
    assert "sensory_regulation" not in SKILL_DIMENSIONS


@pytest.mark.parametrize(
    "unscored",
    [
        "speak_this_line",
        "name_the_picture",
        "retell_the_story",
        "sensory_setup",
        "mood_check_in",
        "distraction_garden",
        "wait_for_the_bell",
        "chat_with_a_character",
    ],
)
def test_capture_context_and_deferred_activities_have_no_extractor(unscored: str) -> None:
    assert unscored not in {activity for activity, _ in EXTRACTORS}


def test_single_component_passes_through_unchanged() -> None:
    only = _score("impulse_control", 40, 0.6, "stars_not_clouds")
    assert combine_components([only]) is only


def test_components_combine_by_confidence_weight() -> None:
    combined = combine_components(
        [
            _score("working_memory", 80, 0.6, "copy_the_pattern"),
            _score("working_memory", 20, 0.2, "follow_instructions"),
        ]
    )

    assert combined.score == 65.0  # (.6*80 + .2*20) / .8
    assert combined.confidence == 0.5  # (.6*.6 + .2*.2) / .8
    assert [c["activity"] for c in combined.evidence["components"]] == [
        "copy_the_pattern",
        "follow_instructions",
    ]


def test_zero_confidence_components_combine_equally() -> None:
    combined = combine_components(
        [
            _score("working_memory", 80, 0.0, "copy_the_pattern"),
            _score("working_memory", 20, 0.0, "follow_instructions"),
        ]
    )
    assert combined.score == 50.0
    assert combined.confidence == 0.0


def test_recompute_writes_one_row_per_dimension() -> None:
    child_id = uuid.uuid4()
    db = SessionLocal()
    try:
        db.add_all(
            [
                make_event(
                    child_id,
                    "copy_the_pattern",
                    "response",
                    {"sequence_length": 4, "correct_order": True},
                ),
                make_event(
                    child_id,
                    "follow_instructions",
                    "response",
                    {"n_steps": 2, "steps_followed": 2},
                ),
                make_event(
                    child_id,
                    "which_word",
                    "response",
                    {"target": "pal", "selected": "pal"},
                ),
            ]
        )
        db.commit()

        scores = recompute_scores(db, child_id)
        dimensions = sorted(s.dimension for s in scores)

        assert dimensions == ["speech_perception", "working_memory"]
        wm = next(s for s in scores if s.dimension == "working_memory")
        assert wm.evidence["method"] == "composite_v1"
        db.rollback()
    finally:
        db.query(SkillScore).filter_by(child_id=child_id).delete()
        db.execute(delete(SignalEvent).where(SignalEvent.child_id == child_id))
        db.commit()
        db.close()
