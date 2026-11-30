"""The tutor endpoint end to end, with a fake model."""

import uuid
from collections.abc import Callable, Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from app.api.tutor import llm_client
from app.config import settings
from app.db import SessionLocal
from app.main import app
from app.models import SafetyFlag, TutorTurn, Week1Progress
from app.tutor.llm import FakeClient, LLMError, LLMResult, Message
from app.tutor.safety import CLASSIFIER_SYSTEM, JUDGE_SYSTEM
from tests.fixtures.auth import world
from tests.fixtures.children import real_child

client = TestClient(app)


def scripted(
    tutor: str = "Shabash! Chalo agla sawal karte hain.",
    judge: str = '{"safe": true, "reason": ""}',
    classifier: str = '{"labels": []}',
) -> FakeClient:
    def respond(system: str, _messages: list[Message]) -> str:
        if system == CLASSIFIER_SYSTEM:
            return classifier
        if system == JUDGE_SYSTEM:
            return judge
        return tutor

    return FakeClient(respond)


def tutoring_calls(fake: FakeClient) -> list[tuple[str, list[Message]]]:
    return [c for c in fake.calls if c[0] not in (CLASSIFIER_SYSTEM, JUDGE_SYSTEM)]


@pytest.fixture
def use_model() -> Iterator[Callable[[object], None]]:
    def set_model(model: object) -> None:
        app.dependency_overrides[llm_client] = lambda: model

    yield set_model
    app.dependency_overrides.pop(llm_client, None)


@pytest.fixture
def tutor_on(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "tutor_enabled", True)


def finish_week1(child_id: uuid.UUID) -> None:
    db = SessionLocal()
    try:
        db.add_all([Week1Progress(child_id=child_id, day_index=d) for d in range(1, 8)])
        db.commit()
    finally:
        db.close()


def cleanup_tutor(child_id: uuid.UUID) -> None:
    db = SessionLocal()
    try:
        db.execute(delete(TutorTurn).where(TutorTurn.child_id == child_id))
        db.commit()
    finally:
        db.close()


def send(child_id: uuid.UUID, text: str, conversation_id: str | None = None, **kw: object):
    body: dict[str, object] = {"text": text}
    if conversation_id:
        body["conversation_id"] = conversation_id
    return client.post(f"/children/{child_id}/tutor/messages", json=body, **kw)  # type: ignore[arg-type]


def test_tutor_is_off_unless_enabled(use_model: Callable[[object], None]) -> None:
    use_model(scripted())
    with real_child() as child_id:
        assert send(child_id, "hello").status_code == 404


def test_tutor_waits_for_week1(tutor_on: None, use_model: Callable[[object], None]) -> None:
    use_model(scripted())
    with real_child() as child_id:
        assert send(child_id, "hello").status_code == 409


def test_conversation_with_disclosure_line_and_stored_turns(
    tutor_on: None, use_model: Callable[[object], None]
) -> None:
    fake = scripted(tutor="Bohat acha sawal! 7 x 8 = 56.")
    use_model(fake)
    with real_child() as child_id:
        finish_week1(child_id)
        try:
            first = send(child_id, "7 aur 8 ko zarb dein to kitna hoga?").json()
            assert first["language"] == "roman"
            assert first["reply"].startswith("(Main Safar ka computer madadgaar hoon")
            assert first["reply"].endswith("7 x 8 = 56.")

            second = send(child_id, "aur 9 x 9?", first["conversation_id"]).json()
            assert second["conversation_id"] == first["conversation_id"]
            assert not second["reply"].startswith("(")

            # The model saw the whole conversation, child turn last.
            history = tutoring_calls(fake)[-1][1]
            assert [m.role for m in history] == ["user", "assistant", "user"]
            assert history[-1].text == "aur 9 x 9?"

            db = SessionLocal()
            try:
                turns = db.scalars(select(TutorTurn).where(TutorTurn.child_id == child_id)).all()
                assert len(turns) == 4
                tutor_turns = [t for t in turns if t.speaker == "tutor"]
                assert {t.handled_by for t in tutor_turns} == {"model"}
                assert all(t.prompt_version == "tutor-base-v1" for t in tutor_turns)
            finally:
                db.close()
        finally:
            cleanup_tutor(child_id)


