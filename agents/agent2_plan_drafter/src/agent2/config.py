"""Configuration management for Agent 2."""
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=Path(__file__).parent.parent.parent / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Backend API
    athar_api_url: str = Field(default="http://localhost:8000", alias="ATHAR_API_URL")
    athar_agent_token: str = Field(default="", alias="ATHAR_AGENT_TOKEN")

    # LLM
    llm_api_key: str = Field(default="", alias="LLM_API_KEY")
    llm_model: str = Field(default="gemini-1.5-flash", alias="LLM_MODEL")

    # Internal secret for agent-to-agent auth
    agent2_internal_secret: str = Field(default="", alias="AGENT2_INTERNAL_SECRET")

    # Runtime
    request_timeout: int = Field(default=30, alias="REQUEST_TIMEOUT")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    # Model version
    model_version: str = "agent2-gemini-0.1"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()