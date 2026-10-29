from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.deps import require_roles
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
    dependencies=[Depends(require_roles("admin"))],
)
def recompute_and_replan(
    child_id: UUID, is_baseline: bool = False, db: Session = Depends(get_db)
) -> RecomputeResult:
    new_scores, plan = pipeline.recompute_and_replan(db, child_id, is_baseline=is_baseline)
    db.refresh(plan)
    return RecomputeResult(
        scores=[SkillScoreOut.model_validate(score) for score in new_scores],
        plan=serialize_plan(db, plan),
    )
