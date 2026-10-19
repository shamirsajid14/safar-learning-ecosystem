import uuid
from collections.abc import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import SignalEvent, SkillScore
from app.scoring import (
    copy_the_pattern,
    follow_instructions,
    how_does_she_feel,
    oops_try_again,
    read_and_answer,
    stars_not_clouds,
    story_and_questions,
    watch_the_pond,
    what_would_you_do,
    which_word,
)
from app.scoring.dimensions import SCORED_DIMENSIONS

Extractor = Callable[[list[SignalEvent], uuid.UUID, bool], list[SkillScore]]

# Week-1 design adopted 2026-10-19 (docs/activity-map-research.md). Activities with no
# extractor on purpose:
# - capture only until a human-validated speech pipeline exists: speak_this_line,
#   name_the_picture, retell_the_story (articulation / expressive_language get no score)
# - context, never scored: sensory_setup (comfort profile), mood (sessions.mood_before/after)
# - content pending: about_me (item keying), level_choice (calibration against the tower
#   game's demonstrated success)
# - deferred out of week 1: wait_for_the_bell, chat_with_a_character
EXTRACTORS: list[tuple[str, Extractor]] = [
    (stars_not_clouds.ACTIVITY, stars_not_clouds.score_stars_not_clouds),
    (watch_the_pond.ACTIVITY, watch_the_pond.score_watch_the_pond),
    (follow_instructions.ACTIVITY, follow_instructions.score_follow_instructions),
    (copy_the_pattern.ACTIVITY, copy_the_pattern.score_copy_the_pattern),
    (story_and_questions.ACTIVITY, story_and_questions.score_story_and_questions),
    (read_and_answer.ACTIVITY, read_and_answer.score_read_and_answer),
    (which_word.ACTIVITY, which_word.score_which_word),
    (how_does_she_feel.ACTIVITY, how_does_she_feel.score_how_does_she_feel),
    (what_would_you_do.ACTIVITY, what_would_you_do.score_what_would_you_do),
    (oops_try_again.ACTIVITY, oops_try_again.score_oops_try_again),
]


def combine_components(components: list[SkillScore]) -> SkillScore:
    """One score per dimension. Several tasks can feed a dimension (working_memory from
    copy_the_pattern + follow_instructions, auditory_comprehension from story_and_questions
    + follow_instructions); writing them as separate rows left the plan engine reading
    whichever happened to sort last.

    [DP] Score = confidence-weighted mean of the components. Confidence = the
    confidence-weighted mean of the component confidences, so it lies between the weakest
    and strongest component. No Spearman-Brown gain is claimed across *different* tasks
    (they are not parallel forms); repeats of the same task already get it through pooled
    trials. Every component is kept in evidence (rule #7)."""
    if len(components) == 1:
        return components[0]

    first = components[0]
    total_confidence = sum(c.confidence for c in components)
    if total_confidence > 0:
        weights = [c.confidence / total_confidence for c in components]
    else:
        weights = [1 / len(components)] * len(components)

    score = sum(w * c.score for w, c in zip(weights, components, strict=True))
    confidence = sum(w * c.confidence for w, c in zip(weights, components, strict=True))
    return SkillScore(
        child_id=first.child_id,
        dimension=first.dimension,
        score=round(score, 1),
        confidence=round(confidence, 2),
        is_baseline=first.is_baseline,
        evidence={
            "method": "composite_v1",
            "components": [
                {
                    "activity": c.evidence.get("activity"),
                    "score": c.score,
                    "confidence": c.confidence,
                    "weight": round(w, 3),
                    "evidence": c.evidence,
                }
                for w, c in zip(weights, components, strict=True)
            ],
        },
    )


def recompute_scores(
    db: Session, child_id: uuid.UUID, is_baseline: bool = False
) -> list[SkillScore]:
    by_dimension: dict[str, list[SkillScore]] = {}
    for activity, extractor in EXTRACTORS:
        events = db.scalars(
            select(SignalEvent).where(
                SignalEvent.child_id == child_id, SignalEvent.activity == activity
            )
        ).all()
        for score in extractor(list(events), child_id, is_baseline):
            if score.dimension not in SCORED_DIMENSIONS:
                raise ValueError(
                    f"{activity} produced a score for {score.dimension!r}, which is not a "
                    "scored dimension (app/scoring/dimensions.py)"
                )
            by_dimension.setdefault(score.dimension, []).append(score)

    new_scores = [combine_components(parts) for parts in by_dimension.values()]
    db.add_all(new_scores)
    db.flush()
    return new_scores
