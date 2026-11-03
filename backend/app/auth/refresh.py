"""Rotating refresh tokens (see models.auth.RefreshToken)."""

import hashlib
import hmac
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.config import settings
from app.models import RefreshToken, User


class RefreshError(Exception):
    pass


def _hash(token: str) -> str:
    return hmac.new(settings.jwt_secret.encode(), token.encode(), hashlib.sha256).hexdigest()


def issue(db: Session, user_id: uuid.UUID) -> str:
    """Create a refresh token for this user. Does not commit."""
    token = secrets.token_urlsafe(32)
    db.add(
        RefreshToken(
            user_id=user_id,
            token_hash=_hash(token),
            expires_at=datetime.now(UTC) + timedelta(days=settings.refresh_ttl_days),
        )
    )
    db.flush()
    return token


def revoke_all(db: Session, user_id: uuid.UUID) -> None:
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(UTC))
    )


def rotate(db: Session, token: str) -> tuple[User, str]:
    """Spend a refresh token and return its user plus a new one. Does not commit, except
    when a reused token forces every token for the user to be revoked."""
    now = datetime.now(UTC)
    row = db.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == _hash(token)).with_for_update()
    )
    if row is None:
        raise RefreshError("unknown token")
    if row.revoked_at is not None:
        # Already spent: someone else has a copy. Sign the user out everywhere.
        revoke_all(db, row.user_id)
        db.commit()
        raise RefreshError("token already used")
    if row.expires_at <= now:
        raise RefreshError("token expired")
    user = db.get(User, row.user_id)
    if user is None or not user.is_active:
        raise RefreshError("account not active")
    row.revoked_at = now
    return user, issue(db, user.id)


def revoke(db: Session, token: str) -> None:
    """Sign out this device. Unknown or spent tokens are ignored. Does not commit."""
    row = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == _hash(token)))
    if row is not None and row.revoked_at is None:
        row.revoked_at = datetime.now(UTC)
