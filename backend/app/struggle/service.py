"""Struggle signals, in two tiers (decision log 2026-10-05). All thresholds are [DP]
placeholders until the pilot.

Tier 1, in the moment: the same activity quit or retried 3+ times in one session. The
app and tutor ease off that activity for the rest of the session (rule #5: quits are
comfort signals, so the response is to adapt, never to count a failure).

Tier 2, over time: 3+ struggle sessions in 7 days, where a struggle session is one with a
tier-1 activity or a low mood at the end. Opens a safety flag for the owner's team to
review (rule #8); nothing is sent to anyone automatically.

Learning-struggle notices go to the guardian only after the app has tried other
approaches first: the same activity hit tier 1 in two sessions on different days.
"""

import uuid
from collections import Counter
from datetime import datetime, timedelta
from typing import Final

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ActivityRun, ChildSession, GuardianNotice, SafetyFlag, SignalEvent
from app.schemas.practice_games import PRACTICE_GAMES

TIER1_COUNT: Final = 3
TIER2_SESSIONS: Final = 3
TIER2_WINDOW: Final = timedelta(days=7)
LOW_MOOD_AFTER: Final = -1
NOTICE_WINDOW: Final = timedelta(days=14)
TIER2_RULE: Final = "persistent_struggle"

# oops_try_again is built around retrying after a setback; a retry there is the
# persistence the game is measuring, not a struggle signal. Its quits still count.
RETRY_IS_THE_TASK: Final = frozenset({"oops_try_again"})

# Activity -> the skill area a guardian notice talks about (skill words, rule #1).
NOTICE_AREAS: Final[dict[str, str]] = {
    "stars_not_clouds": "impulse_control",
    "watch_the_pond": "sustained_attention",
    "copy_the_pattern": "working_memory",
    "follow_instructions": "working_memory",
    "story_and_questions": "auditory_comprehension",
    "read_and_answer": "reading_comprehension",
    "which_word": "speech_perception",
    "how_does_she_feel": "emotion_recognition",
    "what_would_you_do": "social_problem_solving",
    "oops_try_again": "self_confidence",
    "level_choice": "self_confidence",
    "about_me": "self_confidence",
}


def tier1_activities(db: Session, session_id: uuid.UUID) -> list[str]:
    """Activities to ease off for the rest of this session."""
    quits = db.scalars(
        select(ActivityRun.activity).where(
            ActivityRun.session_id == session_id,
            ActivityRun.status == "quit",
            ActivityRun.activity.not_in(PRACTICE_GAMES),
        )
    ).all()
    retries = db.scalars(
        select(SignalEvent.activity).where(
            SignalEvent.session_id == session_id,
            SignalEvent.event_type == "retry",
            SignalEvent.source == "game",
        )
    ).all()
    counts = Counter(quits) + Counter(a for a in retries if a not in RETRY_IS_THE_TASK)
    return sorted(activity for activity, n in counts.items() if n >= TIER1_COUNT)


def _recent_sessions(db: Session, child_id: uuid.UUID, since: datetime) -> list[ChildSession]:
    return list(
        db.scalars(
            select(ChildSession)
            .where(ChildSession.child_id == child_id, ChildSession.started_at >= since)
            .order_by(ChildSession.started_at)
        ).all()
    )


def check_persistent_struggle(db: Session, child_id: uuid.UUID, now: datetime) -> SafetyFlag | None:
    """Tier 2. Opens (and returns) a flag, at most one open per child. Does not commit."""
    struggle = []
    for s in _recent_sessions(db, child_id, now - TIER2_WINDOW):
        eased = tier1_activities(db, s.id)
        low_mood = s.mood_after is not None and s.mood_after <= LOW_MOOD_AFTER
        if eased or low_mood:
            struggle.append({"session_id": str(s.id), "activities": eased, "low_mood": low_mood})
    if len(struggle) < TIER2_SESSIONS:
        return None
    already_open = db.scalar(
        select(SafetyFlag.id).where(
            SafetyFlag.child_id == child_id,
            SafetyFlag.rule == TIER2_RULE,
            SafetyFlag.status == "open",
        )
    )
    if already_open is not None:
        return None
    flag = SafetyFlag(
        child_id=child_id,
        rule=TIER2_RULE,
        evidence={"window_days": TIER2_WINDOW.days, "sessions": struggle},
    )
    db.add(flag)
    return flag


def guardian_notices_due(db: Session, child_id: uuid.UUID, now: datetime) -> list[GuardianNotice]:
    """Learning-struggle notices to create now. Does not commit."""
    days_by_activity: dict[str, set] = {}
    for s in _recent_sessions(db, child_id, now - NOTICE_WINDOW):
        for activity in tier1_activities(db, s.id):
            days_by_activity.setdefault(activity, set()).add(s.started_at.date())

    recent_notices = set(
        db.scalars(
            select(GuardianNotice.activity).where(
                GuardianNotice.child_id == child_id,
                GuardianNotice.created_at >= now - NOTICE_WINDOW,
            )
        ).all()
    )
    notices = []
    for activity, days in sorted(days_by_activity.items()):
        # Two different days: the app eased off the first time and it was still hard.
        if len(days) < 2 or activity in recent_notices or activity not in NOTICE_AREAS:
            continue
        notice = GuardianNotice(
            child_id=child_id,
            kind="learning_struggle",
            activity=activity,
            area=NOTICE_AREAS[activity],
        )
        db.add(notice)
        notices.append(notice)
    return notices
