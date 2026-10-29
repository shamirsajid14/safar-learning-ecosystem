from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.access import Access, Principal, authorize_child
from app.auth.deps import child_access, require_roles
from app.config import settings
from app.db import get_db
from app.models import TutorTurn
from app.schemas.tutor import TutorMessageIn, TutorMessageOut, TutorTurnOut
from app.tutor.llm import LLMClient, LLMError, get_llm_client
from app.tutor.service import ConversationMismatch, tutor_reply
from app.week1.gate import is_week1_complete

router = APIRouter(tags=["tutor"])


def llm_client() -> LLMClient:
    try:
        return get_llm_client()
    except LLMError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


def require_tutor_enabled() -> None:
    if not settings.tutor_enabled:
        raise HTTPException(status_code=404, detail="the tutor is not enabled")


@router.post(
    "/children/{child_id}/tutor/messages",
    response_model=TutorMessageOut,
    dependencies=[Depends(require_tutor_enabled), Depends(child_access(Access.PLAY))],
)
def send_message(
    child_id: UUID,
    body: TutorMessageIn,
    db: Session = Depends(get_db),
    client: LLMClient = Depends(llm_client),
) -> TutorMessageOut:
    # Week 1 stays scripted and agent-free so every baseline is measured the same way.
    if not is_week1_complete(db, child_id):
        raise HTTPException(status_code=409, detail="the tutor opens after week 1")
    try:
        reply = tutor_reply(db, client, child_id, body.text, body.conversation_id)
    except ConversationMismatch as exc:
        raise HTTPException(status_code=404, detail="conversation not found") from exc
    return TutorMessageOut(
        conversation_id=reply.conversation_id,
        reply=reply.text,
        language=reply.language,
        ended=reply.ended,
    )


@router.get(
    "/tutor/conversations/{conversation_id}",
    response_model=list[TutorTurnOut],
)
def read_conversation(
    conversation_id: UUID,
    request: Request,
    # Admin team only: a transcript can hold a disclosure about someone at home.
    principal: Principal = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> list[TutorTurnOut]:
    turns = db.scalars(
        select(TutorTurn)
        .where(TutorTurn.conversation_id == conversation_id)
        .order_by(TutorTurn.created_at)
    ).all()
    if not turns:
        raise HTTPException(status_code=404, detail="conversation not found")
    authorize_child(db, principal, turns[0].child_id, Access.VIEW, request)  # audit log
    return [TutorTurnOut.model_validate(t) for t in turns]
