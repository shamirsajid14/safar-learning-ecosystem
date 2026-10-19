"""stars_not_clouds: frequent-go go/no-go, the impulse_control anchor. Played twice in
week 1 (days 1 and 4); trials from both runs are pooled, so the repeat lengthens the test
and the reliability-based confidence credits it.

Two payload versions:

- v2 (preferred), one `response` per trial, withheld ones included:
  {"trial_type": "go"|"nogo", "responded": bool, "reaction_ms": int|null}
  Score = d' mapped onto 0-100 (d' 0 -> 0, >= 3 -> 100 [DP]). d' needs both hits and
  false alarms, so a child who never taps can't score high by avoiding clouds - the gap in
  v1. Commission rate per no-go trial (the most stable go/no-go measure, ICC .76 [LIT
  Hedge et al. 2018]) and omission rate go to evidence.
- v1 (legacy), `tap` events only: score = 100 x (1 - cloud taps / valid taps). Withheld
  no-go trials emit nothing in v1, so per-trial rates can't be computed from it.
"""

import statistics
import uuid

from app.models import SignalEvent, SkillScore
from app.scoring.common import (
    ReferenceReliability,
    completion_factor,
    d_prime,
    d_prime_score,
    fast_response_factor,
    reliability_confidence,
)

ACTIVITY = "stars_not_clouds"

# [LIT] Clark et al. 2023 fishing game, go/no-go phase: omega ~.64-.67 for the 5-6-year
# version at ~80 scored trials (.83-.85 overall sample). The youngest band's value is used
# for every band until pilot ICCs exist. [DP] cap .85 after the repeat run.
RELIABILITY = ReferenceReliability(
    r0=0.65, n0=80, source="[LIT] Clark et al. 2023, ages 5-6 omega", cap=0.85
)


def score_stars_not_clouds(
    events: list[SignalEvent], child_id: uuid.UUID, is_baseline: bool = False
) -> list[SkillScore]:
    activity_events = [e for e in events if e.activity == ACTIVITY]
    trials = [
        e
        for e in activity_events
        if e.event_type == "response"
        and e.payload.get("trial_type") in ("go", "nogo")
        and isinstance(e.payload.get("responded"), bool)
    ]
    if trials:
        return [_score_v2(activity_events, trials, child_id, is_baseline)]
    v1 = _score_v1(activity_events, child_id, is_baseline)
    return [v1] if v1 is not None else []


def _score_v2(
    activity_events: list[SignalEvent],
    trials: list[SignalEvent],
    child_id: uuid.UUID,
    is_baseline: bool,
) -> SkillScore:
    go = [e for e in trials if e.payload["trial_type"] == "go"]
    nogo = [e for e in trials if e.payload["trial_type"] == "nogo"]
    hits = [e for e in go if e.payload["responded"]]
    commissions = [e for e in nogo if e.payload["responded"]]
    sensitivity = d_prime(len(hits), len(go), len(commissions), len(nogo))
    hit_rts = [
        e.payload["reaction_ms"]
        for e in hits
        if isinstance(e.payload.get("reaction_ms"), (int, float))
    ]

    confidence, components = reliability_confidence(
        len(trials),
        RELIABILITY,
        quality={
            "completion": completion_factor(activity_events, len(trials)),
            "fast_responses": fast_response_factor(hit_rts),
        },
    )
    return SkillScore(
        child_id=child_id,
        dimension="impulse_control",
        score=d_prime_score(sensitivity),
        confidence=confidence,
        is_baseline=is_baseline,
        evidence={
            "activity": ACTIVITY,
            "payload_version": 2,
            "event_ids": [str(e.event_id) for e in trials],
            "n_runs": len({e.activity_run_id for e in trials}),
            "n_go_trials": len(go),
            "n_nogo_trials": len(nogo),
            "commission_rate": round(len(commissions) / len(nogo), 3) if nogo else None,
            "omission_rate": round(1 - len(hits) / len(go), 3) if go else None,
            "d_prime": round(sensitivity, 3),
            # RT variability is a skill signal for sustained attention, never a marker.
            "go_rt_cv": _coefficient_of_variation(hit_rts),
            "confidence_components": components,
        },
    )


def _score_v1(
    activity_events: list[SignalEvent], child_id: uuid.UUID, is_baseline: bool
) -> SkillScore | None:
    taps = [e for e in activity_events if e.event_type == "tap"]

    # Correctness is derived from `target`, not trusted from the client's own `correct`
    # field — scoring must be server-authoritative (PROJECT.md rule #7: explainable/traceable).
    false_alarms = [e for e in taps if e.payload.get("target") == "cloud"]
    go_taps = [e for e in taps if e.payload.get("target") == "star"]
    # A tap with a missing/garbled target is neither — exclude it from the denominator too,
    # rather than let it silently deflate the false-alarm rate and inflate the score.
    valid_taps = false_alarms + go_taps
    if not valid_taps:
        return None

    false_alarm_rate = len(false_alarms) / len(valid_taps)
    go_reaction_times = [
        e.payload["reaction_ms"]
        for e in go_taps
        if isinstance(e.payload.get("reaction_ms"), (int, float))
    ]

    confidence, components = reliability_confidence(
        len(valid_taps),
        RELIABILITY,
        quality={
            "completion": completion_factor(activity_events, len(valid_taps)),
            "fast_responses": fast_response_factor(go_reaction_times),
        },
    )

    return SkillScore(
        child_id=child_id,
        dimension="impulse_control",
        score=round(100.0 * (1 - false_alarm_rate), 1),
        confidence=confidence,
        is_baseline=is_baseline,
        evidence={
            "activity": ACTIVITY,
            "payload_version": 1,
            "event_ids": [str(e.event_id) for e in valid_taps],
            "n_runs": len({e.activity_run_id for e in valid_taps}),
            "n_taps": len(valid_taps),
            "false_alarms": len(false_alarms),
            "go_rt_cv": _coefficient_of_variation(go_reaction_times),
            "confidence_components": components,
        },
    )


def _coefficient_of_variation(values: list[float]) -> float | None:
    if len(values) < 2:
        return None
    mean = statistics.fmean(values)
    if mean <= 0:
        return None
    return round(statistics.stdev(values) / mean, 3)
