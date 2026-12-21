"""Select the same scheduled runs and accepted events for scoring and reporting."""

from uuid import UUID

from sqlalchemy import and_, or_, select
from sqlalchemy.engine import ScalarResult
from sqlalchemy.orm import Session

from app.models import ActivityRun, ChildSession, SignalEvent
from app.week1.gate import TERMINAL_STATUSES
from app.week1.schedule import SCHEDULE


def baseline_runs(db: Session, child_id: UUID) -> list[ActivityRun]:
    """Take the first finished run of each scheduled slot, including legitimate skips."""
    runs = db.scalars(
        select(ActivityRun)
        .join(ChildSession, ActivityRun.session_id == ChildSession.id)
        .where(
            ChildSession.child_id == child_id,
            ActivityRun.assignment_id.is_(None),
            ActivityRun.status.in_(TERMINAL_STATUSES),
            ActivityRun.ended_at.is_not(None),
            or_(
                *(
                    and_(ActivityRun.day_index == day, ActivityRun.activity.in_(activities))
                    for day, activities in SCHEDULE.items()
                )
            ),
        )
        .order_by(ActivityRun.ended_at, ActivityRun.id)
    )
    slots: dict[tuple[int | None, str], ActivityRun] = {}
    for run in runs:
        slots.setdefault((run.day_index, run.activity), run)
    return list(slots.values())


def baseline_events(db: Session, child_id: UUID, run_ids: list[UUID]) -> ScalarResult[SignalEvent]:
    return db.scalars(
        select(SignalEvent)
        .join(ActivityRun, ActivityRun.id == SignalEvent.activity_run_id)
        .where(
            ActivityRun.id.in_(run_ids),
            SignalEvent.child_id == child_id,
            SignalEvent.session_id == ActivityRun.session_id,
            SignalEvent.activity == ActivityRun.activity,
            SignalEvent.activity_version == ActivityRun.activity_version,
            SignalEvent.source == "game",
            SignalEvent.ts_server <= ActivityRun.ended_at,
        )
    )
