"""read_and_answer: decoding-gated passage reading, day 7.

A 30-60 s decoding probe (letter -> word -> sentence -> story ladder) runs first. Only a
child who reaches sentence level or above gets passages and a reading_comprehension score.
Every other child gets no score at all - "insufficient evidence", never a low score that
would push the plan engine. (In Sindh, 60% of grade-2 children scored zero on Urdu reading
comprehension [LIT EGRA Sindh 2024], so an ungated task would floor for most 5-7-year-olds.)
"""

import uuid

from app.models import SignalEvent, SkillScore
from app.scoring.common import ReferenceReliability, completion_factor, reliability_confidence

ACTIVITY = "read_and_answer"

DECODING_LEVELS = ("none", "letter", "word", "sentence", "story")
MIN_LEVEL_FOR_PASSAGES = "sentence"

# [DP] 3-5 levelled passages x 4-6 questions; placeholder r0 at ~20 items.
RELIABILITY = ReferenceReliability(
    r0=0.7, n0=20, source="[DP] placeholder, no reliability source for this task", cap=0.85
)


def decoding_level(events: list[SignalEvent]) -> str | None:
    """Highest decoding level the probe reached, or None if no probe was logged."""
    levels = [
        e.payload.get("level")
        for e in events
        if e.activity == ACTIVITY
        and e.event_type == "response"
        and e.payload.get("phase") == "decoding_probe"
        and e.payload.get("level") in DECODING_LEVELS
    ]
    if not levels:
        return None
    return max(levels, key=DECODING_LEVELS.index)


def score_read_and_answer(
    events: list[SignalEvent], child_id: uuid.UUID, is_baseline: bool = False
) -> list[SkillScore]:
    level = decoding_level(events)
    if level is None or DECODING_LEVELS.index(level) < DECODING_LEVELS.index(
        MIN_LEVEL_FOR_PASSAGES
    ):
        return []

    activity_events = [e for e in events if e.activity == ACTIVITY]
    passage_answers = [
        e
        for e in activity_events
        if e.event_type == "response"
        and e.payload.get("phase") == "passage"
        and isinstance(e.payload.get("correct"), bool)
    ]
    if not passage_answers:
        return []

    words_heard = [e for e in activity_events if e.event_type == "hint"]
    accuracy = sum(1 for e in passage_answers if e.payload["correct"]) / len(passage_answers)
    task_times = [
        e.payload["time_on_task_ms"]
        for e in passage_answers
        if isinstance(e.payload.get("time_on_task_ms"), (int, float))
    ]

    confidence, components = reliability_confidence(
        len(passage_answers),
        RELIABILITY,
        quality={"completion": completion_factor(activity_events, len(passage_answers))},
    )

    return [
        SkillScore(
            child_id=child_id,
            dimension="reading_comprehension",
            score=round(100.0 * accuracy, 1),
            confidence=confidence,
            is_baseline=is_baseline,
            evidence={
                "activity": ACTIVITY,
                "event_ids": [str(e.event_id) for e in passage_answers],
                "decoding_level": level,
                "n_trials": len(passage_answers),
                "tap_to_hear_words": len(words_heard),
                "avg_time_on_task_ms": (
                    round(sum(task_times) / len(task_times), 1) if task_times else None
                ),
                "confidence_components": components,
            },
        )
    ]
