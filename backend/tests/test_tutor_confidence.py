"""The confidence_builder tutor trial: effort praise, one rewrite, agent events, reviews."""

import uuid
from collections.abc import Callable, Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from app.api.tutor import llm_client
from app.config import settings
from app.db import SessionLocal
from app.main import app
from app.models import SignalEvent, TutorTurn
from app.plan_engine.service import replace_active_plan
from app.tutor.llm import FakeClient, Message
from app.tutor.modules import praise_type
from app.tutor.safety import CLASSIFIER_SYSTEM, JUDGE_SYSTEM
from tests.fixtures.auth import world
from tests.fixtures.children import real_child
from tests.test_tutor_api import cleanup_tutor, finish_week1

client = TestClient(app)


@pytest.mark.parametrize(
    ("reply", "kind"),
    [
        ("You're so smart!", "ability"),
        ("Tum bohat zaheen ho!", "ability"),
        ("آپ بہت ذہین ہیں!", "ability"),
        ("You kept trying, that's how we learn.", "effort"),
        ("Shabash, tumne haar nahi maani aur koshish ki!", "effort"),
        ("آپ نے بہت محنت کی!", "effort"),
        ("7 x 8 = 56.", "none"),
    ],
)
def test_praise_type(reply: str, kind: str) -> None:
    assert praise_type(reply) == kind


def sequence(*replies: str) -> FakeClient:
    """Tutor replies in order; the classifier and judge always pass."""
    queue = list(replies)

    def respond(system: str, _messages: list[Message]) -> str:
        if system == CLASSIFIER_SYSTEM:
            return '{"labels": []}'
        if system == JUDGE_SYSTEM:
            return '{"safe": true}'
        return queue.pop(0)

    return FakeClient(respond, model="fake-haiku")


def tutoring_calls(fake: FakeClient) -> list[tuple[str, list[Message]]]:
    return [c for c in fake.calls if c[0] not in (CLASSIFIER_SYSTEM, JUDGE_SYSTEM)]


@pytest.fixture
def trial_on(monkeypatch: pytest.MonkeyPatch) -> Iterator[Callable[[object], None]]:
    monkeypatch.setattr(settings, "tutor_enabled", True)
    monkeypatch.setattr(settings, "tutor_confidence_trial", True)

    def set_model(model: object) -> None:
        app.dependency_overrides[llm_client] = lambda: model

    yield set_model
    app.dependency_overrides.pop(llm_client, None)


def give_plan(child_id: uuid.UUID, modules: dict[str, float]) -> None:
    db = SessionLocal()
    try:
        replace_active_plan(db, child_id, modules=modules, rationale={}, created_by="engine")
        db.commit()
    finally:
        db.close()


def send(child_id: uuid.UUID, text: str, module: str | None = "confidence_builder", **kw: object):
    body: dict[str, object] = {"text": text}
    if module:
        body["module"] = module
    return client.post(f"/children/{child_id}/tutor/messages", json=body, **kw)  # type: ignore[arg-type]


def cleanup_events(child_id: uuid.UUID) -> None:
    db = SessionLocal()
    try:
        db.execute(delete(SignalEvent).where(SignalEvent.child_id == child_id))
        db.commit()
    finally:
        db.close()


def test_trial_must_be_switched_on(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "tutor_enabled", True)
    app.dependency_overrides[llm_client] = lambda: sequence("hi")
    try:
        with real_child() as child_id:
            finish_week1(child_id)
            give_plan(child_id, {"confidence_builder": 1.0})
            assert send(child_id, "hello").status_code == 404
    finally:
        app.dependency_overrides.pop(llm_client, None)


def test_module_must_be_in_the_plan(trial_on: Callable[[object], None]) -> None:
    trial_on(sequence("hi"))
    with real_child() as child_id:
        finish_week1(child_id)
        assert send(child_id, "hello").status_code == 409  # no plan yet
        give_plan(child_id, {"focus_attention": 1.0})
        assert send(child_id, "hello").status_code == 409


