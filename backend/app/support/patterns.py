"""App-detected comfort patterns (decision log 2026-10-19: sensory_need can fire from "an
app-detected comfort pattern confirmed by a human").

The detector only ever opens a `pending_review` support signal with origin `app_pattern`.
It never confirms one and never changes a plan: a human reviews it via
PATCH /support-signals/{id} (rule #8). Choosing quieter settings is adaptive
self-management, never a low score (rule #5); this only surfaces a pattern descriptively.

Every threshold is a [DP] placeholder. There is no baseline yet for how often typical
children toggle comfort settings out of novelty, so the first session (the day-1 setup,
when novelty is highest) is excluded and the bar is set deliberately high.
"""

import uuid
from typing import Any, Final

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Child, SignalEvent, SupportSignal
from app.support.service import create_signal

RULE: Final = "frequent_comfort_reduction_v1"
# [DP] At least this many comfort reductions ...
MIN_REDUCTIONS: Final = 6
# [DP] ... spread over at least this many sessions (after the first one).
MIN_SESSIONS: Final = 3
# Values that turn a sound/animation setting down. calm_mode is the one setting where "on"
# is the reduction.
REDUCING_VALUES: Final = frozenset({"low", "off", "down", "quiet"})
COMFORT_SETTINGS: Final = frozenset({"calm_mode", "sound", "volume", "animation", "music"})


def is_comfort_reduction(event: SignalEvent) -> bool:
    setting = event.payload.get("setting")
    value = event.payload.get("value")
    if setting not in COMFORT_SETTINGS:
        return False
    if setting == "calm_mode":
        return value == "on"
    return value in REDUCING_VALUES


def detect_comfort_patterns(db: Session, child_id: uuid.UUID) -> list[SupportSignal]:
    """Opens at most one pending app_pattern sensory_need signal. Idempotent: nothing new
    while one is pending or confirmed; after a human dismissed one, it reopens only once
    the pattern has grown by another MIN_REDUCTIONS since that dismissal."""
    if db.get(Child, child_id) is None:
        return []

    events = db.scalars(
        select(SignalEvent)
        .where(
            SignalEvent.child_id == child_id,
            SignalEvent.activity == "sensory_setup",
            SignalEvent.event_type == "setting_changed",
            SignalEvent.source == "game",
        )
        .order_by(SignalEvent.ts_client)
    ).all()
    if not events:
        return []

    first_session = events[0].session_id
    reductions = [e for e in events if e.session_id != first_session and is_comfort_reduction(e)]
    sessions = {e.session_id for e in reductions}
    if len(reductions) < MIN_REDUCTIONS or len(sessions) < MIN_SESSIONS:
        return []

    existing = db.scalars(
        select(SupportSignal).where(
            SupportSignal.child_id == child_id,
            SupportSignal.kind == "sensory_need",
            SupportSignal.origin == "app_pattern",
        )
    ).all()
    if any(s.status in ("pending_review", "confirmed") for s in existing):
        return []
    dismissed_counts = [
        int(s.evidence.get("n_reductions", 0)) for s in existing if s.status == "dismissed"
    ]
    if dismissed_counts and len(reductions) < max(dismissed_counts) + MIN_REDUCTIONS:
        return []

    by_setting: dict[str, int] = {}
    for event in reductions:
        setting = str(event.payload["setting"])
        by_setting[setting] = by_setting.get(setting, 0) + 1
    evidence: dict[str, Any] = {
        "rule": RULE,
        "event_ids": [str(e.event_id) for e in reductions],
        "n_reductions": len(reductions),
        "n_sessions": len(sessions),
        "by_setting": by_setting,
        "thresholds": {"min_reductions": MIN_REDUCTIONS, "min_sessions": MIN_SESSIONS},
        # Descriptive, for the reviewer - never a label.
        "summary": f"turned comfort settings down {len(reductions)} times "
        f"across {len(sessions)} sessions",
    }
    return [
        create_signal(db, child_id, kind="sensory_need", origin="app_pattern", evidence=evidence)
    ]
