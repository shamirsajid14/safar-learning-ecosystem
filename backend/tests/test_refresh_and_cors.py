"""Refresh-token rotation and logout, and CORS for the Flutter web build."""

import jwt
import pytest
from fastapi.testclient import TestClient

from app.auth.tokens import ALGORITHM
from app.config import Settings, settings
from app.main import app
from tests.fixtures.auth import auth, purge, unique_phone

pytestmark = pytest.mark.auth
client = TestClient(app)


def sign_in(phone: str) -> dict:
    code = client.post("/auth/otp/request", json={"phone": phone}).json()["dev_code"]
    return client.post("/auth/otp/verify", json={"phone": phone, "code": code}).json()


def test_login_returns_a_refresh_token_that_rotates() -> None:
    phone = unique_phone()
    try:
        first = sign_in(phone)
        assert first["refresh_token"] and first["expires_in"] > 0

        second = client.post("/auth/refresh", json={"refresh_token": first["refresh_token"]})
        assert second.status_code == 200
        body = second.json()
        assert body["refresh_token"] != first["refresh_token"]
        assert client.get("/auth/me", headers=auth(body["access_token"])).status_code == 200

        third = client.post("/auth/refresh", json={"refresh_token": body["refresh_token"]})
        assert third.status_code == 200
    finally:
        purge([], [], [phone])


@pytest.mark.parametrize(("override", "expected_seconds"), [(None, 43_200), ("3", 10_800)])
def test_access_token_expiry_matches_expires_in(
    monkeypatch: pytest.MonkeyPatch, override: str | None, expected_seconds: int
) -> None:
    monkeypatch.delenv("TOKEN_TTL_HOURS", raising=False)
    if override is not None:
        monkeypatch.setenv("TOKEN_TTL_HOURS", override)
    monkeypatch.setattr(settings, "token_ttl_hours", Settings(_env_file=None).token_ttl_hours)

    phone = unique_phone()
    try:
        first = sign_in(phone)
        refreshed = client.post("/auth/refresh", json={"refresh_token": first["refresh_token"]})
        assert refreshed.status_code == 200

        for tokens in (first, refreshed.json()):
            claims = jwt.decode(tokens["access_token"], settings.jwt_secret, algorithms=[ALGORITHM])
            assert claims["exp"] - claims["iat"] == tokens["expires_in"] == expected_seconds
    finally:
        purge([], [], [phone])


def test_reusing_a_spent_refresh_token_signs_the_user_out_everywhere() -> None:
    phone = unique_phone()
    try:
        first = sign_in(phone)
        rotated = client.post(
            "/auth/refresh", json={"refresh_token": first["refresh_token"]}
        ).json()

        # Someone replays the old token: refused, and the current one dies with it.
        replay = client.post("/auth/refresh", json={"refresh_token": first["refresh_token"]})
        assert replay.status_code == 401
        current = client.post("/auth/refresh", json={"refresh_token": rotated["refresh_token"]})
        assert current.status_code == 401
    finally:
        purge([], [], [phone])


def test_logout_revokes_the_refresh_token() -> None:
    phone = unique_phone()
    try:
        tokens = sign_in(phone)
        out = client.post("/auth/logout", json={"refresh_token": tokens["refresh_token"]})
        assert out.status_code == 204
        again = client.post("/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
        assert again.status_code == 401
    finally:
        purge([], [], [phone])


def test_unknown_refresh_token_is_refused() -> None:
    response = client.post("/auth/refresh", json={"refresh_token": "x" * 43})
    assert response.status_code == 401


def test_cors_preflight_from_local_flutter_web() -> None:
    response = client.options(
        "/auth/otp/request",
        headers={
            "Origin": "http://localhost:54321",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type,authorization",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:54321"
    assert "access-control-allow-credentials" not in response.headers


def test_cors_refuses_unknown_origins() -> None:
    response = client.options(
        "/auth/otp/request",
        headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "POST"},
    )
    assert "access-control-allow-origin" not in response.headers
