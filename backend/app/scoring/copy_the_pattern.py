"""copy_the_pattern: Corsi block-tapping, the visuospatial working-memory task. Played
twice (days 3 and 7); the span is averaged across runs ("wm_visuospatial" sub-score)."""

import uuid

from app.models import SignalEvent, SkillScore
from app.scoring.common import ReferenceReliability, completion_factor, reliability_confidence

ACTIVITY = "copy_the_pattern"
# Placeholder scaling: a longest correct sequence of 10 maps to a perfect score. Per-year
# Corsi spans for ages 5-12 still need checking against Farrell Pagulayan 2006's tables.
MAX_SCORED_SEQUENCE_LENGTH = 10

# [DP] "At most ~0.5 after one run" (report); one run is ~10 trials (2 per length, start at
# length 2). Adaptive spans can't use alpha, so reliability has to come from the repeat.
RELIABILITY = ReferenceReliability(
    r0=0.5, n0=10, source="[DP] report: at most ~.5 after one run", cap=0.75
)


def score_copy_the_pattern(
    events: list[SignalEvent], child_id: uuid.UUID, is_baseline: bool = False
) -> list[SkillScore]:
    activity_events = [e for e in events if e.activity == ACTIVITY]
    responses = [e for e in activity_events if e.event_type == "response"]
    valid = [
        e
        for e in responses
        if isinstance(e.payload.get("sequence_length"), int)
        and isinstance(e.payload.get("correct_order"), bool)
    ]
    if not valid:
        return []

    by_run: dict[uuid.UUID, list[SignalEvent]] = {}
    for event in valid:
        by_run.setdefault(event.activity_run_id, []).append(event)
    spans = [
        max((e.payload["sequence_length"] for e in run if e.payload["correct_order"]), default=0)
        for run in by_run.values()
    ]
    mean_span = sum(spans) / len(spans)
    order_error_rate = sum(1 for e in valid if not e.payload["correct_order"]) / len(valid)

    confidence, components = reliability_confidence(
        len(valid),
        RELIABILITY,
        quality={"completion": completion_factor(activity_events, len(valid))},
    )

    return [
        SkillScore(
            child_id=child_id,
            dimension="working_memory",
            score=round(min(100.0, 100.0 * mean_span / MAX_SCORED_SEQUENCE_LENGTH), 1),
            confidence=confidence,
            is_baseline=is_baseline,
            evidence={
                "activity": ACTIVITY,
                "sub_score": "wm_visuospatial",
                "event_ids": [str(e.event_id) for e in valid],
                "n_trials": len(valid),
                "n_runs": len(spans),
                "span_per_run": spans,
                "mean_span": round(mean_span, 2),
                "order_error_rate": round(order_error_rate, 2),
                "confidence_components": components,
            },
        )
    ]
