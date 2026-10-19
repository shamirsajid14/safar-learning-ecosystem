"""watch_the_pond: rare-target CPT, the sustained_attention anchor, played twice (days 2
and 6). Hosts the distractor condition that replaced the stand-alone distraction_garden:
about 10% of trials carry a visual pop-up or novel sound (`distractor: true`), on a fixed
schedule that is the same for every child, with a different fixed distractor set per run.

- sustained_attention is scored from clean (non-distractor) trials only.
- "distractor_cost" (clean accuracy minus distractor-trial accuracy) is a provisional
  evidence sub-score - the old `distractibility` dimension, parked until the pilot shows it
  is reliable enough to stand alone.
- A first-half vs second-half decrement is logged as an exploratory field only: at 3-4
  minutes it rests on ~15 targets per half [CALC], too few for the 0-100 score.

Two payload versions:

- v2 (preferred), one `response` per trial, withheld ones included:
  {"trial_type": "target"|"nontarget", "responded": bool, "reaction_ms": int|null,
   "time_bucket": int, "distractor": bool}. Correctness is derived server-side
  (responded == is target). Score = d' on clean trials mapped onto 0-100 [DP]; omission
  rate (the largest CPT effect, delta 1.34 [LIT Huang-Pollock et al. 2012]) to evidence.
- v1 (legacy): {"time_bucket": int, "correct": bool, "distractor": bool}; score = 100 x
  clean-trial accuracy.
"""

import uuid

from app.models import SignalEvent, SkillScore
from app.scoring.common import (
    ReferenceReliability,
    completion_factor,
    d_prime,
    d_prime_score,
    reliability_confidence,
)

ACTIVITY = "watch_the_pond"

# [LIT] Clark et al. 2023, CPT phase: same ~.65 (ages 5-6) at ~80 trials anchor as the
# go/no-go phase. [DP] cap .85 after the repeat run.
RELIABILITY = ReferenceReliability(
    r0=0.65, n0=80, source="[LIT] Clark et al. 2023, ages 5-6 omega", cap=0.85
)


def score_watch_the_pond(
    events: list[SignalEvent], child_id: uuid.UUID, is_baseline: bool = False
) -> list[SkillScore]:
    activity_events = [e for e in events if e.activity == ACTIVITY]
    responses = [e for e in activity_events if e.event_type == "response"]
    v2 = [
        e
        for e in responses
        if e.payload.get("trial_type") in ("target", "nontarget")
        and isinstance(e.payload.get("responded"), bool)
    ]
    valid = v2 or [e for e in responses if isinstance(e.payload.get("correct"), bool)]
    clean = [e for e in valid if e.payload.get("distractor") is not True]
    distractor = [e for e in valid if e.payload.get("distractor") is True]
    if not clean:
        return []

    clean_accuracy = _accuracy(clean)
    distractor_accuracy = _accuracy(distractor) if distractor else None
    detection: dict[str, float | None] = {}
    if v2:
        sensitivity = _d_prime_clean(clean)
        detection = {"d_prime": round(sensitivity, 3), **_error_rates(clean)}
        score = d_prime_score(sensitivity)
    else:
        score = round(100.0 * clean_accuracy, 1)

    confidence, components = reliability_confidence(
        len(clean),
        RELIABILITY,
        quality={"completion": completion_factor(activity_events, len(valid))},
    )

    return [
        SkillScore(
            child_id=child_id,
            dimension="sustained_attention",
            score=score,
            confidence=confidence,
            is_baseline=is_baseline,
            evidence={
                "activity": ACTIVITY,
                "payload_version": 2 if v2 else 1,
                **detection,
                "event_ids": [str(e.event_id) for e in valid],
                "n_runs": len({e.activity_run_id for e in valid}),
                "n_clean_trials": len(clean),
                "n_distractor_trials": len(distractor),
                "clean_accuracy": round(clean_accuracy, 3),
                "distractor_accuracy": (
                    round(distractor_accuracy, 3) if distractor_accuracy is not None else None
                ),
                # Provisional sub-score, in accuracy points. Positive = distractors cost
                # accuracy. Perceptual load changes it, so an age-band change resets it.
                "distractor_cost": (
                    round(100.0 * (clean_accuracy - distractor_accuracy), 1)
                    if distractor_accuracy is not None
                    else None
                ),
                "exploratory_half_decrement": _half_decrement(clean),
                "confidence_components": components,
            },
        )
    ]


def _is_correct(event: SignalEvent) -> bool:
    if "trial_type" in event.payload and isinstance(event.payload.get("responded"), bool):
        return event.payload["responded"] == (event.payload["trial_type"] == "target")
    return bool(event.payload["correct"])


def _accuracy(events: list[SignalEvent]) -> float:
    return sum(1 for e in events if _is_correct(e)) / len(events)


def _d_prime_clean(clean: list[SignalEvent]) -> float:
    targets = [e for e in clean if e.payload["trial_type"] == "target"]
    nontargets = [e for e in clean if e.payload["trial_type"] == "nontarget"]
    hits = sum(1 for e in targets if e.payload["responded"])
    false_alarms = sum(1 for e in nontargets if e.payload["responded"])
    return d_prime(hits, len(targets), false_alarms, len(nontargets))


def _error_rates(clean: list[SignalEvent]) -> dict[str, float | None]:
    targets = [e for e in clean if e.payload["trial_type"] == "target"]
    nontargets = [e for e in clean if e.payload["trial_type"] == "nontarget"]
    hits = sum(1 for e in targets if e.payload["responded"])
    false_alarms = sum(1 for e in nontargets if e.payload["responded"])
    return {
        "omission_rate": round(1 - hits / len(targets), 3) if targets else None,
        "commission_rate": round(false_alarms / len(nontargets), 3) if nontargets else None,
    }


def _half_decrement(clean: list[SignalEvent]) -> float | None:
    """First-half minus second-half accuracy, per run in time_bucket order, averaged."""
    by_run: dict[uuid.UUID, list[SignalEvent]] = {}
    for event in clean:
        by_run.setdefault(event.activity_run_id, []).append(event)

    decrements = []
    for run_events in by_run.values():
        if len(run_events) < 2:
            continue
        ordered = sorted(run_events, key=lambda e: e.payload.get("time_bucket", 0))
        midpoint = len(ordered) // 2
        decrements.append(_accuracy(ordered[:midpoint]) - _accuracy(ordered[midpoint:]))
    if not decrements:
        return None
    return round(100.0 * sum(decrements) / len(decrements), 1)
