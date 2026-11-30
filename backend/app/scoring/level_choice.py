"""level_choice: challenge calibration inside the tower mini-game (days 3, 5, 7; two
three-door choice points per day). One facet of self_confidence ("challenge calibration").

The tower game logs its rounds under this activity key too, so each choice can be
compared with the level the child's own success supports - server-side, not trusted from
the client:

- round:  {"phase": "round", "level": "practice"|"fun"|"big_challenge", "success": bool}
- choice: {"phase": "choice", "choice_point": int, "chosen_level": ..., "door_position": int}

Calibration [DP]: choosing at or one step above the supported level scores 100, one step
below scores 50, two steps away (either way) scores 0. Extreme under- or over-choice is
what Atkinson's model associates with avoidance motivation [LIT Slade & Rush 1991]. Every
door earns the same effort reward in the game, so no choice is a fail (rule #5).
"""

import uuid
from typing import Final

from app.models import SignalEvent, SkillScore
from app.scoring.common import ReferenceReliability, reliability_confidence

ACTIVITY = "level_choice"
LEVELS: Final = ("practice", "fun", "big_challenge")
# [DP] A level counts as "supported" once the child succeeds on at least half its rounds.
SUPPORTED_SUCCESS_RATE = 0.5
# [DP] Points per calibration distance (chosen index - supported index).
CALIBRATION_POINTS: Final[dict[int, float]] = {-2: 0.0, -1: 50.0, 0: 100.0, 1: 100.0, 2: 0.0}

# [DP] No source gives a minimum number of choice points for a reliable score; .5 at the
# 6 week-1 choice points, low cap until validated against teacher/parent ratings.
RELIABILITY = ReferenceReliability(
    r0=0.5, n0=6, source="[DP] placeholder, 6 choice points in week 1", cap=0.7
)


def supported_level(rounds: list[SignalEvent]) -> str:
    """Highest level the child succeeded on at least half the time; practice if none."""
    best = LEVELS[0]
    for level in LEVELS:
        played = [e for e in rounds if e.payload["level"] == level]
        if played and sum(1 for e in played if e.payload["success"]) / len(played) >= (
            SUPPORTED_SUCCESS_RATE
        ):
            best = level
    return best


def score_level_choice(
    events: list[SignalEvent], child_id: uuid.UUID, is_baseline: bool = False
) -> list[SkillScore]:
    activity_events = [e for e in events if e.activity == ACTIVITY and e.event_type == "response"]
    rounds = [
        e
        for e in activity_events
        if e.payload.get("phase") == "round"
        and e.payload.get("level") in LEVELS
        and isinstance(e.payload.get("success"), bool)
    ]
    choices = [
        e
        for e in activity_events
        if e.payload.get("phase") == "choice" and e.payload.get("chosen_level") in LEVELS
    ]
    if not choices:
        return []

    # Compare each choice with the rounds of its own run (that day's tower game).
    per_choice = []
    for choice in choices:
        run_rounds = [r for r in rounds if r.activity_run_id == choice.activity_run_id]
        supported = supported_level(run_rounds)
        distance = LEVELS.index(choice.payload["chosen_level"]) - LEVELS.index(supported)
        per_choice.append(
            {
                "event_id": str(choice.event_id),
                "chosen": choice.payload["chosen_level"],
                "supported": supported,
                "distance": distance,
                "points": CALIBRATION_POINTS[distance],
            }
        )

    positions = [
        c.payload["door_position"]
        for c in choices
        if isinstance(c.payload.get("door_position"), int)
    ]
    confidence, components = reliability_confidence(len(choices), RELIABILITY)

    return [
        SkillScore(
            child_id=child_id,
            dimension="self_confidence",
            score=round(sum(c["points"] for c in per_choice) / len(per_choice), 1),
            confidence=confidence,
            is_baseline=is_baseline,
            evidence={
                "activity": ACTIVITY,
                "facet": "challenge_calibration",
                "event_ids": [str(e.event_id) for e in choices + rounds],
                "n_choice_points": len(choices),
                "choices": per_choice,
                # 5-7-year-olds pick by position; door positions are counterbalanced in
                # the game, and a single-position streak is worth seeing here.
                "same_door_every_time": len(positions) >= 3 and len(set(positions)) == 1,
                "confidence_components": components,
            },
        )
    ]
