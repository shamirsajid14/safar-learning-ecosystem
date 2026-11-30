"""Scheduled re-checks (decision log 2026-10-05: full re-evaluation every 6 weeks).

The child replays the five tasks week 1 repeats, in the same fixed order as week 1 (the
schedule's rule: same order for every child and every re-evaluation). When all of them
have a finished run, scores are recomputed and the plan regenerated, so progress is
measured against the child's own baseline (rule #3).
"""

import uuid
from datetime import datetime, timedelta
from typing import Final

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ActivityRun, ChildSession, Recheck, Week1Progress
from app.models.sessions import WEEK1_DAYS
from app.scoring.pipeline import recompute_and_replan
from app.week1.schedule import TOWER_MINI_GAME

RECHECK_INTERVAL: Final = timedelta(weeks=6)
RECHECK_ACTIVITIES: Final[tuple[str, ...]] = (
    "stars_not_clouds",
    "watch_the_pond",
    "how_does_she_feel",
    "copy_the_pattern",
    *TOWER_MINI_GAME,
)
FINISHED: Final = ("completed", "skipped", "quit")


def open_recheck(db: Session, child_id: uuid.UUID) -> Recheck | None:
    return db.scalar(
        select(Recheck).where(Recheck.child_id == child_id, Recheck.completed_at.is_(None))
    )


def _anchor(db: Session, child_id: uuid.UUID) -> tuple[datetime | None, int]:
    """When the last measurement finished, and how many re-checks came before."""
    last = db.scalar(
        select(Recheck)
        .where(Recheck.child_id == child_id, Recheck.completed_at.is_not(None))
        .order_by(Recheck.sequence.desc())
        .limit(1)
    )
    if last is not None and last.completed_at is not None:
        return last.completed_at, last.sequence
    week1_done = db.scalar(
        select(Week1Progress.completed_at).where(
            Week1Progress.child_id == child_id, Week1Progress.day_index == WEEK1_DAYS
        )
    )
    return week1_done, 0


def schedule_if_due(db: Session, child_id: uuid.UUID, now: datetime) -> Recheck | None:
    """Open the next re-check when 6 weeks have passed. Does not commit."""
    if open_recheck(db, child_id) is not None:
        return None
    anchor, sequence = _anchor(db, child_id)
    if anchor is None or now < anchor + RECHECK_INTERVAL:
        return None
    recheck = Recheck(child_id=child_id, sequence=sequence + 1, due_at=anchor + RECHECK_INTERVAL)
    db.add(recheck)
    db.flush()
    return recheck


def remaining_activities(db: Session, recheck: Recheck) -> list[str]:
    done = set(
        db.scalars(
            select(ActivityRun.activity)
            .join(ChildSession, ActivityRun.session_id == ChildSession.id)
            .where(
                ChildSession.child_id == recheck.child_id,
                ActivityRun.started_at >= recheck.created_at,
                ActivityRun.status.in_(FINISHED),
            )
        ).all()
    )
    return [a for a in RECHECK_ACTIVITIES if a not in done]


def try_complete(db: Session, child_id: uuid.UUID, now: datetime) -> bool:
    """Close the open re-check once every task has a finished run, then recompute.
    Returns True if it just completed. Commits when it does."""
    recheck = open_recheck(db, child_id)
    if recheck is None or remaining_activities(db, recheck):
        return False
    recheck.completed_at = now
    db.flush()
    recompute_and_replan(db, child_id, is_baseline=False)
    return True
