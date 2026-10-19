"""what_would_you_do: social information processing (SIP) vignettes, 6-8 scenes on day 5.
Feeds social_problem_solving (response evaluation and selection), not
social_communication: a multiple-choice vignette does not tap real-time enactment.

Each scene offers one option per response function. Score = 100 x share of
context-appropriate choices among scenes the rubric covers. Which functions fit which
scene is set in advance by a Pakistani reviewer panel (help-seeking from an elder or
teacher counts as competent in many scenes, not as "dependent"). Every choice gets a
neutral "what happens next" in the game - never "wrong".

The panel has not met yet, so SCENE_RUBRIC is empty and production writes no score until
it is filled in. The response profile is still stored once a rubric exists.
"""

import uuid
from collections.abc import Mapping
from typing import Final

from app.models import SignalEvent, SkillScore
from app.scoring.common import ReferenceReliability, completion_factor, reliability_confidence

ACTIVITY = "what_would_you_do"

RESPONSE_FUNCTIONS: Final = ("assertive_prosocial", "help_seeking", "withdraw", "retaliate")

# scene_id -> the response functions the reviewer panel rates context-appropriate.
# Generic SIP vocabulary only; no item wording from any published instrument.
SCENE_RUBRIC: Final[dict[str, frozenset[str]]] = {}

# [DP] No reliability exists for picture-choice SIP vignettes at these ages (the published
# kappa .91 is for coding open responses). Placeholder: .5 at the 8 vignettes week 1 runs.
RELIABILITY = ReferenceReliability(
    r0=0.5, n0=8, source="[DP] placeholder, no picture-choice SIP reliability", cap=0.7
)


def score_what_would_you_do(
    events: list[SignalEvent],
    child_id: uuid.UUID,
    is_baseline: bool = False,
    rubric: Mapping[str, frozenset[str]] = SCENE_RUBRIC,
) -> list[SkillScore]:
    activity_events = [e for e in events if e.activity == ACTIVITY]
    responses = [
        e
        for e in activity_events
        if e.event_type == "response"
        and isinstance(e.payload.get("scene_id"), str)
        and e.payload.get("chosen_function") in RESPONSE_FUNCTIONS
    ]
    rated = [e for e in responses if e.payload["scene_id"] in rubric]
    if not rated:
        return []

    appropriate = [
        e for e in rated if e.payload["chosen_function"] in rubric[e.payload["scene_id"]]
    ]

    profile = {function: 0 for function in RESPONSE_FUNCTIONS}
    for event in responses:
        profile[event.payload["chosen_function"]] += 1

    confidence, components = reliability_confidence(
        len(rated),
        RELIABILITY,
        quality={"completion": completion_factor(activity_events, len(responses))},
    )

    return [
        SkillScore(
            child_id=child_id,
            dimension="social_problem_solving",
            score=round(100.0 * len(appropriate) / len(rated), 1),
            confidence=confidence,
            is_baseline=is_baseline,
            evidence={
                "activity": ACTIVITY,
                "event_ids": [str(e.event_id) for e in rated],
                "n_scenes_rated": len(rated),
                "n_scenes_unrated": len(responses) - len(rated),
                "context_appropriate": len(appropriate),
                "response_profile": profile,
                # Descriptive only - "by accident / on purpose / don't know" is never a
                # penalty.
                "intent_answers": [
                    e.payload["intent"]
                    for e in responses
                    if isinstance(e.payload.get("intent"), str)
                ],
                "confidence_components": components,
            },
        )
    ]
