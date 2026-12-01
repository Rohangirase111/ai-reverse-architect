import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = PROJECT_ROOT / ".env"
load_dotenv(ENV_FILE)


class Settings(BaseSettings):
    ai_provider: str = "gemini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = ""
    # PostgreSQL connection string (Neon). Empty means use the local SQLite file.
    database_url: str = ""
    # Agent runs allowed per user in 24 hours. Set AGENT_DAILY_RUN_LIMIT to change it.
    agent_daily_run_limit: int = Field(default=5, ge=1, le=1000)

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    @classmethod
    def validate_provider_name(cls, value: str) -> str:
        provider = value.strip().lower()
        if provider not in {"gemini", "ollama"}:
            raise ValueError(
                "AI_PROVIDER must be either 'gemini' or 'ollama'."
            )
        return provider


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    settings.ai_provider = Settings.validate_provider_name(
        settings.ai_provider
    )
    if settings.ai_provider == "gemini" and not settings.gemini_api_key:
        # Allow configuration to load; check the key when Gemini is used.
        pass
    return settings