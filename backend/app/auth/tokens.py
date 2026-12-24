"""JWT access tokens (HS256). The token carries only the user id; role and access are
re-read from the database on every request, so deactivating a user or revoking a grant
takes effect immediately rather than when the token expires."""

import uuid
from datetime import UTC, datetime, timedelta

import jwt

from app.config import Settings, settings

ALGORITHM = "HS256"
DEV_SECRET = "dev-only-secret-change-me-for-any-real-deployment"
_SAMPLE_SECRETS = frozenset(
    {
        DEV_SECRET,
        "changeme",
        "secret",
        "password",
        "test",
        "development",
    }
)


class InvalidToken(Exception):
    pass


def is_valid_signing_secret(secret: str) -> bool:
    stripped = secret.strip()
    if len(stripped) < 32:
        return False
    lowered = stripped.lower()
    if lowered in _SAMPLE_SECRETS or lowered.startswith("dev-only"):
        return False
    return len(set(stripped)) >= 6


def check_secret_configured(cfg: Settings | None = None) -> None:
    active = cfg or settings
    if active.is_development:
        return
    if not is_valid_signing_secret(active.jwt_secret):
        raise RuntimeError("JWT_SECRET must be set (32+ characters) outside development")


def issue_token(user_id: uuid.UUID, *, cfg: Settings | None = None) -> str:
    active = cfg or settings
    now = datetime.now(UTC)
    claims = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(seconds=active.access_token_ttl_seconds),
    }
    return jwt.encode(claims, active.jwt_secret, algorithm=ALGORITHM)


def read_token(token: str, *, cfg: Settings | None = None) -> uuid.UUID:
    active = cfg or settings
    try:
        claims = jwt.decode(token, active.jwt_secret, algorithms=[ALGORITHM])
        return uuid.UUID(claims["sub"])
    except (jwt.PyJWTError, KeyError, ValueError) as exc:
        raise InvalidToken(str(exc)) from exc
