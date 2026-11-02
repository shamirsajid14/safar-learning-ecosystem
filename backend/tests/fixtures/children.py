import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date

from app.db import SessionLocal
from app.models import Child, Guardian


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
        # Every child-owned table cascades from children.id, so this removes everything
        # the test wrote for the child.
        db = SessionLocal()
        try:
            db.query(Child).filter_by(id=child_id).delete()
            db.query(Guardian).filter_by(id=guardian_id).delete()
            db.commit()
        finally:
            db.close()
