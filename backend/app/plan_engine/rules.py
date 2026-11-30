from collections.abc import Callable
from dataclasses import dataclass, field

from app.models import SkillScore

LOW_SCORE_THRESHOLD = 40
# Confidence is estimated reliability after quality penalties (scoring/common.py), so this
# gate means "estimated reliability of at least .5".
MIN_CONFIDENCE_FOR_LOW = 0.5


@dataclass
class Profile:
    """Latest skill score per dimension for one child, plus the human-confirmed support
    signals (models/support.py) the rules that can't fire from week-1 scores read."""

    scores: dict[str, SkillScore]
    # kind -> ids of confirmed SupportSignal rows, stored in the plan rationale (rule #7).
    confirmed_signals: dict[str, list[str]] = field(default_factory=dict)

    def low(self, dimension: str) -> bool:
        score = self.scores.get(dimension)
        if score is None:
            return False
        return score.score < LOW_SCORE_THRESHOLD and score.confidence >= MIN_CONFIDENCE_FOR_LOW

    def has_confirmed(self, kind: str) -> bool:
        return bool(self.confirmed_signals.get(kind))

    @classmethod
    def from_scores(
        cls,
        scores: list[SkillScore],
        confirmed_signals: dict[str, list[str]] | None = None,
    ) -> "Profile":
        # Expects at most one score per dimension; if duplicates are passed, the last one wins.
        return cls(
            scores={score.dimension: score for score in scores},
            confirmed_signals=dict(confirmed_signals or {}),
        )


@dataclass(frozen=True)
class Rule:
    name: str
    when: Callable[[Profile], bool]
    add: dict[str, float]


# Thresholds and weights are placeholders pending pilot data (PROJECT.md §6). Rule
# triggers follow the 2026-10-19 decision log rows.
RULES: list[Rule] = [
    Rule(
        "low_attention",
        when=lambda p: p.low("sustained_attention") or p.low("impulse_control"),
        add={"focus_attention": 1.0},
    ),
    # Week-1 speech audio is captured, not scored, so speech_language can only come from a
    # guardian/teacher concern a human has reviewed (rule #8). Deliberately NOT low
    # speech_perception: the perception -> production link is unresolved.
    Rule(
        "speech_need",
        when=lambda p: p.has_confirmed("speech_concern"),
        add={"speech_language": 1.0},
    ),
    Rule(
        "social_need",
        when=lambda p: p.low("social_problem_solving") or p.low("emotion_recognition"),
        add={"social_emotional": 1.0},
    ),
    Rule(
        "confidence_need",
        when=lambda p: p.low("self_confidence"),
        add={"confidence_builder": 1.0},
    ),
    # Sensory comfort is not a score: guardian/therapist input, or a human-confirmed
    # app-detected comfort pattern.
    Rule(
        "sensory_need",
        when=lambda p: p.has_confirmed("sensory_need"),
        add={"routine_sensory": 0.5},
    ),
]
