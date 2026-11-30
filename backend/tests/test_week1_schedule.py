from collections import Counter

import pytest

from app.models.sessions import WEEK1_DAYS
from app.schemas.events import REGISTERED_ACTIVITIES
from app.week1.schedule import REPEATED_ACTIVITIES, SCHEDULE, TOWER_MINI_GAME, activities_for_day


def test_schedule_covers_every_week1_day() -> None:
    assert set(SCHEDULE) == set(range(1, WEEK1_DAYS + 1))


def test_schedule_activities_are_all_registered() -> None:
    for day, activities in SCHEDULE.items():
        for activity in activities:
            assert activity in REGISTERED_ACTIVITIES, f"day {day}: {activity!r} not registered"


def test_schedule_matches_the_adopted_2026_10_19_table() -> None:
    assert SCHEDULE == {
        1: ("sensory_setup", "stars_not_clouds", "which_word"),
        2: ("watch_the_pond", "how_does_she_feel", "story_and_questions"),
        3: ("copy_the_pattern", "follow_instructions", "oops_try_again", "level_choice"),
        4: ("stars_not_clouds", "speak_this_line", "name_the_picture"),
        5: ("what_would_you_do", "about_me", "oops_try_again", "level_choice"),
        6: ("watch_the_pond", "how_does_she_feel", "story_and_questions"),
        7: (
            "copy_the_pattern",
            "read_and_answer",
            "retell_the_story",
            "oops_try_again",
            "level_choice",
        ),
    }


def test_fifteen_activities_counting_the_tower_mini_game_once() -> None:
    keys = {a for day in SCHEDULE.values() for a in day}
    assert len(keys - set(TOWER_MINI_GAME)) + 1 == 15


def test_five_repeats_all_land_on_days_four_to_seven() -> None:
    counts = Counter(a for day in SCHEDULE.values() for a in day)
    # story_and_questions also spans two days, but with different stories (1-2, then 3-4):
    # split content, not a repeat of the same task.
    assert {a for a, n in counts.items() if n > 1} == REPEATED_ACTIVITIES | {"story_and_questions"}
    for activity in REPEATED_ACTIVITIES:
        later_days = [d for d in range(4, 8) if activity in SCHEDULE[d]]
        assert later_days, f"{activity} has no repeat on days 4-7"


@pytest.mark.parametrize(
    "removed",
    ["wait_for_the_bell", "chat_with_a_character", "distraction_garden", "mood_check_in"],
)
def test_removed_activities_are_not_scheduled(removed: str) -> None:
    assert all(removed not in day for day in SCHEDULE.values())


def test_attention_tasks_lead_the_day_they_appear_on() -> None:
    # Attention-heavy tasks go first in the session (time-on-task decline), except day 1
    # where the comfort setup comes first.
    for day, activities in SCHEDULE.items():
        for task in ("stars_not_clouds", "watch_the_pond"):
            if task in activities and day != 1:
                assert activities[0] == task


@pytest.mark.parametrize("day_index", [0, 8])
def test_activities_for_day_rejects_out_of_range(day_index: int) -> None:
    with pytest.raises(ValueError):
        activities_for_day(day_index)
