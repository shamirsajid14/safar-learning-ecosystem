"""about_me: pictorial self-perception, 6-8 original two-picture behaviour items on day 5
(e.g. keeps trying a puzzle vs stops). One facet of self_confidence ("self-perception").

Score = 100 x share of confidence-keyed choices. Half the items are reverse-keyed, so a
child tapping the same side every time lands near 50 and is caught by the acquiescence
check. Self-report is positive and coarse until about 8 [LIT Coombes et al. 2021], so
confidence is capped by age band and never makes about_me the sole input to the score.

ITEM_KEYS is empty until the item set is authored and reviewed, so production writes no
score yet.
"""

import uuid
from collections.abc import Mapping
from typing import Final

from app.models import SignalEvent, SkillScore
from app.scoring.common import ReferenceReliability, reliability_confidence

ACTIVITY = "about_me"

# item_id -> the choice ("a" or "b") that is confidence-keyed for that item.
ITEM_KEYS: Final[dict[str, str]] = {}

# [DP] Confidence caps by age band (report: .3 / .5 / .7). Unknown band -> the strictest.
BAND_CAPS: Final[dict[str, float]] = {"5_7": 0.3, "8_10": 0.5, "11_12": 0.7}
STRICTEST_CAP = min(BAND_CAPS.values())
# [DP] Same-choice runs at least this long, across reverse-keyed items, halve confidence.
ACQUIESCENCE_MIN_ITEMS = 4

# [DP] No reliability source for an original two-picture item set at these ages.
REFERENCE_R0 = 0.6
REFERENCE_N0 = 8


def score_about_me(
    events: list[SignalEvent],
    child_id: uuid.UUID,
    is_baseline: bool = False,
    age_band: str | None = None,
    item_keys: Mapping[str, str] = ITEM_KEYS,
) -> list[SkillScore]:
    responses = [
        e
        for e in events
        if e.activity == ACTIVITY
        and e.event_type == "response"
        and e.payload.get("item_id") in item_keys
        and e.payload.get("choice") in ("a", "b")
    ]
    if not responses:
        return []

    keyed = [e for e in responses if e.payload["choice"] == item_keys[e.payload["item_id"]]]
    choices = [e.payload["choice"] for e in responses]
    acquiescent = len(responses) >= ACQUIESCENCE_MIN_ITEMS and len(set(choices)) == 1

    cap = BAND_CAPS.get(age_band or "", STRICTEST_CAP)
    confidence, components = reliability_confidence(
        len(responses),
        ReferenceReliability(
            r0=REFERENCE_R0,
            n0=REFERENCE_N0,
            source=f"[DP] placeholder; band cap {cap} for {age_band or 'unknown band'}",
            cap=cap,
        ),
        quality={"acquiescence": 0.5 if acquiescent else 1.0},
    )

    return [
        SkillScore(
            child_id=child_id,
            dimension="self_confidence",
            score=round(100.0 * len(keyed) / len(responses), 1),
            confidence=confidence,
            is_baseline=is_baseline,
            evidence={
                "activity": ACTIVITY,
                "facet": "self_perception",
                "event_ids": [str(e.event_id) for e in responses],
                "n_items": len(responses),
                "confidence_keyed_choices": len(keyed),
                "acquiescence_run": acquiescent,
                "age_band": age_band,
                "confidence_components": components,
            },
        )
    ]
