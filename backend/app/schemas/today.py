from typing import Literal
from uuid import UUID

from pydantic import BaseModel

from app.schemas.assignments import AssignmentOut

ResumableActivity = Literal[
    "stars_not_clouds",
    "watch_the_pond",
    "which_word",
    "copy_the_pattern",
    "sensory_setup",
    "how_does_she_feel",
    "story_and_questions",
    "follow_instructions",
    "oops_try_again",
    "level_choice",
    "name_the_picture",
    "what_would_you_do",
    "about_me",
    "read_and_answer",
    "retell_the_story",
]


class ResumableRunOut(BaseModel):
    session_id: UUID
    run_id: UUID
    activity: ResumableActivity
    activity_version: str
    content_version: str | None = None
    trial_order: list[str] = []
    accepted_event_ids: list[UUID]


class TodayOut(BaseModel):
    child_id: UUID
    phase: Literal["week1", "recheck", "plan"]
    day_index: int | None
    activities: list[str]
    plan_id: UUID | None = None
    # Week 1 only: earlier skipped activities offered once more, optional, after today's.
    reoffer: list[str] = []
    # Re-check only: which re-check this is (1 = first, 6 weeks after week 1).
    recheck_sequence: int | None = None
    finished_activities: list[str] = []
    assignments: list[AssignmentOut] = []
    resumable_run: ResumableRunOut | None = None


class Week1ProgressOut(BaseModel):
    child_id: UUID
    completed_day_indices: list[int]
    total_days: int


Week1ActivityResultStatus = Literal[
    "missing",
    "skipped",
    "stopped",
    "comfort",
    "recorded",
    "recording_declined",
    "no_recording",
    "reading_gate",
    "unscored",
    "insufficient",
    "responses_saved",
]


class Week1ActivityResultOut(BaseModel):
    day_index: int
    activity: str
    status: Week1ActivityResultStatus
    responses: int = 0
    recordings: int = 0
    rejected_events: int = 0
    prompt_locale: str | None = None


class Week1SkillResultOut(BaseModel):
    dimension: str
    score: float
    confidence: float
    evidence_count: int


class Week1ResultsOut(BaseModel):
    activities: list[Week1ActivityResultOut]
    skills: list[Week1SkillResultOut]
