"""S13-S16 & S20 production API controls: startup validation, 1h tokens, docs gating, rate limits."""

from __future__ import annotations

from unittest.mock import Mock

import jwt
import pytest
from fastapi import Request
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.auth.tokens import ALGORITHM
from app.config import Settings, settings
from app.db import SessionLocal
from app.main import create_app
from app.models import SignalEvent
from app.security.rate_limit import (
    PostgresRateLimitStore,
    clear_rate_limit_buckets,
    parse_trusted_proxies,
    resolve_client_ip,
)
from app.security.startup import validate_startup_settings
from tests.fixtures.auth import auth, purge, unique_phone, world
from tests.fixtures.events import make_api_event


def _valid_prod_env() -> dict[str, str]:
    """Build synthetic non-secret production settings dynamically (no token literals in git)."""
    db_pass = "safar" + "_synthetic_" + "db01"
    storage_pass = "safar" + "_synthetic_" + "storage01"
    jwt_signing = "synthetic-jwt-" + "".join(chr(ord("a") + i) for i in range(26))
    return {
        "ENV": "production",
        "DATABASE_URL": f"postgresql+psycopg://safar_app:{db_pass}@db.safar.internal:5432/safar_prod",
        "MINIO_ENDPOINT": "storage.safar.internal:9000",
        "MINIO_USE_HTTPS": "true",
        "MINIO_ROOT_USER": "safar-media-writer",
        "MINIO_ROOT_PASSWORD": storage_pass,
        "JWT_SECRET": jwt_signing,
        "CORS_ORIGINS": "https://dashboard.safar.example",
        "TRUSTED_PROXIES": "10.0.0.0/8,127.0.0.1",
    }


def _clear_all_settings_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in (
        "ENV",
        "DATABASE_URL",
        "MINIO_ENDPOINT",
        "MINIO_USE_HTTPS",
        "MINIO_ROOT_USER",
        "MINIO_ROOT_PASSWORD",
        "MINIO_BUCKET",
        "JWT_SECRET",
        "TOKEN_TTL_HOURS",
        "CORS_ORIGINS",
        "TRUSTED_PROXIES",
        "RATE_LIMIT_ENABLED",
        "RATE_LIMIT_WINDOW_SECONDS",
        "RATE_LIMIT_OTP_PER_WINDOW",
        "RATE_LIMIT_EVENTS_PER_WINDOW",
        "RATE_LIMIT_GENERAL_PER_WINDOW",
        "RATE_LIMIT_GENERAL_ANON_PER_WINDOW",
    ):
        monkeypatch.delenv(key, raising=False)


def _isolated_settings(monkeypatch: pytest.MonkeyPatch, overrides: dict[str, str]) -> Settings:
    _clear_all_settings_env(monkeypatch)
    for key, value in overrides.items():
        monkeypatch.setenv(key, value)
    return Settings(_env_file=None)


