from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.plan_engine.service import serialize_plan
from app.schemas.profile import SkillScoreOut
from app.schemas.scoring import RecomputeResult
from app.scoring import pipeline

router = APIRouter(tags=["scoring"])


@router.post("/children/{child_id}/score", response_model=RecomputeResult)
def recompute_and_replan(
    child_id: UUID, is_baseline: bool = False, db: Session = Depends(get_db)
) -> RecomputeResult:
    new_scores, plan = pipeline.recompute_and_replan(db, child_id, is_baseline=is_baseline)
    db.refresh(plan)
    return RecomputeResult(
        scores=[SkillScoreOut.model_validate(score) for score in new_scores],
        plan=serialize_plan(db, plan),
    )
