"""story_and_questions: narrative listening comprehension, 4 stories across days 2 and 6.
The only comprehension estimate for non-readers.

Score = 100 x proportion correct on first-attempt answers. Answers given after the one
allowed replay are scored separately, in evidence, as are literal/inferential and
social/non-social sub-scores.
"""

import uuid

from app.models import SignalEvent, SkillScore
from app.scoring.common import ReferenceReliability, completion_factor, reliability_confidence

ACTIVITY = "story_and_questions"

# [LIT] Santos et al. 2015: alpha > .70 with 30 Rasch-scaled items (Portuguese grades 1-4).
# Gives ~.3 at 5 items and ~.66 at 25 [CALC], close to the report's .3 -> .8 range.
RELIABILITY = ReferenceReliability(
    r0=0.7, n0=30, source="[LIT] Santos et al. 2015, alpha at 30 items", cap=0.85
)


def score_story_and_questions(
    events: list[SignalEvent], child_id: uuid.UUID, is_baseline: bool = False
) -> list[SkillScore]:
    activity_events = [e for e in events if e.activity == ACTIVITY]
    responses = [e for e in activity_events if e.event_type == "response"]
    valid = [e for e in responses if isinstance(e.payload.get("correct"), bool)]
    first_attempt = [e for e in valid if e.payload.get("after_replay") is not True]
    after_replay = [e for e in valid if e.payload.get("after_replay") is True]
    if not first_attempt:
        return []

    replays = [e for e in activity_events if e.event_type == "hint"]

    confidence, components = reliability_confidence(
        len(first_attempt),
        RELIABILITY,
        quality={"completion": completion_factor(activity_events, len(first_attempt))},
    )

    return [
        SkillScore(
            child_id=child_id,
            dimension="auditory_comprehension",
            score=_percent(first_attempt),
            confidence=confidence,
            is_baseline=is_baseline,
            evidence={
                "activity": ACTIVITY,
                "event_ids": [str(e.event_id) for e in valid],
                "n_trials": len(first_attempt),
                "replays_requested": len(replays),
                "after_replay_score": _percent(after_replay) if after_replay else None,
                "sub_scores": {
                    "literal": _subset_percent(first_attempt, "question_type", "literal"),
                    "inferential": _subset_percent(first_attempt, "question_type", "inferential"),
                    "social": _subset_percent(first_attempt, "social", True),
                    "non_social": _subset_percent(first_attempt, "social", False),
                },
                "confidence_components": components,
            },
        )
    ]


def _percent(events: list[SignalEvent]) -> float:
    return round(100.0 * sum(1 for e in events if e.payload["correct"]) / len(events), 1)


def _subset_percent(events: list[SignalEvent], key: str, value: object) -> float | None:
    subset = [e for e in events if e.payload.get(key) == value]
    return _percent(subset) if subset else None
