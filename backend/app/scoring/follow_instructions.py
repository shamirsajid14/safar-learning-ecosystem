"""follow_instructions: Gathercole's following-instructions paradigm (verbal working memory
through enactment), played once on day 3.

- working_memory ("wm_verbal" sub-score): partial credit, 100 x steps done in the right
  serial position / steps presented. All-or-nothing span scoring is less reliable.
- auditory_comprehension: the same accuracy, but only when the colour/shape vocabulary
  pre-check passed. A failed pre-check is a language flag in evidence, not a score.
- Repeat requests (`hint`) are logged separately from errors, as evidence.
"""

import uuid

from app.models import SignalEvent, SkillScore
from app.scoring.common import ReferenceReliability, completion_factor, reliability_confidence

ACTIVITY = "follow_instructions"

# [DP] No reliability source for a tablet following-instructions task in this age range;
# ~10 items per run (lengths 1-5, two per length) with a placeholder r0.
RELIABILITY = ReferenceReliability(
    r0=0.6, n0=10, source="[DP] placeholder, no child reliability source", cap=0.75
)


def score_follow_instructions(
    events: list[SignalEvent], child_id: uuid.UUID, is_baseline: bool = False
) -> list[SkillScore]:
    activity_events = [e for e in events if e.activity == ACTIVITY]
    responses = [e for e in activity_events if e.event_type == "response"]
    vocab_checks = [
        e
        for e in responses
        if e.payload.get("phase") == "vocab_check" and isinstance(e.payload.get("correct"), bool)
    ]
    valid = [
        e
        for e in responses
        if e.payload.get("phase") != "vocab_check"
        and isinstance(e.payload.get("n_steps"), int)
        and e.payload["n_steps"] > 0
        and isinstance(e.payload.get("steps_followed"), int)
    ]
    if not valid:
        return []

    repeat_requests = [e for e in activity_events if e.event_type == "hint"]
    total_steps = sum(e.payload["n_steps"] for e in valid)
    followed_steps = sum(
        max(0, min(e.payload["steps_followed"], e.payload["n_steps"])) for e in valid
    )
    accuracy = followed_steps / total_steps
    vocab_passed = bool(vocab_checks) and all(e.payload["correct"] for e in vocab_checks)

    confidence, components = reliability_confidence(
        len(valid),
        RELIABILITY,
        quality={"completion": completion_factor(activity_events, len(valid))},
    )
    base_evidence = {
        "activity": ACTIVITY,
        "event_ids": [str(e.event_id) for e in valid],
        "n_trials": len(valid),
        "steps_followed": followed_steps,
        "steps_total": total_steps,
        "repeat_requests": len(repeat_requests),
        "vocab_check": ("passed" if vocab_passed else ("failed" if vocab_checks else "not_run")),
        "confidence_components": components,
    }

    scores = [
        SkillScore(
            child_id=child_id,
            dimension="working_memory",
            score=round(100.0 * accuracy, 1),
            confidence=confidence,
            is_baseline=is_baseline,
            evidence={**base_evidence, "sub_score": "wm_verbal"},
        )
    ]
    if vocab_passed:
        scores.append(
            SkillScore(
                child_id=child_id,
                dimension="auditory_comprehension",
                score=round(100.0 * accuracy, 1),
                confidence=confidence,
                is_baseline=is_baseline,
                evidence=dict(base_evidence),
            )
        )
    return scores
