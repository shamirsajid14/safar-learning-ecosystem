"""which_word: minimal-pair discrimination, day 1. Feeds speech_perception, not
articulation: it measures hearing a sound contrast, and the perception -> production link
is unresolved in the research, so it must never move a production score.

Score is chance-corrected for a two-choice task: 100 x max(0, (p - .5) / .5).
"""

import uuid

from app.models import SignalEvent, SkillScore
from app.scoring.common import (
    ReferenceReliability,
    completion_factor,
    fast_response_factor,
    reliability_confidence,
)

ACTIVITY = "which_word"
CHANCE = 0.5

# [DP] 16-24 two-choice trials across 3-4 contrasts; placeholder r0 at 20 trials.
RELIABILITY = ReferenceReliability(
    r0=0.6, n0=20, source="[DP] placeholder, no reliability source for this task", cap=0.85
)


def score_which_word(
    events: list[SignalEvent], child_id: uuid.UUID, is_baseline: bool = False
) -> list[SkillScore]:
    activity_events = [e for e in events if e.activity == ACTIVITY]
    responses = [e for e in activity_events if e.event_type == "response"]
    # Correctness is derived from target == selected, not the client's own `correct` flag
    # — same server-authoritative principle as stars_not_clouds.
    valid = [
        e
        for e in responses
        if isinstance(e.payload.get("target"), str) and isinstance(e.payload.get("selected"), str)
    ]
    if not valid:
        return []

    correct = [e for e in valid if e.payload["target"] == e.payload["selected"]]
    accuracy = len(correct) / len(valid)
    chance_corrected = max(0.0, (accuracy - CHANCE) / (1 - CHANCE))

    confidence, components = reliability_confidence(
        len(valid),
        RELIABILITY,
        quality={
            "completion": completion_factor(activity_events, len(valid)),
            # Random tapping shows up as anticipatory responses.
            "fast_responses": fast_response_factor(e.payload.get("reaction_ms") for e in valid),
        },
    )

    return [
        SkillScore(
            child_id=child_id,
            dimension="speech_perception",
            score=round(100.0 * chance_corrected, 1),
            confidence=confidence,
            is_baseline=is_baseline,
            evidence={
                "activity": ACTIVITY,
                "event_ids": [str(e.event_id) for e in valid],
                "n_trials": len(valid),
                "correct": len(correct),
                "raw_accuracy": round(accuracy, 3),
                "confidence_components": components,
            },
        )
    ]
