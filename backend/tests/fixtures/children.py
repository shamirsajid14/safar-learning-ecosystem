import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date

from sqlalchemy import delete

from app.db import SessionLocal
from app.models import (
    ActivityRun,
    Child,
    ChildSession,
    Guardian,
    Plan,
    PlanModule,
    SafetyFlag,
    SignalEvent,
    SkillScore,
    SupportSignal,
    Week1Progress,
)


@contextmanager
def real_child(date_of_birth: date = date(2018, 1, 1)) -> Iterator[uuid.UUID]:
    """A real children row (for tables with an FK to it), cleaned up with everything the
    test may have written for it."""
    db = SessionLocal()
    guardian = Guardian(
        name="Test Guardian",
        relationship="mother",
        phone=f"+92300{uuid.uuid4().int % 10**7:07d}",
    )
    db.add(guardian)
    db.flush()
    child = Child(
        guardian_id=guardian.id,
        name="Test Child",
        date_of_birth=date_of_birth,
        area="karachi",
        schooling="home_school",
        home_languages=["urdu"],
    )
    db.add(child)
    db.commit()
    child_id, guardian_id = child.id, guardian.id
    db.close()
    try:
        yield child_id
    finally:
        db = SessionLocal()
        try:
            plan_ids = [p.id for p in db.query(Plan).filter_by(child_id=child_id).all()]
            db.query(PlanModule).filter(PlanModule.plan_id.in_(plan_ids)).delete(
                synchronize_session=False
            )
            db.query(Plan).filter_by(child_id=child_id).delete()
            db.query(SkillScore).filter_by(child_id=child_id).delete()
            db.query(SafetyFlag).filter_by(child_id=child_id).delete()
            db.query(SupportSignal).filter_by(child_id=child_id).delete()
            db.query(Week1Progress).filter_by(child_id=child_id).delete()
            db.execute(delete(SignalEvent).where(SignalEvent.child_id == child_id))
            session_ids = [s.id for s in db.query(ChildSession).filter_by(child_id=child_id)]
            db.query(ActivityRun).filter(ActivityRun.session_id.in_(session_ids)).delete(
                synchronize_session=False
            )
            db.query(ChildSession).filter_by(child_id=child_id).delete()
            db.query(Child).filter_by(id=child_id).delete()
            db.query(Guardian).filter_by(id=guardian_id).delete()
            db.commit()
        finally:
            db.close()
