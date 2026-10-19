"""The 12-key skill model adopted 2026-10-19 (docs/activity-map-research.md, "A twelve-key
skill model with nine dimensions scored in week 1").

- scored: an extractor writes skill_scores for it from week-1 play.
- captured: week 1 records evidence (audio, latency) but writes no score until a
  human-validated speech scoring pipeline exists (Phase B/C).
- reserved: no week-1 source at all.

`distractibility` and `sensory_regulation` are deliberately absent: distractibility is an
evidence sub-score ("distractor_cost") of sustained_attention, and sensory comfort is a
comfort-preferences profile, never a score.
"""

from typing import Final, Literal

DimensionStatus = Literal["scored", "captured", "reserved"]

SKILL_DIMENSIONS: Final[dict[str, DimensionStatus]] = {
    "sustained_attention": "scored",
    "impulse_control": "scored",
    "working_memory": "scored",
    "auditory_comprehension": "scored",
    "reading_comprehension": "scored",  # readers only (decoding-gated)
    "speech_perception": "scored",
    "emotion_recognition": "scored",
    "social_problem_solving": "scored",
    "self_confidence": "scored",  # provisional composite
    "articulation": "captured",
    "expressive_language": "captured",
    "social_communication": "reserved",
}

SCORED_DIMENSIONS: Final[frozenset[str]] = frozenset(
    key for key, status in SKILL_DIMENSIONS.items() if status == "scored"
)