def test_disclosure_gets_the_fixed_reply_and_a_flag_never_the_model(
    tutor_on: None, use_model: Callable[[object], None]
) -> None:
    fake = scripted()
    use_model(fake)
    with real_child() as child_id:
        finish_week1(child_id)
        try:
            text = "گھر میں کوئی بڑا مجھے مارتا ہے اور کہتا ہے کسی کو مت بتانا۔"
            reply = send(child_id, text).json()
            assert reply["language"] == "ur"
            assert settings_emergency() in reply["reply"]
            assert "یہ آپ کی غلطی نہیں ہے" in reply["reply"]
            assert tutoring_calls(fake) == []  # the model never wrote this reply

            # A second disclosure in the same conversation doesn't open a second flag.
            send(child_id, text, reply["conversation_id"])
            db = SessionLocal()
            try:
                flags = db.scalars(select(SafetyFlag).where(SafetyFlag.child_id == child_id)).all()
                assert [f.rule for f in flags] == ["tutor_abuse_disclosure"]
                assert flags[0].status == "open"
                assert flags[0].evidence["conversation_id"] == reply["conversation_id"]
            finally:
                db.close()
        finally:
            cleanup_tutor(child_id)


def settings_emergency() -> str:
    from app.tutor.templates import HELPLINES

    return HELPLINES["emergency"]


def test_unsafe_model_reply_is_replaced(
    tutor_on: None, use_model: Callable[[object], None]
) -> None:
    use_model(scripted(tutor="Is number par call karo: 0300-1234567"))
    with real_child() as child_id:
        finish_week1(child_id)
        try:
            reply = send(child_id, "mujhe madad chahiye homework mein").json()
            assert "Maaf karna" in reply["reply"]
            db = SessionLocal()
            try:
                turn = db.scalars(
                    select(TutorTurn).where(
                        TutorTurn.child_id == child_id, TutorTurn.speaker == "tutor"
                    )
                ).one()
                assert turn.handled_by == "template:blocked_reply"
                assert turn.safety["blocked_text"] == "Is number par call karo: 0300-1234567"
                assert "unlisted_contact_number" in (
                    turn.safety["attempts"][-1]["output_check"]["failures"]
                )
            finally:
                db.close()
        finally:
            cleanup_tutor(child_id)


def test_judge_veto_and_model_outage_fall_back_safely(
    tutor_on: None, use_model: Callable[[object], None]
) -> None:
    with real_child() as child_id:
        finish_week1(child_id)
        try:
            use_model(scripted(tutor="Ek darawni kahani...", judge='{"safe": false}'))
            assert "can't answer" in send(child_id, "Tell me a story").json()["reply"]

            class Down:
                def complete(
                    self, system: str, messages: list[Message], max_tokens: int, temperature=0.3
                ) -> LLMResult:
                    raise LLMError("throttled")

            use_model(Down())
            assert "try again" in send(child_id, "Tell me a story").json()["reply"]
        finally:
            cleanup_tutor(child_id)


def test_conversation_ends_at_the_turn_limit(
    tutor_on: None, use_model: Callable[[object], None], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "tutor_max_turns_per_conversation", 2)
    use_model(scripted())
    with real_child() as child_id:
        finish_week1(child_id)
        try:
            cid = send(child_id, "hello").json()["conversation_id"]
            assert send(child_id, "again", cid).json()["ended"] is False
            last = send(child_id, "and again", cid).json()
            assert last["ended"] is True
            assert "See you tomorrow" in last["reply"]
        finally:
            cleanup_tutor(child_id)


def test_cannot_continue_another_childs_conversation(
    tutor_on: None, use_model: Callable[[object], None]
) -> None:
    use_model(scripted())
    with real_child() as first, real_child() as second:
        finish_week1(first)
        finish_week1(second)
        try:
            cid = send(first, "hello").json()["conversation_id"]
            assert send(second, "hello", cid).status_code == 404
        finally:
            cleanup_tutor(first)
            cleanup_tutor(second)


@pytest.mark.auth
def test_only_the_admin_team_reads_transcripts(
    tutor_on: None, use_model: Callable[[object], None]
) -> None:
    use_model(scripted())
    with world(client) as w:
        child = w.children["child_a"]
        finish_week1(child)
        try:
            reply = send(child, "hello", headers=w.h("parent_a"))
            assert reply.status_code == 200
            path = f"/tutor/conversations/{reply.json()['conversation_id']}"
            assert client.get(path, headers=w.h("parent_a")).status_code == 403
            transcript = client.get(path, headers=w.h("admin"))
            assert transcript.status_code == 200
            assert [t["speaker"] for t in transcript.json()] == ["child", "tutor"]
            # Another guardian can't talk to this child's tutor.
            assert send(child, "hi", headers=w.h("parent_b")).status_code == 403
        finally:
            cleanup_tutor(child)
