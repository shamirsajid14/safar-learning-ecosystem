from typing import Literal
from uuid import UUID

from pydantic import BaseModel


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
