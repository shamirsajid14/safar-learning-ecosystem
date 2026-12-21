from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from app.api import auth
from app.auth import tokens
from app.config import Settings
from app.main import app
from app.schemas.auth import PhoneIn


@pytest.fixture
def default_settings(monkeypatch: pytest.MonkeyPatch) -> Settings:
    monkeypatch.delenv("ENV", raising=False)
    monkeypatch.delenv("JWT_SECRET", raising=False)
    return Settings(_env_file=None)


def test_startup_rejects_default_secret_without_env(
    default_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(tokens, "settings", default_settings)
    monkeypatch.setattr("app.main.ensure_bucket_exists", Mock())

    with pytest.raises(RuntimeError, match="JWT_SECRET must be set"), TestClient(app):
        pass


def test_otp_response_hides_code_without_env(
    default_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(auth, "settings", default_settings)
    monkeypatch.setattr(auth.otp, "get_sms_sender", Mock())
    monkeypatch.setattr(auth.otp, "request_code", Mock(return_value="123456"))
    db = Mock()
    db.scalar.return_value = None

    assert auth.request_otp(PhoneIn(phone="+923001234567"), db).dev_code is None
