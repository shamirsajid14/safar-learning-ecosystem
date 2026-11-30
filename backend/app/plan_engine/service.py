import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Plan, PlanModule, SkillScore, SupportSignal
from app.plan_engine.engine import build_plan
from app.plan_engine.rules import Profile
from app.schemas.plans import PlanModuleOut, PlanOut

# Enough to absorb a genuine race (two requests for the same child at once) without
# masking a real bug as an infinite retry loop.
MAX_PLAN_WRITE_ATTEMPTS = 3


def current_plan(db: Session, child_id: uuid.UUID) -> Plan | None:
    return db.scalar(
        select(Plan)
        .where(Plan.child_id == child_id, Plan.status == "active")
        .order_by(Plan.version.desc())
        .limit(1)
    )


def replace_active_plan(
    db: Session,
    child_id: uuid.UUID,
    modules: dict[str, float],
    rationale: dict[str, Any],
    created_by: str,
) -> Plan:
    for _attempt in range(MAX_PLAN_WRITE_ATTEMPTS):
        existing = current_plan(db, child_id)
        next_version = existing.version + 1 if existing else 1
        if existing is not None:
            existing.status = "superseded"

        new_plan = Plan(
            child_id=child_id,
            version=next_version,
            status="active",
            rationale=rationale,
            created_by=created_by,
        )
        db.add(new_plan)
        try:
            db.flush()
        except IntegrityError:
            # Lost a race with a concurrent plan write for this child (the DB's
            # one-active-plan-per-child constraint caught it) — retry against whatever
            # is active now, rather than surface a raw 500.
            db.rollback()
            continue

        for module, weight in modules.items():
            db.add(PlanModule(plan_id=new_plan.id, module=module, weight=weight))
        db.flush()
        return new_plan

    raise RuntimeError(
        f"Could not write a plan for child {child_id} after "
        f"{MAX_PLAN_WRITE_ATTEMPTS} attempts due to concurrent updates"
    )


def regenerate_plan(db: Session, child_id: uuid.UUID) -> Plan:
    scores = db.scalars(
        select(SkillScore)
        .distinct(SkillScore.dimension)
        .where(SkillScore.child_id == child_id)
        .order_by(SkillScore.dimension, SkillScore.computed_at.desc())
    ).all()
    profile = Profile.from_scores(list(scores), confirmed_signals=confirmed_signals(db, child_id))
    result = build_plan(profile)
    rationale: dict[str, Any] = {"rules_fired": result.rules_fired}
    if profile.confirmed_signals:
        rationale["support_signals"] = profile.confirmed_signals
    return replace_active_plan(
        db,
        child_id,
        modules=result.modules,
        rationale=rationale,
        created_by="engine",
    )


def confirmed_signals(db: Session, child_id: uuid.UUID) -> dict[str, list[str]]:
    """kind -> ids of this child's confirmed support signals (oldest first)."""
    rows = db.scalars(
        select(SupportSignal)
        .where(SupportSignal.child_id == child_id, SupportSignal.status == "confirmed")
        .order_by(SupportSignal.created_at)
    ).all()
    by_kind: dict[str, list[str]] = {}
    for row in rows:
        by_kind.setdefault(row.kind, []).append(str(row.id))
    return by_kind


def modules_for_plan(db: Session, plan: Plan) -> dict[str, float]:
    rows = db.scalars(select(PlanModule).where(PlanModule.plan_id == plan.id)).all()
    return {row.module: row.weight for row in rows}


def serialize_plan(db: Session, plan: Plan) -> PlanOut:
    modules = modules_for_plan(db, plan)
    return PlanOut(
        id=plan.id,
        child_id=plan.child_id,
        version=plan.version,
        status=plan.status,
        rationale=plan.rationale,
        created_by=plan.created_by,
        created_at=plan.created_at,
        modules=[PlanModuleOut(module=m, weight=w) for m, w in modules.items()],
    )
