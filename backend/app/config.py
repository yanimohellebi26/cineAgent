"""Application settings, read from environment variables (and ``backend/.env``)."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", env_ignore_empty=True, extra="ignore"
    )

    # --- LLM ----------------------------------------------------------------
    # "openai" talks to any OpenAI-compatible endpoint (OpenAI, Groq, OpenRouter,
    # DeepSeek, Mistral, Gemini, a local Ollama...). "fake" is a deterministic,
    # offline stand-in used by the tests and for UI work without an API key.
    llm_provider: Literal["openai", "fake"] = "openai"
    llm_api_key: str = ""
    llm_base_url: str | None = None
    llm_model: str = "gpt-4o-mini"
    # Model used by the Writer agent only; defaults to ``llm_model``.
    llm_creative_model: str | None = None
    llm_timeout_s: float = 60.0
    llm_max_retries: int = 3

    # --- Pipeline -----------------------------------------------------------
    critic_threshold: float = Field(6.0, ge=0, le=10)
    max_revisions: int = Field(1, ge=0, le=3)
    writer_target_words: int = Field(700, ge=200, le=2000)

    # --- Film context -------------------------------------------------------
    wikipedia_lang: str = "en"
    # Wikimedia's User-Agent policy requires a contact (URL of the deployment or repo,
    # or an e-mail). Without it the Wikipedia API answers 403.
    wikipedia_contact: str = ""
    film_cache_ttl_hours: int = 24

    # --- Storage ------------------------------------------------------------
    database_url: str = "sqlite+aiosqlite:///./cineagent.db"

    # --- HTTP / public demo -------------------------------------------------
    cors_origins: list[str] = ["http://localhost:3000"]
    # Generations allowed per client IP over a sliding hour (0 = unlimited).
    rate_limit_per_hour: int = 5
    # Hard cap on generations per UTC day for the whole server (0 = unlimited).
    daily_generation_cap: int = 200
    # Read the client IP from X-Forwarded-For (set to true behind Render/Fly/etc.).
    trust_proxy: bool = False

    @property
    def creative_model(self) -> str:
        return self.llm_creative_model or self.llm_model

    @model_validator(mode="after")
    def _require_key(self) -> Settings:
        if self.llm_provider == "openai" and not self.llm_api_key and not self._is_local():
            raise ValueError(
                "LLM_API_KEY is required when LLM_PROVIDER=openai "
                "(or set LLM_PROVIDER=fake for an offline run)."
            )
        return self

    def _is_local(self) -> bool:
        url = self.llm_base_url or ""
        return "localhost" in url or "127.0.0.1" in url or "ollama" in url


@lru_cache
def get_settings() -> Settings:
    return Settings()
