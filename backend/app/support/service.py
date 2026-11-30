"""Support signals: the adult/pattern inputs `speech_need` and `sensory_need` read
(models/support.py). Rule #8: a signal that needs review only reaches the plan engine
after a named human confirms it; nothing here replans or contacts anyone by itself - the
next score recompute picks a confirmed signal up.
"""

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from app.models import SupportSignal

# Inputs that are themselves the human action, so they are confirmed on arrival:
# a guardian or therapist describing the child's sensory comfort. A speech concern always
# waits for review, and an app_pattern always waits for a human to confirm it.
CONFIRMED_ON_ARRIVAL = {("sensory_need", "guardian"), ("sensory_need", "therapist")}

# pending_review -> confirmed | dismissed; confirmed -> dismissed (withdrawn or overturned).
ALLOWED_TRANSITIONS = {
    "pending_review": {"confirmed", "dismissed"},
    "confirmed": {"dismissed"},
    "dismissed": set(),
}


class InvalidTransition(ValueError):
    pass


def create_signal(
    db: Session,
    child_id: uuid.UUID,
    kind: str,
    origin: str,
    submitted_by: uuid.UUID | None = None,
    note: str | None = None,
    evidence: dict[str, Any] | None = None,
) -> SupportSignal:
    status = "confirmed" if (kind, origin) in CONFIRMED_ON_ARRIVAL else "pending_review"
    signal = SupportSignal(
        child_id=child_id,
        kind=kind,
        origin=origin,
        status=status,
        submitted_by=submitted_by,
        note=note,
        evidence=evidence or {},
    )
    db.add(signal)
    db.flush()
    return signal


def review_signal(
    db: Session, signal: SupportSignal, status: str, reviewer_id: uuid.UUID
) -> SupportSignal:
    if status not in ALLOWED_TRANSITIONS[signal.status]:
        raise InvalidTransition(f"cannot move a {signal.status} signal to {status}")
    signal.status = status
    signal.reviewer_id = reviewer_id
    signal.reviewed_at = datetime.now(UTC)
    db.flush()
    return signal
