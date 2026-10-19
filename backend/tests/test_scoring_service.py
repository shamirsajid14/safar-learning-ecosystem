import uuid
from datetime import date

import pytest
from sqlalchemy import delete

from app.db import SessionLocal
from app.models import SignalEvent, SkillScore
from app.scoring.dimensions import SCORED_DIMENSIONS, SKILL_DIMENSIONS
from app.scoring.service import EXTRACTORS, combine_components, recompute_scores
from tests.fixtures.children import real_child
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


def _facet_events(child_id: uuid.UUID) -> list[SignalEvent]:
    run = uuid.uuid4()
    return [
        # oops_try_again: 3 setbacks, all retried -> 100, confidence .5
        *[
            make_event(child_id, "oops_try_again", "retry", {"setback_id": f"s{i}"}, run)
            for i in range(3)
        ],
        # level_choice: 6 choices one step below the supported level -> 50, confidence .5
        make_event(
            child_id,
            "level_choice",
            "response",
            {"phase": "round", "level": "fun", "success": True},
            run,
        ),
        *[
            make_event(
                child_id,
                "level_choice",
                "response",
                {"phase": "choice", "choice_point": i, "chosen_level": "practice"},
                run,
            )
            for i in range(6)
        ],
    ]


def test_self_confidence_facets_combine_with_age_band_weights() -> None:
    # Born on 1 January six years ago -> 5 or 6 years old -> band 5_7. about_me has no keyed
    # items yet, so only two facets exist and their 40/40 weights renormalise to 50/50.
    with real_child(date_of_birth=date(date.today().year - 6, 1, 1)) as child_id:
        db = SessionLocal()
        try:
            db.add_all(_facet_events(child_id))
            db.commit()
            scores = recompute_scores(db, child_id)
            confidence = next(s for s in scores if s.dimension == "self_confidence")

            assert confidence.evidence["method"] == "composite_v1_declared_weights"
            assert {c["activity"]: c["weight"] for c in confidence.evidence["components"]} == {
                "oops_try_again": 0.5,
                "level_choice": 0.5,
            }
            assert confidence.score == 75.0
            assert confidence.confidence == 0.5
            db.rollback()
        finally:
            db.close()


def test_declared_weights_replace_confidence_weights() -> None:
    combined = combine_components(
        [
            _score("self_confidence", 100, 0.7, "oops_try_again"),
            _score("self_confidence", 0, 0.3, "about_me"),
        ],
        weights_by_activity={"about_me": 0.2, "oops_try_again": 0.4, "level_choice": 0.4},
    )
    # oops 0.4 vs about_me 0.2 -> 2/3 vs 1/3.
    assert combined.score == 66.7
    assert combined.confidence == round((0.7 * 2 + 0.3) / 3, 2)
