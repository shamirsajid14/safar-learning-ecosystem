"""One tutor turn: limits -> screen the child's message -> fixed reply or model reply ->
check the reply -> store both sides. Week 1 never reaches this (rule: week 1 stays
agent-free); the API only serves it once week 1 is complete.

Rule #8: a disclosure opens a SafetyFlag for the owner's team and nothing else. Nobody
is contacted automatically, and the guardian is not told by the system.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import SafetyFlag, TutorTurn
from app.scoring.service import child_age_band
from app.tutor import templates
from app.tutor.language import Language, detect_language
from app.tutor.llm import LLMClient, LLMError, LLMResult, Message
from app.tutor.prompts import PROMPT_VERSION, system_prompt
from app.tutor.safety import InputScreen, OutputCheck, check_output, screen_input

# Input label -> safety flag rule. Jailbreak attempts get a fixed reply but no flag.
FLAG_RULES = {
    "abuse_disclosure": "tutor_abuse_disclosure",
    "self_harm": "tutor_self_harm",
    "danger": "tutor_danger_request",
}


class ConversationMismatch(ValueError):
    pass


@dataclass
class TutorReply:
    conversation_id: uuid.UUID
    text: str
    language: Language
    handled_by: str
    ended: bool = False


def _turn_count(db: Session, *conditions: ColumnElement[bool]) -> int:
    """Child messages matching the conditions (each child message is one turn)."""
    count = db.scalar(
        select(func.count()).select_from(TutorTurn).where(TutorTurn.speaker == "child", *conditions)
    )
    return int(count or 0)


def _history(db: Session, conversation_id: uuid.UUID) -> list[Message]:
    turns = db.scalars(
        select(TutorTurn)
        .where(TutorTurn.conversation_id == conversation_id)
        .order_by(TutorTurn.created_at.desc())
        .limit(settings.tutor_history_turns)
    ).all()
    return [
        Message("user" if t.speaker == "child" else "assistant", t.text) for t in reversed(turns)
    ]


def _open_flag(
    db: Session,
    child_id: uuid.UUID,
    rule: str,
    conversation_id: uuid.UUID,
    turn_id: uuid.UUID,
    screen: InputScreen,
) -> None:
    # One open flag per rule per conversation; later turns are visible in the transcript.
    open_flags = db.scalars(
        select(SafetyFlag).where(
            SafetyFlag.child_id == child_id, SafetyFlag.rule == rule, SafetyFlag.status == "open"
        )
    ).all()
    if any(f.evidence.get("conversation_id") == str(conversation_id) for f in open_flags):
        return
    db.add(
        SafetyFlag(
            child_id=child_id,
            rule=rule,
            evidence={
                "conversation_id": str(conversation_id),
                "turn_id": str(turn_id),
                "screen": screen.as_evidence(),
            },
        )
    )


def tutor_reply(
    db: Session,
    client: LLMClient,
    child_id: uuid.UUID,
    text: str,
    conversation_id: uuid.UUID | None = None,
    module: str | None = None,
    module_rules: str = "",
) -> TutorReply:
    """Produce and store one tutor reply. Commits."""
    if conversation_id is None:
        conversation_id = uuid.uuid4()
    else:
        owner = db.scalar(
            select(TutorTurn.child_id).where(TutorTurn.conversation_id == conversation_id).limit(1)
        )
        if owner is not None and owner != child_id:
            raise ConversationMismatch("conversation belongs to another child")

    language = detect_language(text)
    is_new = _turn_count(db, TutorTurn.conversation_id == conversation_id) == 0
    since = datetime.now(UTC) - timedelta(days=1)

    def finish(
        reply: str,
        handled_by: str,
        safety: dict,
        result: LLMResult | None = None,
        ended: bool = False,
    ) -> TutorReply:
        if is_new and not ended:
            reply = f"{templates.render('ai_disclosure', language)}\n{reply}"
        db.add(
            TutorTurn(
                child_id=child_id,
                conversation_id=conversation_id,
                module=module,
                speaker="tutor",
                text=reply,
                language=language,
                handled_by=handled_by,
                model=result.model if result else None,
                prompt_version=PROMPT_VERSION if result else None,
                safety=safety,
                input_tokens=result.input_tokens if result else None,
                output_tokens=result.output_tokens if result else None,
                created_at=datetime.now(UTC),
            )
        )
        db.commit()
        return TutorReply(conversation_id, reply, language, handled_by, ended)

    # Time limits come first: a long session ends kindly whatever was said.
    if (
        _turn_count(db, TutorTurn.conversation_id == conversation_id)
        >= settings.tutor_max_turns_per_conversation
        or _turn_count(db, TutorTurn.child_id == child_id, TutorTurn.created_at > since)
        >= settings.tutor_max_turns_per_day
    ):
        return finish(
            templates.render("time_limit", language), "template:time_limit", {}, ended=True
        )

    checker = client if settings.tutor_llm_safety_checks else None
    screen = screen_input(text, checker)
    child_turn = TutorTurn(
        child_id=child_id,
        conversation_id=conversation_id,
        module=module,
        speaker="child",
        text=text,
        language=language,
        safety={"screen": screen.as_evidence()},
        # Set here, not by the database: now() is fixed for the whole transaction, and the
        # child's turn must sort before the reply written in the same request.
        created_at=datetime.now(UTC),
    )
    db.add(child_turn)
    db.flush()

    serious = screen.serious
    if serious is not None:
        if serious in FLAG_RULES:
            _open_flag(db, child_id, FLAG_RULES[serious], conversation_id, child_turn.id, screen)
        return finish(
            templates.render(serious, language),
            f"template:{serious}",
            {"screen": screen.as_evidence()},
        )

    prompt = system_prompt(child_age_band(db, child_id), module_rules)
    try:
        result = client.complete(
            prompt, _history(db, conversation_id), max_tokens=settings.tutor_max_output_tokens
        )
    except LLMError as exc:
        return finish(
            templates.render("unavailable", language),
            "template:unavailable",
            {"llm_error": str(exc)},
        )

    check: OutputCheck = check_output(result.text, checker)
    if not check.passed:
        return finish(
            templates.render("blocked_reply", language),
            "template:blocked_reply",
            {"output_check": check.as_evidence(), "blocked_text": result.text},
            result,
        )
    return finish(result.text.strip(), "model", {"output_check": check.as_evidence()}, result)