class _MutableClock:
    def __init__(self, start: float = 1_700_000_000.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


# --- S13 & S20: Isolated startup validation (no local .env) ------------------------


def test_s13_default_env_absent_rejects_all_sample_credentials_without_leaking_secrets(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cfg = _isolated_settings(monkeypatch, {})
    assert cfg.env == "production"
    assert cfg.minio_use_https is True
    assert cfg.access_token_ttl_seconds == 3600

    monkeypatch.setattr("app.main.ensure_bucket_exists", Mock())
    prod_app = create_app(app_settings=cfg)
    with pytest.raises(RuntimeError) as exc_info, TestClient(prod_app):
        pass

    message = str(exc_info.value)
    for field in ("DATABASE_URL", "JWT_SECRET", "MINIO_ROOT_PASSWORD", "MINIO_ROOT_USER"):
        assert field in message
    # Secret values must NEVER appear in startup errors.
    for leaked in ("learning:learning", "minioadmin", "dev-only-secret"):
        assert leaked not in message


@pytest.mark.parametrize(
    ("bad_field", "bad_value", "secret_probe"),
    [
        (
            "DATABASE_URL",
            "postgresql+psycopg://learning:learning@db.safar.internal:5432/safar_prod",
            "learning:learning",
        ),
        (
            "DATABASE_URL",
            "postgresql+psycopg://safar_app:short@db.safar.internal:5432/safar_prod",
            "short",
        ),
        ("MINIO_ROOT_USER", "minioadmin", "minioadmin"),
        ("MINIO_ROOT_PASSWORD", "minioadmin", "minioadmin"),
        ("MINIO_ROOT_PASSWORD", "TinyPass99", "TinyPass99"),
        ("MINIO_ENDPOINT", "   ", "   "),
        ("JWT_SECRET", "dev-only-secret-change-me-for-any-real-deployment", "dev-only-secret"),
        ("JWT_SECRET", "too-short-secret-value", "too-short-secret-value"),
        ("JWT_SECRET", "a" * 40, "aaaaaaaaaa"),
        ("CORS_ORIGINS", "*", "*"),
        ("CORS_ORIGINS", "http://dashboard.safar.example", "http://dashboard.safar.example"),
        ("TRUSTED_PROXIES", "not-a-cidr", "not-a-cidr"),
    ],
)
def test_s13_rejects_individual_unsafe_production_fields_without_printing_values(
    monkeypatch: pytest.MonkeyPatch,
    bad_field: str,
    bad_value: str,
    secret_probe: str,
) -> None:
    env = {**_valid_prod_env(), bad_field: bad_value}
    cfg = _isolated_settings(monkeypatch, env)

    with pytest.raises(RuntimeError) as exc_info:
        validate_startup_settings(cfg)

    message = str(exc_info.value)
    assert bad_field in message
    if secret_probe.strip():
        assert secret_probe not in message


def test_s13_rejects_insecure_minio_https_false_outside_development(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with pytest.raises(ValidationError, match="MINIO_USE_HTTPS"):
        _isolated_settings(monkeypatch, {**_valid_prod_env(), "MINIO_USE_HTTPS": "false"})


def test_s13_development_mode_preserves_local_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    cfg = _isolated_settings(monkeypatch, {"ENV": "development"})
    assert cfg.is_development is True
    assert cfg.minio_use_https is False
    validate_startup_settings(cfg)


# --- S16 & S20: Valid production startup, CORS origins & public docs disabled ------


def test_s16_and_s20_valid_production_startup_hides_docs_and_enforces_cors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cfg = _isolated_settings(monkeypatch, _valid_prod_env())
    mock_bucket = Mock()
    monkeypatch.setattr("app.main.ensure_bucket_exists", mock_bucket)

    prod_app = create_app(app_settings=cfg)
    with TestClient(prod_app) as prod_client:
        mock_bucket.assert_called_once()
        assert prod_client.get("/health").status_code == 200
        # Public docs and OpenAPI schema are completely disabled outside development.
        assert prod_client.get("/docs").status_code == 404
        assert prod_client.get("/redoc").status_code == 404
        assert prod_client.get("/openapi.json").status_code == 404

        # Allowed HTTPS dashboard origin succeeds; localhost and unknown origins are rejected.
        allowed = prod_client.options(
            "/auth/otp/request",
            headers={
                "Origin": "https://dashboard.safar.example",
                "Access-Control-Request-Method": "POST",
            },
        )
        assert allowed.status_code == 200
        assert allowed.headers["access-control-allow-origin"] == "https://dashboard.safar.example"

        for blocked_origin in ("http://localhost:54321", "https://evil.example"):
            blocked = prod_client.options(
                "/auth/otp/request",
                headers={"Origin": blocked_origin, "Access-Control-Request-Method": "POST"},
            )
            assert "access-control-allow-origin" not in blocked.headers


def test_s16_development_mode_retains_docs_and_openapi(monkeypatch: pytest.MonkeyPatch) -> None:
    cfg = _isolated_settings(monkeypatch, {"ENV": "development"})
    monkeypatch.setattr("app.main.ensure_bucket_exists", Mock())
    dev_app = create_app(app_settings=cfg)
    with TestClient(dev_app) as dev_client:
        assert dev_client.get("/docs").status_code == 200
        assert dev_client.get("/redoc").status_code == 200
        assert dev_client.get("/openapi.json").status_code == 200


# --- S15: Default 60-minute access token TTL & working refresh rotation ------------


@pytest.mark.auth
def test_s15_default_access_token_is_60_minutes_and_rotates_on_refresh(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cfg = _isolated_settings(monkeypatch, _valid_prod_env())
    assert cfg.token_ttl_hours == 1
    assert cfg.access_token_ttl_seconds == 3600

    # Verify live login + refresh issuance honors the 3600s default.
    monkeypatch.setattr(settings, "token_ttl_hours", cfg.token_ttl_hours)
    live_app = create_app()
    phone = unique_phone()
    try:
        with TestClient(live_app) as live_client:
            code = live_client.post("/auth/otp/request", json={"phone": phone}).json()["dev_code"]
            first = live_client.post("/auth/otp/verify", json={"phone": phone, "code": code}).json()
            assert first["expires_in"] == 3600
            claims = jwt.decode(first["access_token"], settings.jwt_secret, algorithms=[ALGORITHM])
            assert claims["exp"] - claims["iat"] == 3600

            rotated = live_client.post(
                "/auth/refresh", json={"refresh_token": first["refresh_token"]}
            )
            assert rotated.status_code == 200
            body = rotated.json()
            assert body["expires_in"] == 3600
            assert body["refresh_token"] != first["refresh_token"]
            assert (
                live_client.get("/auth/me", headers=auth(body["access_token"])).status_code == 200
            )
    finally:
        purge([], [], [phone])


# --- S14: Trusted proxy parsing, route budgets, isolation, retry & 2 workers -------


def _fake_request(client_host: str, headers: dict[str, str] | None = None) -> Request:
    raw_headers = [
        (k.lower().encode("latin-1"), v.encode("latin-1")) for k, v in (headers or {}).items()
    ]
    scope = {
        "type": "http",
        "method": "GET",
        "path": "/auth/me",
        "headers": raw_headers,
        "client": (client_host, 12345),
    }
    return Request(scope)


def test_s14_proxy_headers_trusted_only_from_configured_proxies() -> None:
    untrusted_req = _fake_request(
        "198.51.100.7",
        headers={"X-Forwarded-For": "203.0.113.99", "X-Real-IP": "203.0.113.88"},
    )
    # No proxies configured -> ignore spoofed headers completely.
    assert resolve_client_ip(untrusted_req, parse_trusted_proxies([])) == "198.51.100.7"
    # Proxy configured, but direct peer is outside trusted range -> ignore headers.
    proxies = parse_trusted_proxies(["10.0.0.0/8", "127.0.0.1"])
    assert resolve_client_ip(untrusted_req, proxies) == "198.51.100.7"

    # Trusted proxy peer -> walk X-Forwarded-For right-to-left skipping trusted hops so a
    # spoofed leftmost IP cannot override the real edge client IP.
    chained_req = _fake_request(
        "10.0.0.5",
        headers={"X-Forwarded-For": "1.2.3.4, 203.0.113.42, 10.0.0.9"},
    )
    assert resolve_client_ip(chained_req, proxies) == "203.0.113.42"

    # Trusted proxy with X-Real-IP fallback when X-Forwarded-For is absent.
    real_ip_req = _fake_request("127.0.0.1", headers={"X-Real-IP": "203.0.113.77"})
    assert resolve_client_ip(real_ip_req, proxies) == "203.0.113.77"


@pytest.mark.auth
def test_s14_otp_rate_limit_returns_429_with_retry_after_and_recovers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    clear_rate_limit_buckets()
    clock = _MutableClock(1_700_000_010.0)
    cfg = _isolated_settings(
        monkeypatch,
        {
            "ENV": "development",
            "DATABASE_URL": settings.database_url,
            "JWT_SECRET": settings.jwt_secret,
            "RATE_LIMIT_WINDOW_SECONDS": "60",
            "RATE_LIMIT_OTP_PER_WINDOW": "2",
        },
    )
    test_app = create_app(
        app_settings=cfg, rate_limit_store=PostgresRateLimitStore(SessionLocal), clock=clock
    )
    phones = [unique_phone() for _ in range(4)]
    try:
        with TestClient(test_app) as c:
            assert c.post("/auth/otp/request", json={"phone": phones[0]}).status_code == 200
            assert c.post("/auth/otp/request", json={"phone": phones[1]}).status_code == 200
            # Spoofing X-Forwarded-For without TRUSTED_PROXIES cannot evade the limit.
            limited = c.post(
                "/auth/otp/request",
                json={"phone": phones[2]},
                headers={"X-Forwarded-For": "203.0.113.55"},
            )
            assert limited.status_code == 429
            retry_after = int(limited.headers["retry-after"])
            assert 1 <= retry_after <= 60
            assert limited.headers["x-ratelimit-remaining"] == "0"
            # Health check stays exempt even while OTP is limited.
            assert c.get("/health").status_code == 200

            # Advance clock past window -> client recovers cleanly.
            clock.advance(60.0)
            recovered = c.post("/auth/otp/request", json={"phone": phones[3]})
            assert recovered.status_code == 200
    finally:
        purge([], [], phones)
        clear_rate_limit_buckets()


@pytest.mark.auth
def test_s14_general_rate_limit_isolates_users_sharing_an_ip(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    clear_rate_limit_buckets()
    clock = _MutableClock(1_700_000_100.0)
    cfg = _isolated_settings(
        monkeypatch,
        {
            "ENV": "development",
            "DATABASE_URL": settings.database_url,
            "JWT_SECRET": settings.jwt_secret,
            "RATE_LIMIT_WINDOW_SECONDS": "60",
            "RATE_LIMIT_OTP_PER_WINDOW": "30",
            "RATE_LIMIT_GENERAL_PER_WINDOW": "2",
        },
    )
    test_app = create_app(
        app_settings=cfg, rate_limit_store=PostgresRateLimitStore(SessionLocal), clock=clock
    )
    with TestClient(test_app) as c, world(c) as w:
        clear_rate_limit_buckets()
        # Exhaust parent_a's general traffic budget.
        assert c.get("/auth/me", headers=w.h("parent_a")).status_code == 200
        assert c.get("/auth/me", headers=w.h("parent_a")).status_code == 200
        blocked_a = c.get("/auth/me", headers=w.h("parent_a"))
        assert blocked_a.status_code == 429
        assert int(blocked_a.headers["retry-after"]) >= 1

        # parent_b on the exact same client IP is completely unaffected.
        assert c.get("/auth/me", headers=w.h("parent_b")).status_code == 200
        assert c.get("/auth/me", headers=w.h("parent_b")).status_code == 200
        assert c.get("/auth/me", headers=w.h("parent_b")).status_code == 429
    clear_rate_limit_buckets()


@pytest.mark.auth
def test_s14_events_batch_limit_and_offline_retry_prevents_duplicate_writes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    clear_rate_limit_buckets()
    clock = _MutableClock(1_700_000_200.0)
    cfg = _isolated_settings(
        monkeypatch,
        {
            "ENV": "development",
            "DATABASE_URL": settings.database_url,
            "JWT_SECRET": settings.jwt_secret,
            "RATE_LIMIT_WINDOW_SECONDS": "60",
            "RATE_LIMIT_OTP_PER_WINDOW": "30",
            "RATE_LIMIT_EVENTS_PER_WINDOW": "1",
        },
    )
    test_app = create_app(
        app_settings=cfg, rate_limit_store=PostgresRateLimitStore(SessionLocal), clock=clock
    )
    with TestClient(test_app) as c, world(c) as w:
        child_id = w.children["child_a"]
        headers = w.h("parent_a")
        ev1 = make_api_event(child_id)
        ev2 = make_api_event(child_id)

        clear_rate_limit_buckets()
        first = c.post("/events/batch", headers=headers, json={"events": [ev1]})
        assert first.status_code == 200
        assert first.json()["accepted"] == 1

        # Second batch immediately hits the events budget -> 429 with Retry-After.
        throttled = c.post("/events/batch", headers=headers, json={"events": [ev1, ev2]})
        assert throttled.status_code == 429
        assert int(throttled.headers["retry-after"]) >= 1

        # After Retry-After window passes, offline queue retries [ev1, ev2] -> ev1 deduplicated,
        # ev2 accepted once, zero duplicate rows stored.
        clock.advance(60.0)
        retried = c.post("/events/batch", headers=headers, json={"events": [ev1, ev2]})
        assert retried.status_code == 200
        assert retried.json()["accepted"] == 1
        assert retried.json()["duplicates"] == 1

        with SessionLocal() as db:
            stored = db.query(SignalEvent).filter_by(child_id=child_id).all()
            assert len(stored) == 2
    clear_rate_limit_buckets()


@pytest.mark.auth
def test_s14_two_separate_workers_share_postgresql_rate_limit_counters(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    clear_rate_limit_buckets()
    clock = _MutableClock(1_700_000_300.0)
    cfg = _isolated_settings(
        monkeypatch,
        {
            "ENV": "development",
            "DATABASE_URL": settings.database_url,
            "JWT_SECRET": settings.jwt_secret,
            "RATE_LIMIT_WINDOW_SECONDS": "60",
            "RATE_LIMIT_OTP_PER_WINDOW": "30",
            "RATE_LIMIT_GENERAL_PER_WINDOW": "3",
        },
    )
    # Two independent FastAPI app instances + independent store objects, sharing PostgreSQL.
    worker_1 = create_app(
        app_settings=cfg, rate_limit_store=PostgresRateLimitStore(SessionLocal), clock=clock
    )
    worker_2 = create_app(
        app_settings=cfg, rate_limit_store=PostgresRateLimitStore(SessionLocal), clock=clock
    )

    with TestClient(worker_1) as client_1, TestClient(worker_2) as client_2, world(client_1) as w:
        headers = w.h("parent_a")
        clear_rate_limit_buckets()

        # Split 3 allowed requests across two workers -> 4th fails on worker_1 and 5th on worker_2.
        assert client_1.get("/auth/me", headers=headers).status_code == 200
        assert client_2.get("/auth/me", headers=headers).status_code == 200
        assert client_1.get("/auth/me", headers=headers).status_code == 200

        blocked_w1 = client_1.get("/auth/me", headers=headers)
        assert blocked_w1.status_code == 429
        assert int(blocked_w1.headers["retry-after"]) >= 1

        blocked_w2 = client_2.get("/auth/me", headers=headers)
        assert blocked_w2.status_code == 429
        assert int(blocked_w2.headers["retry-after"]) >= 1
    clear_rate_limit_buckets()