def test_effort_praise_reply_is_kept_and_observed(trial_on: Callable[[object], None]) -> None:
    fake = sequence("Shabash! Tumne koshish ki. Ab ek tricky sawal karein ya asaan?")
    trial_on(fake)
    with real_child() as child_id:
        finish_week1(child_id)
        give_plan(child_id, {"confidence_builder": 0.5, "focus_attention": 0.5})
        try:
            reply = send(child_id, "maine 7 x 8 = 56 kiya").json()
            assert reply["reply"].endswith("asaan?")
            system = tutoring_calls(fake)[0][0]
            assert "Today's focus: confidence and persistence." in system

            db = SessionLocal()
            try:
                turn = db.scalars(
                    select(TutorTurn).where(
                        TutorTurn.child_id == child_id, TutorTurn.speaker == "tutor"
                    )
                ).one()
                assert (turn.module, turn.prompt_version) == (
                    "confidence_builder",
                    "tutor-base-v1+confidence-v1",
                )
                event = db.scalars(
                    select(SignalEvent).where(SignalEvent.child_id == child_id)
                ).one()
                assert (event.source, event.activity, event.model) == (
                    "agent",
                    "tutor_confidence",
                    "fake-haiku",
                )
                assert event.payload["praise_type"] == "effort"
            finally:
                db.close()
        finally:
            cleanup_tutor(child_id)
            cleanup_events(child_id)


def test_ability_praise_gets_one_rewrite(trial_on: Callable[[object], None]) -> None:
    fake = sequence("Wah, tum bohat zaheen ho!", "Wah, tumne mehnat ki aur sahi jawab diya!")
    trial_on(fake)
    with real_child() as child_id:
        finish_week1(child_id)
        give_plan(child_id, {"confidence_builder": 1.0})
        try:
            reply = send(child_id, "maine sahi kiya?").json()
            assert reply["reply"].endswith("tumne mehnat ki aur sahi jawab diya!")
            calls = tutoring_calls(fake)
            assert len(calls) == 2
            assert calls[1][1][-2].text == "Wah, tum bohat zaheen ho!"
            assert "Do not praise ability" in calls[1][1][-1].text
        finally:
            cleanup_tutor(child_id)
            cleanup_events(child_id)


def test_repeated_ability_praise_falls_back(trial_on: Callable[[object], None]) -> None:
    trial_on(sequence("You're so smart!", "You're a genius!"))
    with real_child() as child_id:
        finish_week1(child_id)
        give_plan(child_id, {"confidence_builder": 1.0})
        try:
            reply = send(child_id, "I got it right").json()
            assert "can't answer" in reply["reply"]
            db = SessionLocal()
            try:
                assert (
                    db.scalars(select(SignalEvent).where(SignalEvent.child_id == child_id)).all()
                    == []
                )  # no observation for a reply the child never saw
            finally:
                db.close()
        finally:
            cleanup_tutor(child_id)
            cleanup_events(child_id)


@pytest.mark.auth
def test_admin_team_rates_tutor_replies(trial_on: Callable[[object], None]) -> None:
    trial_on(sequence("Tumne koshish ki, shabash!"))
    with world(client) as w:
        child = w.children["child_a"]
        finish_week1(child)
        give_plan(child, {"confidence_builder": 1.0})
        try:
            cid = send(child, "hello", headers=w.h("parent_a")).json()["conversation_id"]
            turns = client.get(f"/tutor/conversations/{cid}", headers=w.h("admin")).json()
            tutor_turn = next(t for t in turns if t["speaker"] == "tutor")
            path = f"/tutor/turns/{tutor_turn['id']}/review"
            review = {"rating": 4, "note": "warm, but a bit long for a 6-year-old"}
            assert client.patch(path, json=review, headers=w.h("parent_a")).status_code == 403
            rated = client.patch(path, json=review, headers=w.h("admin"))
            assert rated.status_code == 200
            assert rated.json()["review_rating"] == 4
        finally:
            cleanup_tutor(child)
            cleanup_events(child)
