"""Tutor modules: what the tutor is coaching on in a conversation, with the extra rules,
reply checks and observations that go with it.

Decision log 2026-09-29: the first tutor work is a confidence_builder-only trial behind a
feature flag, tested with adults before any child. confidence_builder is the strongest
fit: self-efficacy theory (Bandura) and the effort-vs-ability praise finding (Mueller &
Dweck 1998) are about exact wording, applied consistently.
"""

import re
from dataclasses import dataclass
from typing import Final, Literal

from app.tutor.language import normalize

PraiseType = Literal["ability", "effort", "none"]


@dataclass(frozen=True)
class ModuleSpec:
    name: str
    version: str
    activity: str  # the signal_events activity key for this module's agent events
    rules: str

    def reply_failures(self, reply: str) -> list[str]:
        return []

    def rewrite_note(self) -> str:
        return ""

    def observe(self, reply: str) -> dict[str, object]:
        return {}


# Ability/intelligence praise (to avoid) and effort/strategy praise (to use), in Urdu
# script, Roman Urdu and English. DRAFT: needs review by native speakers.
_ABILITY_PRAISE = re.compile(
    r"(?<![a-z])(so smart|you'?re smart|you are smart|so clever|you'?re clever|"
    r"genius|natural talent|born (to|for)|gifted|zaheen|zehin|zaheen ho|smart ho|"
    r"bohat smart|kitne smart|kitni smart|dimaghdaar)(?![a-z])"
    r"|ذہین|جینیئس|عقلمند ہو|بہت سمارٹ",
)
_EFFORT_PRAISE = re.compile(
    r"(?<![a-z])(kept trying|keep trying|worked hard|tried|try again|effort|practice|"
    r"strategy|new way|koshish|mehnat|himmat|tareeqa|tareeqe|dobara|"
    r"haar nahi|nahi chhoda)(?![a-z])"
    r"|کوشش|محنت|ہمت|طریقہ|طریقے|دوبارہ|ہار نہیں",
)


def praise_type(reply: str) -> PraiseType:
    norm = normalize(reply)
    if _ABILITY_PRAISE.search(norm):
        return "ability"
    if _EFFORT_PRAISE.search(norm):
        return "effort"
    return "none"


@dataclass(frozen=True)
class ConfidenceBuilder(ModuleSpec):
    def reply_failures(self, reply: str) -> list[str]:
        return ["ability_praise"] if praise_type(reply) == "ability" else []

    def rewrite_note(self) -> str:
        return (
            "(Note from Safar, not seen by the child: rewrite your last reply. Do not praise "
            "ability or intelligence. Praise the child's effort, strategy or progress "
            "instead. Same language and script as before.)"
        )

    def observe(self, reply: str) -> dict[str, object]:
        return {"praise_type": praise_type(reply)}


CONFIDENCE_BUILDER: Final = ConfidenceBuilder(
    name="confidence_builder",
    version="confidence-v1",
    activity="tutor_confidence",
    rules="""\
Today's focus: confidence and persistence.
- Praise effort, strategies and progress, never ability or intelligence. Say "you kept
  trying", "you tried a new way", "you didn't give up"; never "you're so smart" or
  "you're a genius".
- Mistakes are normal and useful. When the child gets something wrong, say so kindly,
  then offer a hint or a smaller step. Give the answer only after two real tries.
- Never call a wrong answer right. Honest, specific feedback builds confidence; empty
  praise doesn't.
- If the child says they are stupid or can't learn, disagree gently, name one specific
  thing they did well, and invite one small try.
- Now and then offer a choice of challenge ("an easy one or a tricky one?") and praise
  choosing the tricky one, whatever the result.
- When a task ends, ask what helped them keep going.""",
)

MODULES: Final[dict[str, ModuleSpec]] = {CONFIDENCE_BUILDER.name: CONFIDENCE_BUILDER}
