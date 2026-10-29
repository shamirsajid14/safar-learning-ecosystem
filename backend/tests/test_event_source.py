"""Event provenance (decision log 2026-09-29): game vs agent, and scoring reads games only."""

import uuid
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from app.db import SessionLocal
from app.events.service import record_agent_event
from app.main import app
from app.models import SignalEvent, SkillScore
from app.scoring.service import recompute_scores
from tests.fixtures.events import make_event

client = TestClient(app)


def _cleanup(child_id: uuid.UUID) -> None:
    db = SessionLocal()
    try:
        db.query(SkillScore).filter_by(child_id=child_id).delete()
        db.execute(delete(SignalEvent).where(SignalEvent.child_id == child_id))
        db.commit()
    finally:
        db.close()


def test_client_events_are_stored_as_game_even_if_source_is_sent() -> None:
    child_id = uuid.uuid4()
    event = {
        "event_id": str(uuid.uuid4()),
        "child_id": str(child_id),
        "session_id": str(uuid.uuid4()),
        "activity_run_id": str(uuid.uuid4()),
        "activity": "stars_not_clouds",
        "activity_version": "1.0.0",
        "event_type": "tap",
        "ts_client": datetime.now(UTC).isoformat(),
        "payload": {},
        # A client cannot claim agent provenance; unknown fields are ignored.
        "source": "agent",
        "model": "fake",
        "prompt_version": "fake",
    }
    try:
        assert client.post("/events/batch", json={"events": [event]}).status_code == 200
        db = SessionLocal()
        try:
            row = db.scalars(select(SignalEvent).where(SignalEvent.child_id == child_id)).one()
            assert (row.source, row.model, row.prompt_version) == ("game", None, None)
        finally:
            db.close()
    finally:
        _cleanup(child_id)


def test_agent_event_records_model_and_prompt_version() -> None:
    child_id = uuid.uuid4()
    db = SessionLocal()
    try:
        eid = record_agent_event(
            db,
            child_id=child_id,
            session_id=uuid.uuid4(),
            activity_run_id=uuid.uuid4(),
            activity="about_me",
            activity_version="1.0.0",
            event_type="response",
            payload={"note": "agent observation"},
            model="test-model",
            prompt_version="confidence-v1",
        )
        db.commit()
        row = db.get(SignalEvent, eid)
        assert row is not None
        assert (row.source, row.model, row.prompt_version) == (
            "agent",
            "test-model",
            "confidence-v1",
        )
    finally:
        db.close()
        _cleanup(child_id)


def test_agent_event_without_provenance_is_refused() -> None:
    with pytest.raises(ValueError):
        record_agent_event(
            SessionLocal(),
            child_id=uuid.uuid4(),
            session_id=uuid.uuid4(),
            activity_run_id=uuid.uuid4(),
            activity="about_me",
            activity_version="1.0.0",
            event_type="response",
            payload={},
            model="",
            prompt_version="v1",
        )


def test_database_refuses_agent_row_without_model() -> None:
    db = SessionLocal()
    try:
        event = make_event(uuid.uuid4(), "about_me", "response")
        event.source = "agent"
        db.add(event)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
    finally:
        db.close()


def test_scoring_ignores_agent_events() -> None:
    child_id = uuid.uuid4()
    db = SessionLocal()
    try:
        for _ in range(4):
            record_agent_event(
                db,
                child_id=child_id,
                session_id=uuid.uuid4(),
                activity_run_id=uuid.uuid4(),
                activity="which_word",
                activity_version="1.0.0",
                event_type="response",
                payload={"target": "pal", "selected": "pal"},
                model="test-model",
                prompt_version="v1",
            )
        db.commit()
        assert recompute_scores(db, child_id) == []

        db.add(
            make_event(child_id, "which_word", "response", {"target": "pal", "selected": "pal"})
        )
        db.commit()
        scores = recompute_scores(db, child_id)
        assert [s.dimension for s in scores] == ["speech_perception"]
        db.rollback()
    finally:
        db.close()
        _cleanup(child_id)
