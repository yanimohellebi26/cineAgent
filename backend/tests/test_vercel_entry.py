"""The Vercel entry point: keyless defaults and startup without an ASGI lifespan event."""

from __future__ import annotations

import importlib
import os
import sys
from unittest import mock

import httpx

import app.main
from app.config import get_settings
from app.services.demo_llm import DEMO_MODEL_NAME
from tests.conftest import FakeFilmSource

DEMO_UI = "https://cineagent-sigma.vercel.app"


class OfflineWikipedia(FakeFilmSource):
    def __init__(self, *_args, **_kwargs) -> None:
        super().__init__()

    async def aclose(self) -> None:
        pass


async def test_entry_runs_the_offline_demo_without_a_key_or_lifespan(tmp_path, monkeypatch):
    monkeypatch.setattr(app.main, "WikipediaClient", OfflineWikipedia)
    env = {"DATABASE_URL": f"sqlite+aiosqlite:///{tmp_path / 'vercel.db'}"}
    with mock.patch.dict(os.environ, env):
        os.environ.pop("LLM_API_KEY", None)
        os.environ.pop("LLM_PROVIDER", None)
        get_settings.cache_clear()
        sys.modules.pop("api.index", None)
        try:
            entry = importlib.import_module("api.index")
            assert os.environ["LLM_PROVIDER"] == "fake"
            # No lifespan_context here: the platform may not send lifespan events.
            transport = httpx.ASGITransport(app=entry.app)
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
                response = await http.get("/api/meta", headers={"Origin": DEMO_UI})
                meta = response.json()
                body = {"title": "The Matrix", "mode": "genre_swap", "target_genre": "comedy"}
                stream = (await http.post("/api/generations", json=body)).text
        finally:
            get_settings.cache_clear()
            sys.modules.pop("api.index", None)

    assert response.headers["access-control-allow-origin"] == DEMO_UI
    assert meta["offline"] is True
    assert meta["model"] == DEMO_MODEL_NAME
    assert "event: result" in stream
    assert "The Matrix, as a comedy" in stream
