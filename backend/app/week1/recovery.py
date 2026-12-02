from typing import Final
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ActivityRun, ChildSession, SignalEvent
from app.schemas.today import ResumableRunOut
from app.week1.gate import TERMINAL_STATUSES

STARS: Final = "stars_not_clouds"


def week1_run_state(
    db: Session, child_id: UUID, day: int, *, can_play: bool
) -> tuple[list[str], ResumableRunOut | None]:
    rows = db.execute(
        select(ActivityRun, ChildSession.ended_at)
        .join(ChildSession, ActivityRun.session_id == ChildSession.id)
        .where(ChildSession.child_id == child_id, ActivityRun.day_index == day)
        .order_by(ActivityRun.started_at.desc(), ActivityRun.id.desc())
    ).all()
    finished = sorted({run.activity for run, _ in rows if run.status in TERMINAL_STATUSES})
    if not can_play or STARS in finished:
        return finished, None

    for run, session_ended_at in rows:
        if (
            run.activity != STARS
            or run.activity_version != "2.0.0"
            or run.trial_order is None
            or run.status != "started"
            or session_ended_at is not None
        ):
            continue
        accepted = db.scalars(
            select(SignalEvent.event_id)
            .where(
                SignalEvent.child_id == child_id,
                SignalEvent.session_id == run.session_id,
                SignalEvent.activity_run_id == run.id,
                SignalEvent.activity == run.activity,
                SignalEvent.activity_version == run.activity_version,
                SignalEvent.event_type.in_(("response", "quit")),
                SignalEvent.source == "game",
            )
            .order_by(SignalEvent.event_id)
        ).all()
        return finished, ResumableRunOut(
            session_id=run.session_id,
            run_id=run.id,
            activity=STARS,
            activity_version=run.activity_version,
            trial_order=run.trial_order,
            accepted_event_ids=list(accepted),
        )
    return finished, None
