"""how_does_she_feel: forced-choice basic-emotion labelling, played twice (days 2 and 6,
parallel sets A and B). One aggregate accuracy score; per-emotion breakdowns go to
evidence only (per-category subscales are less reliable than totals [LIT])."""

import uuid

from app.models import SignalEvent, SkillScore
from app.scoring.common import (
    ReferenceReliability,
    completion_factor,
    fast_response_factor,
    reliability_confidence,
)

ACTIVITY = "how_does_she_feel"

# [LIT] Tunisian facial-emotion test: alpha .88 with 114 static items (PMC8645551).
# Gives ~.49 for one 15-trial session and ~.66 after both [CALC] - "low to moderate,
# growing over sessions", as the report expects.
RELIABILITY = ReferenceReliability(
    r0=0.88, n0=114, source="[LIT] PMC8645551, alpha at 114 items", cap=0.85
)


def score_how_does_she_feel(
    events: list[SignalEvent], child_id: uuid.UUID, is_baseline: bool = False
) -> list[SkillScore]:
    activity_events = [e for e in events if e.activity == ACTIVITY]
    responses = [e for e in activity_events if e.event_type == "response"]
    # Server-authoritative: correctness is target == selected, never the client's flag.
    valid = [
        e
        for e in responses
        if isinstance(e.payload.get("target"), str) and isinstance(e.payload.get("selected"), str)
    ]
    if not valid:
        return []

    correct = [e for e in valid if e.payload["target"] == e.payload["selected"]]

    per_emotion: dict[str, list[bool]] = {}
    for event in valid:
        per_emotion.setdefault(event.payload["target"], []).append(
            event.payload["target"] == event.payload["selected"]
        )

    confidence, components = reliability_confidence(
        len(valid),
        RELIABILITY,
        quality={
            "completion": completion_factor(activity_events, len(valid)),
            "fast_responses": fast_response_factor(e.payload.get("reaction_ms") for e in valid),
        },
    )

    return [
        SkillScore(
            child_id=child_id,
            dimension="emotion_recognition",
            score=round(100.0 * len(correct) / len(valid), 1),
            confidence=confidence,
            is_baseline=is_baseline,
            evidence={
                "activity": ACTIVITY,
                "event_ids": [str(e.event_id) for e in valid],
                "n_trials": len(valid),
                "n_runs": len({e.activity_run_id for e in valid}),
                "per_emotion_accuracy": {
                    emotion: round(sum(hits) / len(hits), 2)
                    for emotion, hits in sorted(per_emotion.items())
                },
                # Illustrated faces: high accuracy here is not evidence of real-world
                # emotion reading (Rosset et al.).
                "stimuli": "illustrated",
                "confidence_components": components,
            },
        )
    ]
