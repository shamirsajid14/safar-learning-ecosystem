"""The daily job: open due re-checks, raise tier-2 struggle flags, create guardian
notices and retry media cleanup. Run once a day from cron or a systemd timer:

    python -m app.jobs.daily

Idempotent: running it twice in a day changes nothing the second time.
"""

import logging
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.media.service import maintain_media
from app.models import Week1Progress
from app.models.sessions import WEEK1_DAYS
from app.rechecks.service import schedule_if_due
from app.struggle.service import check_persistent_struggle, guardian_notices_due

logger = logging.getLogger(__name__)


def run(db: Session, now: datetime) -> dict[str, int]:
    counts = {"rechecks": 0, "struggle_flags": 0, "notices": 0}
    children = db.scalars(
        select(Week1Progress.child_id).where(Week1Progress.day_index == WEEK1_DAYS)
    ).all()
    for child_id in children:
        counts["rechecks"] += schedule_if_due(db, child_id, now) is not None
        counts["struggle_flags"] += check_persistent_struggle(db, child_id, now) is not None
        counts["notices"] += len(guardian_notices_due(db, child_id, now))
        db.commit()
    return counts


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    db = SessionLocal()
    try:
        now = datetime.now(UTC)
        logger.info("daily job: %s", run(db, now))
        expired, report = maintain_media(db, now=now)
        logger.info("Media expired=%d retries_pending=%d", expired, report.pending_retry_count)
        if not report.completed:
            raise SystemExit("Incomplete media cleanup. Check storage and rerun daily.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
