"""Build the guardian breakdown from the scheduled baseline evidence."""

from collections import defaultdict
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.catalog import get_manifest
from app.models import ActivityRun, Consent, MediaObject, SignalEvent, SkillScore
from app.schemas.today import (
    Week1ActivityResultOut,
    Week1ActivityResultStatus,
    Week1ResultsOut,
    Week1SkillResultOut,
)
from app.scoring.about_me import ITEM_KEYS
from app.scoring.what_would_you_do import SCENE_RUBRIC
from app.week1.evidence import baseline_events, baseline_runs
from app.week1.schedule import SCHEDULE

ENGLISH_BUNDLED_LISTENING = {"story_and_questions", "follow_instructions"}
RECORDING_ACTIVITIES = {"speak_this_line", "name_the_picture", "retell_the_story"}
REVIEWED_ITEM_KEYS = {"what_would_you_do": SCENE_RUBRIC, "about_me": ITEM_KEYS}


def _event_ids(evidence: dict) -> set[str]:
    ids = set(evidence.get("event_ids", []))
    for part in evidence.get("components", []):
        ids.update(_event_ids(part.get("evidence", {})))
    return ids


def _activity_result(
    db: Session,
    child_id: UUID,
    run: ActivityRun,
    day: int,
    events: list[SignalEvent],
    recordings: int,
) -> Week1ActivityResultOut:
    activity = run.activity
    responses = sum(event.event_type == "response" for event in events)
    status: Week1ActivityResultStatus = "responses_saved"
    if activity in RECORDING_ACTIVITIES:
        consent = db.scalar(
            select(Consent.audio)
            .where(
                Consent.child_id == child_id,
                Consent.granted_at <= run.started_at,
                or_(Consent.revoked_at.is_(None), Consent.revoked_at > run.started_at),
            )
            .order_by(Consent.granted_at.desc())
            .limit(1)
        )
        if recordings:
            status = "recorded"
        elif consent is not True:
            status = "recording_declined"
        elif run.status == "skipped":
            status = "skipped"
        else:
            status = "no_recording"
    elif run.status == "skipped":
        status = "skipped"
    elif run.status == "quit":
        status = "stopped"
    elif activity == "sensory_setup":
        status = "comfort"
    elif activity in REVIEWED_ITEM_KEYS and not REVIEWED_ITEM_KEYS[activity]:
        status = "unscored"
    elif activity == "read_and_answer":
        probe = [event for event in events if event.payload.get("phase") == "decoding_probe"]
        if probe and not any(
            event.payload.get("level") in ("sentence", "story") for event in probe
        ):
            status = "reading_gate"
        elif not any(event.payload.get("phase") == "passage" for event in events):
            status = "insufficient"
    elif not any(event.event_type in ("response", "retry", "tap") for event in events):
        status = "insufficient"

    prompt_locale = None
    if activity in ENGLISH_BUNDLED_LISTENING:
        prompt_locale = "en"
    elif activity == "which_word":
        if run.content_version is None:
            # Legacy runs used the original English recording set.
            prompt_locale = "en"
        else:
            manifest = get_manifest(activity, run.content_version, db=db)
            locale = manifest.timing.get("prompt_locale") if manifest is not None else None
            if isinstance(locale, str):
                prompt_locale = locale

    return Week1ActivityResultOut(
        day_index=day,
        activity=activity,
        status=status,
        responses=responses,
        recordings=recordings,
        rejected_events=run.week1_rejected_events,
        prompt_locale=prompt_locale,
    )


def week1_results(db: Session, child_id: UUID) -> Week1ResultsOut:
    runs = baseline_runs(db, child_id)
    by_slot = {(run.day_index, run.activity): run for run in runs}
    by_run: dict[UUID, list[SignalEvent]] = defaultdict(list)
    for event in db.scalars(baseline_events(child_id, [run.id for run in runs])):
        by_run[event.activity_run_id].append(event)

    recording_run_ids = [run.id for run in runs if run.activity in RECORDING_ACTIVITIES]
    recordings = dict(
        db.execute(
            select(MediaObject.activity_run_id, func.count(MediaObject.id))
            .join(ActivityRun, ActivityRun.id == MediaObject.activity_run_id)
            .where(
                MediaObject.activity_run_id.in_(recording_run_ids),
                MediaObject.child_id == child_id,
                MediaObject.kind == "audio",
                MediaObject.status == "attached",
                MediaObject.attached_at <= ActivityRun.ended_at,
            )
            .group_by(MediaObject.activity_run_id)
        ).all()
    )

    activities = []
    for day, keys in SCHEDULE.items():
        for activity in keys:
            run = by_slot.get((day, activity))
            activities.append(
                _activity_result(db, child_id, run, day, by_run[run.id], recordings.get(run.id, 0))
                if run is not None
                else Week1ActivityResultOut(day_index=day, activity=activity, status="missing")
            )

    skills: dict[str, Week1SkillResultOut] = {}
    for score in db.scalars(
        select(SkillScore)
        .where(SkillScore.child_id == child_id, SkillScore.is_baseline.is_(True))
        .order_by(SkillScore.computed_at.desc(), SkillScore.id.desc())
    ):
        if score.dimension not in skills:
            skills[score.dimension] = Week1SkillResultOut(
                dimension=score.dimension,
                score=score.score,
                confidence=score.confidence,
                evidence_count=len(_event_ids(score.evidence)),
            )
    return Week1ResultsOut(activities=activities, skills=list(skills.values()))
