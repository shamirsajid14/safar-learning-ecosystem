from uuid import UUID

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.auth.access import Access, Principal, authorize_child
from app.auth.deps import current_principal
from app.config import settings
from app.db import get_db
from app.plan_engine.service import serialize_plan
from app.schemas.profile import SkillScoreOut
from app.schemas.scoring import RecomputeResult
from app.scoring import pipeline

router = APIRouter(tags=["scoring"])


# Internal/dev: recompute normally happens on its own (day 7, the re-check scheduler).
@router.post(
    "/children/{child_id}/score",
    response_model=RecomputeResult,
)
def recompute_and_replan(
    child_id: UUID,
    request: Request,
    is_baseline: bool = False,
    principal: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
) -> RecomputeResult:
    # Deny all roles for manual resets outside development so the refusal is audited too.
    roles = () if is_baseline and not settings.is_development else ("admin", "system")
    authorize_child(db, principal, child_id, Access.CLINICAL, request, roles=roles)
    new_scores, plan = pipeline.recompute_and_replan(db, child_id, is_baseline=is_baseline)
    db.refresh(plan)
    return RecomputeResult(
        scores=[SkillScoreOut.model_validate(score) for score in new_scores],
        plan=serialize_plan(db, plan),
    )
