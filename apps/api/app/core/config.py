from __future__ import annotations

import logging
import secrets
from functools import lru_cache

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)

_INSECURE_DEFAULTS = {"change-me", "change-me-in-production", "secret", ""}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    project_name: str = "RecForge"
    app_env: str = "development"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    database_url: str = Field(default="sqlite:///./recforge.db", alias="DATABASE_URL")
    redis_url: str = Field(default="redis://localhost:6379/0", alias="REDIS_URL")
    jwt_secret_key: str = Field(default="change-me", alias="JWT_SECRET_KEY")
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    access_token_expire_minutes: int = Field(default=1440, alias="ACCESS_TOKEN_EXPIRE_MINUTES")
    openrouter_api_key: str | None = Field(default=None, alias="OPENROUTER_API_KEY")
    openrouter_model: str = Field(default="openai/gpt-4o-mini", alias="OPENROUTER_MODEL")
    openrouter_base_url: str = Field(default="https://openrouter.ai/api/v1", alias="OPENROUTER_BASE_URL")
    openrouter_timeout_seconds: int = Field(default=12, alias="OPENROUTER_TIMEOUT_SECONDS")
    llm_rerank_enabled: bool = Field(default=True, alias="LLM_RERANK_ENABLED")
    recommendation_cache_ttl_seconds: int = Field(default=300, alias="RECOMMENDATION_CACHE_TTL_SECONDS")
    default_experiment_key: str = Field(default="home_feed_v1", alias="DEFAULT_EXPERIMENT_KEY")
    web_port: int = Field(default=3100, alias="WEB_PORT")
    next_public_api_url: str = Field(default="http://localhost:8000", alias="NEXT_PUBLIC_API_URL")

    @model_validator(mode="after")
    def _validate_jwt_secret(self) -> "Settings":
        if self.jwt_secret_key in _INSECURE_DEFAULTS:
            if self.app_env == "production":
                raise ValueError(
                    "JWT_SECRET_KEY must be set to a strong secret in production. "
                    "Generate one with: python -c \"import secrets; print(secrets.token_urlsafe(64))\""
                )
            generated = secrets.token_urlsafe(32)
            logger.warning(
                "JWT_SECRET_KEY is insecure ('%s'). Auto-generating a random key for development. "
                "Set JWT_SECRET_KEY in .env for persistent sessions across restarts.",
                self.jwt_secret_key,
            )
            self.jwt_secret_key = generated
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

