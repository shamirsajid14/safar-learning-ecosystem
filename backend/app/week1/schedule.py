"""The 7-day week-1 schedule, adopted 2026-10-19 from docs/activity-map-research.md
("A revised seven-day schedule with five spread repeats").

Same activities, same order and same within-day position for every child and every
re-evaluation: a fixed order keeps the order confound constant within each child, so it
cancels out of baseline-relative change (rule #3). The age band adjusts content and
starting difficulty only, never which activities appear or when.

Five tasks repeat across days 4-7 so every rule-driving dimension gets at least two
observations: stars_not_clouds, watch_the_pond, how_does_she_feel, copy_the_pattern and the
tower mini-game. The tower mini-game is one game that logs two activity keys back to back:
oops_try_again (persistence after a setback) and level_choice (choice points).

Not in week 1: wait_for_the_bell and chat_with_a_character (deferred), distraction_garden
(now a distractor condition inside watch_the_pond, not its own activity) and mood_check_in
(session-level context via sessions.mood_before/mood_after, not a scheduled activity).
"""

from typing import Final

from app.models.sessions import WEEK1_DAYS

TOWER_MINI_GAME: Final[tuple[str, ...]] = ("oops_try_again", "level_choice")

SCHEDULE: Final[dict[int, tuple[str, ...]]] = {
    # Comfort first; impulse anchor; speech data that needs no microphone.
    1: ("sensory_setup", "stars_not_clouds", "which_word"),
    # Sustained-attention anchor (distractor set A); emotion (set A); listening (stories 1-2).
    2: ("watch_the_pond", "how_does_she_feel", "story_and_questions"),
    # Working memory in both modalities; first confidence facets (setback 1, choices 1-2).
    3: ("copy_the_pattern", "follow_instructions", *TOWER_MINI_GAME),
    # Repeat 1; speech audio capture only (consent-gated, neutral skip without audio consent).
    4: ("stars_not_clouds", "speak_this_line", "name_the_picture"),
    # Social reasoning; self-perception; repeat 2 (setback 2, choices 3-4).
    5: ("what_would_you_do", "about_me", *TOWER_MINI_GAME),
    # Repeats 3-4 (distractor set B, emotion set B); listening (stories 3-4).
    6: ("watch_the_pond", "how_does_she_feel", "story_and_questions"),
    # Repeat 5; reading for readers only (decoding probe first); retell capture; final
    # confidence run (setback 3, choices 5-6).
    7: ("copy_the_pattern", "read_and_answer", "retell_the_story", *TOWER_MINI_GAME),
}

# Activities that appear on more than one day. Each run is a separate activity_run tagged
# with its own day_index, so the gate (week1/gate.py) counts each day independently.
REPEATED_ACTIVITIES: Final[frozenset[str]] = frozenset(
    {"stars_not_clouds", "watch_the_pond", "how_does_she_feel", "copy_the_pattern"}
    | set(TOWER_MINI_GAME)
)

assert set(SCHEDULE) == set(range(1, WEEK1_DAYS + 1)), "SCHEDULE must cover every week-1 day"


def activities_for_day(day_index: int) -> tuple[str, ...]:
    try:
        return SCHEDULE[day_index]
    except KeyError:
        raise ValueError(f"day_index must be between 1 and {WEEK1_DAYS}") from None
