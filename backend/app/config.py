from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    env: str = "development"
    database_url: str = "postgresql+psycopg://learning:learning@localhost:5432/learning_ecosystem"

    minio_endpoint: str = "localhost:9000"
    minio_root_user: str = "minioadmin"
    minio_root_password: str = "minioadmin"
    minio_bucket: str = "media"

    jwt_secret: str = "dev-only-secret-change-me-for-any-real-deployment"
    # A tablet stays signed in for a week; there are no refresh tokens yet.
    token_ttl_hours: int = 24 * 7
    otp_ttl_minutes: int = 5
    otp_max_attempts: int = 5
    # At most this many codes per phone in any 10-minute window.
    otp_max_requests: int = 3
    # "log": print codes to the server log (development only). A real SMS provider is
    # still to be chosen; until then production refuses to send codes.
    sms_provider: str = "log"

    @property
    def is_development(self) -> bool:
        return self.env == "development"


settings = Settings()
