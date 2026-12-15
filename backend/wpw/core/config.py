"""Application settings, read only from environment variables (see .env.example)."""

from __future__ import annotations

from functools import lru_cache
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


DEFAULT_SECRETS = {"change-me-in-env", "change-me-internal-token", "change-me-to-a-long-random-string",
                   "change-me-to-another-long-random-string"}  # code defaults and the .env.example placeholders


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=None, extra="ignore", case_sensitive=False)

    environment: str = "development"
    log_level: str = "INFO"

    # Database
    database_url: str = "postgresql+psycopg://wpw:wpw@localhost:5432/wattperweather"
    db_pool_size: int = 10
    db_max_overflow: int = 20

    # Authentication
    jwt_secret: str = Field(default="change-me-in-env", min_length=16)
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 15
    refresh_token_days: int = 7
    admin_email: str | None = None
    admin_password: str | None = None

    # HTTP / security
    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:8080"]
    login_rate_limit_per_minute: int = 10
    user_rate_limit_per_minute: int = 300

    # Internal gRPC between the API and the ingestion service
    ingestion_grpc_target: str = "ingestion:50051"
    ingestion_grpc_port: int = 50051
    internal_grpc_token: str = Field(default="change-me-internal-token", min_length=16)
    grpc_deadline_seconds: float = 3.0

    # External sources (N1)
    http_timeout_seconds: float = 20.0
    http_max_attempts: int = 4
    http_backoff_base_seconds: float = 1.0
    http_backoff_max_seconds: float = 20.0
    circuit_failure_threshold: int = 3
    circuit_cooldown_seconds: int = 300
    openmeteo_min_interval_seconds: float = 1.0
    icaen_min_interval_seconds: float = 0.5
    socrata_app_token: str | None = None

    # Ingestion behaviour
    scheduler_enabled: bool = True
    openmeteo_schedule_hours: int = 6
    icaen_schedule_hours: int = 24
    openmeteo_history_days: int = 730
    openmeteo_forecast_days: int = 7
    run_on_startup: bool = True

    # Usage statistics (request_log) are kept this many days
    request_log_retention_days: int = 30

    # Staleness thresholds used to warn users about old data
    openmeteo_stale_hours: int = 30
    icaen_stale_hours: int = 72

    # Analytics cache (N2 improvement; set false to measure the baseline)
    analytics_cache_enabled: bool = True
    analytics_cache_ttl_seconds: int = 300

    def default_secrets(self, *names: str) -> list[str]:
        """Names (among the given ones) whose value is still a placeholder; see ``require_real_secrets``."""
        return [n for n in names if getattr(self, n) in DEFAULT_SECRETS]

    def require_real_secrets(self, *names: str) -> None:
        """Each service checks only the secrets it really uses: the defaults exist so that local runs and
        tests work, a production deployment must set its own."""
        if self.environment.lower() == "production" and (bad := self.default_secrets(*names)):
            raise RuntimeError(f"{', '.join(n.upper() for n in bad)} still has its default secret; set it in the environment")

    @field_validator("cors_origins", mode="before")
    @classmethod
    def split_origins(cls, value):
        if isinstance(value, str) and not value.strip().startswith("["):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
