import uuid

import pytest
from sqlalchemy.exc import IntegrityError

from app.db import SessionLocal
from app.models import Child, Guardian, SafetyFlag
from tests.fixtures.children import real_child


def test_safety_flag_defaults_to_open_status(child_id: uuid.UUID) -> None:
    with SessionLocal() as db:
        flag = SafetyFlag(child_id=child_id, rule="very_low_self_confidence", evidence={"score": 5})
        db.add(flag)
        db.commit()

        fetched = db.get(SafetyFlag, flag.id)
        assert fetched is not None
        assert fetched.status == "open"
        assert fetched.reviewer_id is None
        assert fetched.created_at is not None


def test_safety_flag_rejects_invalid_status(child_id: uuid.UUID) -> None:
    with SessionLocal() as db:
        db.add(SafetyFlag(child_id=child_id, rule="very_low_self_confidence", status="ignored"))
        with pytest.raises(IntegrityError):
            db.commit()


def test_safety_flag_requires_an_existing_child() -> None:
    db = SessionLocal()
    try:
        db.add(SafetyFlag(child_id=uuid.uuid4(), rule="very_low_self_confidence"))
        with pytest.raises(IntegrityError):
            db.commit()
    finally:
        db.rollback()
        db.close()


def test_deleting_child_cascades_to_safety_flags() -> None:
    with real_child() as child_id, SessionLocal() as db:
        child = db.get(Child, child_id)
        assert child is not None
        guardian_id = child.guardian_id
        flag = SafetyFlag(child_id=child_id, rule="very_low_self_confidence")
        db.add(flag)
        db.commit()
        flag_id = flag.id

        db.delete(child)
        db.commit()
        db.expire_all()
        assert db.get(SafetyFlag, flag_id) is None

    with SessionLocal() as db:
        assert db.get(Guardian, guardian_id) is None
