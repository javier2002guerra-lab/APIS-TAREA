from __future__ import annotations

from enum import Enum
from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class LLMProviderName(str, Enum):
    OPENAI = "openai"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Structured Extraction API"
    app_version: str = "1.0.0"
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    llm_provider: LLMProviderName = Field(default=LLMProviderName.OPENAI, alias="LLM_PROVIDER")
    llm_max_retries: int = Field(default=1, ge=0, le=5, alias="LLM_MAX_RETRIES")

    openai_api_key: SecretStr | None = Field(default=None, alias="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-4.1-mini", alias="OPENAI_MODEL")
    openai_temperature: float = Field(default=0.1, ge=0.0, le=0.3, alias="OPENAI_TEMPERATURE")
    openai_timeout_seconds: float = Field(default=30.0, gt=0, alias="OPENAI_TIMEOUT_SECONDS")


@lru_cache
def get_settings() -> Settings:
    return Settings()
