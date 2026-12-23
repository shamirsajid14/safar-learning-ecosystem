from urllib.parse import urlsplit

import pytest
from pydantic import ValidationError

from app import storage
from app.config import Settings


@pytest.mark.parametrize(
    ("environment", "override", "scheme"),
    [
        ("development", None, "http"),
        ("development", "false", "http"),
        ("development", "true", "https"),
        ("production", None, "https"),
        ("production", "true", "https"),
        ("staging", None, "https"),
    ],
)
def test_recording_transport(
    monkeypatch: pytest.MonkeyPatch, environment: str, override: str | None, scheme: str
) -> None:
    monkeypatch.setenv("ENV", environment)
    monkeypatch.delenv("MINIO_USE_HTTPS", raising=False)
    if override is not None:
        monkeypatch.setenv("MINIO_USE_HTTPS", override)
    config = Settings(_env_file=None, minio_endpoint="media.example.test:9000")
    monkeypatch.setattr(storage, "settings", config)

    upload = urlsplit(storage.presigned_upload_url("clip.wav", content_type="audio/wav"))
    assert upload.scheme == scheme
    assert upload.netloc == config.minio_endpoint
    # Reads and writes both use this client, including therapist playback.
    assert storage._client().meta.endpoint_url == f"{scheme}://{config.minio_endpoint}"


@pytest.mark.parametrize("environment", ["production", "staging"])
def test_insecure_storage_rejected_outside_development(
    monkeypatch: pytest.MonkeyPatch, environment: str
) -> None:
    monkeypatch.setenv("ENV", environment)
    monkeypatch.setenv("MINIO_USE_HTTPS", "false")
    with pytest.raises(ValidationError, match="MINIO_USE_HTTPS"):
        Settings(_env_file=None)
