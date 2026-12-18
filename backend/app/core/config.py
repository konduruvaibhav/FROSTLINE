"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application settings for FROSTLINE backend."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: Literal["development", "production", "test"] = "development"
    app_name: str = "FROSTLINE"
    log_level: str = "INFO"

    jwt_secret: str = Field(
        default="dev-only-insecure-secret-change-in-production-32chars",
        min_length=16,
    )
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 480

    frontend_url: str = "http://localhost:3000"

    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "frostline"

    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"

    hindsight_base_url: str = "https://api.hindsight.vectorize.io"
    hindsight_api_key: str = ""

    firebase_project_id: str = ""
    firebase_service_account_path: str = ""

    @property
    def is_production(self) -> bool:
        """Return True when running in production mode."""
        return self.app_env == "production"


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
