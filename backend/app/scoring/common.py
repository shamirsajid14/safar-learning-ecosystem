"""Shared helpers for scoring extractors: the reliability-based confidence function from
docs/activity-map-research.md ("Confidence should equal estimated reliability after
quality penalties"), adopted 2026-10-19.

confidence = min(cap, Spearman-Brown(r0, n / n0)) x product(quality factors)

so the plan engine's `confidence >= 0.5` gate means "estimated reliability of at least .5
after quality penalties". Every component is returned for `skill_scores.evidence` (rule #7).

Tags, same as the report: [LIT] literature estimate (from a different population), [DP]
design proposal with no direct source, [CALC] illustrative calculation. No reference
reliability exists for any of this app's own tasks yet - every r0/n0/cap here is a
placeholder until the test-retest pilot replaces it.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from statistics import NormalDist
from typing import Any

from app.models import SignalEvent

# [DP] Responses faster than this are treated as anticipatory / not stimulus-driven.
# The report gives ~150-200 ms; the upper end is used so the flag errs towards caution.
FAST_RESPONSE_MS = 200
# [DP] Default ceiling on any single-dimension confidence until pilot ICCs exist.
DEFAULT_CONFIDENCE_CAP = 0.85


@dataclass(frozen=True)
class ReferenceReliability:
    """A task's reference reliability r0 at a reference trial count n0."""

    r0: float
    n0: int
    source: str
    cap: float = DEFAULT_CONFIDENCE_CAP

    def __post_init__(self) -> None:
        if not 0.0 < self.r0 < 1.0:
            raise ValueError("r0 must be strictly between 0 and 1")
        if self.n0 <= 0:
            raise ValueError("n0 must be positive")
        if not 0.0 <= self.cap <= 1.0:
            raise ValueError("cap must be between 0 and 1")


def spearman_brown(r0: float, length_factor: float) -> float:
    """[CALC] Reliability of a test lengthened (or shortened) by `length_factor`:
    r = m*r0 / (1 + (m - 1)*r0). E.g. r0 = .50 -> .67 at m = 2, .75 at m = 3."""
    if length_factor <= 0:
        return 0.0
    return length_factor * r0 / (1 + (length_factor - 1) * r0)


def reliability_confidence(
    n_trials: int,
    reference: ReferenceReliability,
    quality: Mapping[str, float] | None = None,
) -> tuple[float, dict[str, Any]]:
    """Confidence for a score built from `n_trials` scored trials (pooled across every run
    of the task, so a repeat run lengthens the test and Spearman-Brown credits it).

    `quality` holds data-quality factors in [0, 1] (completion, validity, ...). Returns the
    confidence and the components to store in evidence."""
    quality = dict(quality or {})
    for name, factor in quality.items():
        if not 0.0 <= factor <= 1.0:
            raise ValueError(f"quality factor {name!r} must be in [0, 1], got {factor}")

    length_factor = n_trials / reference.n0
    adjusted = spearman_brown(reference.r0, length_factor)
    capped = min(reference.cap, adjusted)
    quality_product = 1.0
    for factor in quality.values():
        quality_product *= factor
    confidence = round(capped * quality_product, 2)

    return confidence, {
        "method": "reliability_v1",
        "r0": reference.r0,
        "n0": reference.n0,
        "reference": reference.source,
        "n_trials": n_trials,
        "spearman_brown": round(adjusted, 3),
        "cap": reference.cap,
        "quality": {name: round(factor, 3) for name, factor in quality.items()},
        "quality_product": round(quality_product, 3),
        "confidence": confidence,
    }


def d_prime(hits: int, n_signal: int, false_alarms: int, n_noise: int) -> float:
    """Signal-detection sensitivity d' = z(hit rate) - z(false-alarm rate), with the
    log-linear correction ((x + .5) / (n + 1)) so 0% and 100% rates stay finite."""
    hit_rate = (hits + 0.5) / (n_signal + 1)
    fa_rate = (false_alarms + 0.5) / (n_noise + 1)
    z = NormalDist().inv_cdf
    return z(hit_rate) - z(fa_rate)


# [DP] Pre-declared anchors for mapping d' onto 0-100 within an age-band version:
# d' 0 (chance) -> 0, d' >= 3 -> 100. Clark et al.'s age-adjusted versions sat at
# d' 1.24-1.84 [LIT], and those came from progressively harder versions, so they are not
# developmental norms.
D_PRIME_FOR_FULL_SCORE = 3.0


def d_prime_score(value: float) -> float:
    return round(max(0.0, min(100.0, 100.0 * value / D_PRIME_FOR_FULL_SCORE)), 1)


def fast_response_factor(reaction_times_ms: Iterable[float | int | None]) -> float:
    """[DP] Validity factor: 1 - share of responses faster than FAST_RESPONSE_MS. Missing
    reaction times are ignored rather than counted either way."""
    times = [t for t in reaction_times_ms if t is not None]
    if not times:
        return 1.0
    too_fast = sum(1 for t in times if t < FAST_RESPONSE_MS)
    return 1.0 - too_fast / len(times)


def completion_factor(events: Iterable[SignalEvent], n_trials: int) -> float:
    """[DP] Cut confidence in proportion to the missing fraction. A `quit` event may carry
    `trials_remaining`; quits without it cost nothing here (they are still comfort signals,
    and never turn into a low score - rule #5)."""
    remaining = 0
    for event in events:
        if event.event_type == "quit":
            value = event.payload.get("trials_remaining")
            if isinstance(value, int) and value > 0:
                remaining += value
    planned = n_trials + remaining
    if planned == 0:
        return 1.0
    return n_trials / planned
