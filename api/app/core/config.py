from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./dev.db"
    scheduler_enabled: bool = False
    cors_origins: str = "http://localhost:8080"


@lru_cache
def get_settings() -> Settings:
    return Settings()
