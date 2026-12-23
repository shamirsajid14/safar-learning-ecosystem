"""S13 startup configuration validation: fail fast outside development without leaking secrets."""

from __future__ import annotations

import ipaddress
from urllib.parse import urlsplit

from sqlalchemy.engine.url import make_url
from sqlalchemy.exc import ArgumentError

from app.auth.tokens import check_secret_configured, is_valid_signing_secret
from app.config import Settings, settings

_SAMPLE_DB_PASSWORDS = frozenset(
    {
        "learning",
        "postgres",
        "password",
        "changeme",
        "admin",
        "root",
        "secret",
        "123456",
        "test",
    }
)
_SAMPLE_STORAGE_USERS = frozenset(
    {
        "minioadmin",
        "admin",
        "root",
        "changeme",
        "test",
        "user",
    }
)
_SAMPLE_STORAGE_PASSWORDS = frozenset(
    {
        "minioadmin",
        "password",
        "changeme",
        "admin",
        "root",
        "secret",
        "123456",
        "test",
    }
)


def _valid_production_database_url(raw_url: str) -> bool:
    stripped = raw_url.strip()
    if not stripped:
        return False
    try:
        parsed = make_url(stripped)
    except ArgumentError:
        return False
    if not parsed.drivername or not parsed.host or not parsed.database:
        return False
    username = (parsed.username or "").strip()
    password = (parsed.password or "").strip()
    if not username or not password:
        return False
    if (username.lower(), password.lower()) == ("learning", "learning"):
        return False
    if password.lower() in _SAMPLE_DB_PASSWORDS:
        return False
    return len(password) >= 8


def _valid_production_storage_endpoint(endpoint: str) -> bool:
    stripped = endpoint.strip()
    if not stripped or "://" in stripped or any(ch.isspace() for ch in stripped):
        return False
    parsed = urlsplit(f"https://{stripped}")
    return bool(parsed.hostname) and parsed.path in ("", "/")


def _valid_production_storage_user(user: str) -> bool:
    stripped = user.strip()
    if not stripped or len(stripped) < 4:
        return False
    return stripped.lower() not in _SAMPLE_STORAGE_USERS


def _valid_production_storage_password(password: str) -> bool:
    stripped = password.strip()
    if len(stripped) < 12:
        return False
    return stripped.lower() not in _SAMPLE_STORAGE_PASSWORDS


def _valid_production_cors_origins(origins: list[str]) -> bool:
    for origin in origins:
        if origin == "*":
            return False
        parsed = urlsplit(origin)
        if parsed.scheme != "https" or not parsed.netloc:
            return False
        if parsed.path not in ("", "/") or parsed.query or parsed.fragment:
            return False
    return True


def _valid_trusted_proxies(proxies: list[str]) -> bool:
    for entry in proxies:
        try:
            ipaddress.ip_network(entry, strict=False)
        except ValueError:
            return False
    return True


def validate_startup_settings(cfg: Settings | None = None) -> None:
    """Reject missing or sample credentials/settings outside development.

    Raises ``RuntimeError`` listing environment variable names only — never secret values.
    """
    if cfg is None:
        # Preserve backwards compatibility with tests that patch app.auth.tokens.settings.
        check_secret_configured()
        active = settings
    else:
        active = cfg

    if active.is_development:
        return

    invalid_fields: list[str] = []

    if not _valid_production_database_url(active.database_url):
        invalid_fields.append("DATABASE_URL")
    if not _valid_production_storage_endpoint(active.minio_endpoint):
        invalid_fields.append("MINIO_ENDPOINT")
    if not active.minio_use_https:
        invalid_fields.append("MINIO_USE_HTTPS")
    if not _valid_production_storage_user(active.minio_root_user):
        invalid_fields.append("MINIO_ROOT_USER")
    if not _valid_production_storage_password(active.minio_root_password):
        invalid_fields.append("MINIO_ROOT_PASSWORD")
    if not is_valid_signing_secret(active.jwt_secret):
        invalid_fields.append("JWT_SECRET")
    if not _valid_production_cors_origins(active.parsed_cors_origins):
        invalid_fields.append("CORS_ORIGINS")
    if not _valid_trusted_proxies(active.parsed_trusted_proxies):
        invalid_fields.append("TRUSTED_PROXIES")

    if not invalid_fields:
        return

    if invalid_fields == ["JWT_SECRET"]:
        raise RuntimeError("JWT_SECRET must be set (32+ characters) outside development")

    field_list = ", ".join(sorted(invalid_fields))
    raise RuntimeError(
        f"Unsafe startup configuration for env={active.env!r}; "
        f"configure non-sample production values for: {field_list}"
    )
