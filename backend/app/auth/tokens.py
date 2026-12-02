"""JWT access tokens (HS256). The token carries only the user id; role and access are
re-read from the database on every request, so deactivating a user or revoking a grant
takes effect immediately rather than when the token expires."""

import uuid
from datetime import UTC, datetime, timedelta

import jwt

from app.config import settings

ALGORITHM = "HS256"
DEV_SECRET = "dev-only-secret-change-me-for-any-real-deployment"


class InvalidToken(Exception):
    pass


def check_secret_configured() -> None:
    if settings.is_development:
        return
    if settings.jwt_secret == DEV_SECRET or len(settings.jwt_secret) < 32:
        raise RuntimeError("JWT_SECRET must be set (32+ characters) outside development")


def issue_token(user_id: uuid.UUID) -> str:
    now = datetime.now(UTC)
    claims = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(seconds=settings.access_token_ttl_seconds),
    }
    return jwt.encode(claims, settings.jwt_secret, algorithm=ALGORITHM)


def read_token(token: str) -> uuid.UUID:
    try:
        claims = jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM])
        return uuid.UUID(claims["sub"])
    except (jwt.PyJWTError, KeyError, ValueError) as exc:
        raise InvalidToken(str(exc)) from exc
