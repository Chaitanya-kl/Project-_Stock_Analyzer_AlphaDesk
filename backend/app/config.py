from functools import lru_cache
from typing import Literal, Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    database_url: str = "sqlite:///./alphadesk.db"

    trading_mode_default: Literal["paper", "live"] = "paper"

    llm_provider: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    gemini_api_key: Optional[str] = None
    gemini_model: str = "gemini-flash-lite-latest"
    openai_api_key: Optional[str] = None
    openrouter_api_key: Optional[str] = None
    openrouter_model: str = "anthropic/claude-sonnet-4.5"
    nvidia_api_key: Optional[str] = None
    nvidia_model: str = "nvidia/llama-3.1-nemotron-70b-instruct"

    def __repr__(self) -> str:
        return (
            f"Settings(app_env={self.app_env!r}, database_url={self.database_url!r}, "
            f"trading_mode_default={self.trading_mode_default!r}, llm_provider={self.llm_provider!r})"
        )

    __str__ = __repr__


@lru_cache
def get_settings() -> Settings:
    return Settings()
