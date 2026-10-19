"""oops_try_again: persistence after a setback, inside the tower mini-game (days 3, 5, 7;
one quietly harder round per day). Internally "persistence after difficulty".

Persistence index = share of setbacks followed by at least one voluntary retry. Choosing
"do something else" (a `quit` or `skip` against that setback) is a comfort signal and is
rewarded the same in the game (rule #5); it only lowers the index, never adds a fail.
"""

import uuid

from app.models import SignalEvent, SkillScore
from app.scoring.common import ReferenceReliability, reliability_confidence

ACTIVITY = "oops_try_again"
MAX_RETRIES_COUNTED = 3

# [DP] No source gives a minimum number of setback occasions for a reliable persistence
# score. Placeholder: .5 at the 3 setbacks week 1 provides. self_confidence should be
# validated against teacher/parent ratings before it drives plan weighting strongly, hence
# the low cap.
RELIABILITY = ReferenceReliability(
    r0=0.5, n0=3, source="[DP] placeholder, 3 setbacks in week 1", cap=0.7
)


def score_oops_try_again(
    events: list[SignalEvent], child_id: uuid.UUID, is_baseline: bool = False
) -> list[SkillScore]:
    relevant = [
        e for e in events if e.activity == ACTIVITY and e.event_type in ("retry", "quit", "skip")
    ]
    if not relevant:
        return []

    # Group by setback. Events without a setback_id (v1 payloads) count as their own setback.
    setbacks: dict[str, list[SignalEvent]] = {}
    for event in relevant:
        key = event.payload.get("setback_id")
        setback_key = f"{event.activity_run_id}:{key}" if key is not None else str(event.event_id)
        setbacks.setdefault(setback_key, []).append(event)

    persisted = 0
    retries_counted = 0
    for setback_events in setbacks.values():
        retries = [e for e in setback_events if e.event_type == "retry"]
        if retries:
            persisted += 1
        retries_counted += min(len(retries), MAX_RETRIES_COUNTED)

    retry_times = [
        e.payload["time_to_retry_ms"]
        for e in relevant
        if e.event_type == "retry" and isinstance(e.payload.get("time_to_retry_ms"), (int, float))
    ]

    confidence, components = reliability_confidence(len(setbacks), RELIABILITY)

    return [
        SkillScore(
            child_id=child_id,
            dimension="self_confidence",
            score=round(100.0 * persisted / len(setbacks), 1),
            confidence=confidence,
            is_baseline=is_baseline,
            evidence={
                "activity": ACTIVITY,
                "facet": "persistence_after_difficulty",
                "event_ids": [str(e.event_id) for e in relevant],
                "n_setbacks": len(setbacks),
                "setbacks_with_retry": persisted,
                "retries_counted": retries_counted,
                "avg_time_to_retry_ms": (
                    round(sum(retry_times) / len(retry_times), 1) if retry_times else None
                ),
                "confidence_components": components,
            },
        )
    ]
