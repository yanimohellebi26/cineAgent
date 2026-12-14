"""Configuration: .env.example stays complete and loadable."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.config import Settings

ENV_EXAMPLE = Path(__file__).resolve().parents[1] / ".env.example"


def test_env_example_documents_every_setting():
    documented = set(re.findall(r"^([A-Z_]+)=", ENV_EXAMPLE.read_text(), re.MULTILINE))
    expected = {name.upper() for name in Settings.model_fields}
    assert documented == expected


def test_env_example_loads_and_empty_values_fall_back_to_defaults():
    settings = Settings(_env_file=ENV_EXAMPLE)
    assert settings.llm_base_url is None
    assert settings.creative_model == settings.llm_model
    assert settings.cors_origins == ["http://localhost:3000"]


def test_real_provider_requires_an_api_key(monkeypatch):
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    with pytest.raises(ValidationError, match="LLM_API_KEY is required"):
        Settings(_env_file=None, llm_provider="openai")
    # a local OpenAI-compatible server (Ollama) needs no key
    Settings(_env_file=None, llm_provider="openai", llm_base_url="http://localhost:11434/v1")
