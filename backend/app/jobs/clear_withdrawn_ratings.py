"""One-time cleanup for speech reviews retained before Task 4A."""

from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models import MediaObject, SpeechAttempt


def run(db: Session) -> None:
    # Check the clip, not current consent. Reconsent does not restore old recordings.
    removed_audio = select(MediaObject.id).where(
        MediaObject.kind == "audio", MediaObject.status == "removed"
    )
    db.execute(
        update(SpeechAttempt)
        .where(
            SpeechAttempt.media_id.in_(removed_audio),
            or_(
                SpeechAttempt.rating.is_not(None),
                SpeechAttempt.reviewer_id.is_not(None),
                SpeechAttempt.reviewed_at.is_not(None),
            ),
        )
        .values(rating=None, reviewer_id=None, reviewed_at=None)
    )


if __name__ == "__main__":
    with SessionLocal.begin() as session:
        run(session)
