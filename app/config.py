"""Runtime settings loaded from the environment and the project .env file."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class ConfigError(RuntimeError):
    """Raised when the LLM provider or API key is missing or unknown."""


class Settings(BaseSettings):
    llm_provider: str = Field(default="google", alias="LLM_PROVIDER")
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    google_api_key: str = Field(default="", alias="GOOGLE_API_KEY")
    openai_model: str = Field(default="gpt-4o-mini", alias="OPENAI_MODEL")
    google_model: str = Field(default="gemini-3.5-flash-lite", alias="GOOGLE_MODEL")

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    @property
    def provider(self) -> str:
        name = self.llm_provider.strip().lower()
        if name in {"google", "gemini"}:
            return "google"
        if name == "openai":
            return "openai"
        raise ConfigError(
            f"Unknown LLM_PROVIDER '{self.llm_provider}'. Use 'openai' or 'google'."
        )

    def require_llm(self) -> None:
        provider = self.provider
        if provider == "openai" and not self.openai_api_key.strip():
            raise ConfigError("OPENAI_API_KEY is empty. Copy .env.example to .env and set a key.")
        if provider == "google" and not self.google_api_key.strip():
            raise ConfigError("GOOGLE_API_KEY is empty. Copy .env.example to .env and set a key.")

    @property
    def model_name(self) -> str:
        if self.provider == "openai":
            return self.openai_model
        return self.google_model


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


def redact(text: str, settings: Settings) -> str:
    """Remove API keys from text before it is logged or stored in an error row."""
    redacted = text
    for secret in (settings.openai_api_key.strip(), settings.google_api_key.strip()):
        if secret:
            redacted = redacted.replace(secret, "[redacted]")
    return redacted
