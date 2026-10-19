"""stars_not_clouds: frequent-go go/no-go, the impulse_control anchor. Played twice in
week 1 (days 1 and 4); trials from both runs are pooled, so the repeat lengthens the test
and the reliability-based confidence credits it."""

import statistics
import uuid

from app.models import SignalEvent, SkillScore
from app.scoring.common import (
    ReferenceReliability,
    completion_factor,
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
    taps = [e for e in activity_events if e.event_type == "tap"]

    # Correctness is derived from `target`, not trusted from the client's own `correct`
    # field — scoring must be server-authoritative (PROJECT.md rule #7: explainable/traceable).
    false_alarms = [e for e in taps if e.payload.get("target") == "cloud"]
    go_taps = [e for e in taps if e.payload.get("target") == "star"]
    # A tap with a missing/garbled target is neither — exclude it from the denominator too,
    # rather than let it silently deflate the false-alarm rate and inflate the score.
    valid_taps = false_alarms + go_taps
    if not valid_taps:
        return []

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

    return [
        SkillScore(
            child_id=child_id,
            dimension="impulse_control",
            score=round(100.0 * (1 - false_alarm_rate), 1),
            confidence=confidence,
            is_baseline=is_baseline,
            evidence={
                "activity": ACTIVITY,
                "event_ids": [str(e.event_id) for e in valid_taps],
                "n_runs": len({e.activity_run_id for e in valid_taps}),
                "n_taps": len(valid_taps),
                "false_alarms": len(false_alarms),
                # RT variability is a skill signal for sustained attention, never a marker.
                # Kept as evidence, not folded into a score, until the pilot shows it is
                # reliable enough on its own.
                "go_rt_cv": _coefficient_of_variation(go_reaction_times),
                "confidence_components": components,
            },
        )
    ]


def _coefficient_of_variation(values: list[float]) -> float | None:
    if len(values) < 2:
        return None
    mean = statistics.fmean(values)
    if mean <= 0:
        return None
    return round(statistics.stdev(values) / mean, 3)
