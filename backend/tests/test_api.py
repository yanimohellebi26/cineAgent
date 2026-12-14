"""HTTP API: SSE stream, validation, persistence and the per-IP quota."""

from __future__ import annotations

import json

import httpx
import pytest

from app.config import Settings
from app.main import create_app
from app.services.llm import FakeLLM
from tests.conftest import BUTTERFLY, FakeFilmSource


def parse_sse(body: str) -> list[tuple[str, dict]]:
    events = []
    for block in body.strip().split("\n\n"):
        lines = dict(line.split(": ", 1) for line in block.splitlines())
        events.append((lines["event"], json.loads(lines["data"])))
    return events


@pytest.fixture
async def client(tmp_path):
    settings = Settings(
        llm_provider="fake",
        database_url=f"sqlite+aiosqlite:///{tmp_path / 'test.db'}",
        rate_limit_per_hour=2,
    )
    app = create_app(settings, llm=FakeLLM(), film_source=FakeFilmSource())
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
            yield http


async def test_generation_streams_agent_events_then_result(client):
    response = await client.post("/api/generations", json=BUTTERFLY)

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    events = parse_sse(response.text)
    names = [name for name, _ in events]
    assert names[0] == "start"
    assert names[-1] == "result"
    assert "token" in names
    done = [d["agent"] for n, d in events if n == "step" and d["status"] == "done"]
    assert done == ["enrichment", "analyst", "writer", "critic", "formatter"]

    generation_id = events[0][1]["id"]
    stored = (await client.get(f"/api/generations/{generation_id}")).json()
    assert stored["status"] == "completed"
    assert stored["result"]["headline"] == "The Other Pill"
    recent = (await client.get("/api/generations")).json()
    assert [g["id"] for g in recent] == [generation_id]


async def test_unknown_film_ends_with_error_event_and_is_stored_as_failed(client):
    response = await client.post("/api/generations", json={**BUTTERFLY, "title": "Zzzz"})

    name, data = parse_sse(response.text)[-1]
    assert name == "error"
    assert "Could not find" in data["message"]
    stored = (await client.get(f"/api/generations/{data['id']}")).json()
    assert stored["status"] == "failed"


@pytest.mark.parametrize(
    "payload",
    [
        {"title": "  ", "mode": "butterfly", "butterfly_change": "x"},
        {"title": "Alien", "mode": "butterfly"},
        {"title": "Alien", "mode": "genre_swap", "target_genre": "opera"},
        {"title": "Alien", "mode": "director_cut", "director": "spielberg"},
        {"title": "Alien", "mode": "unknown"},
    ],
)
async def test_invalid_requests_are_rejected_before_any_agent_runs(client, payload):
    response = await client.post("/api/generations", json=payload)
    assert response.status_code == 422


async def test_per_ip_quota_returns_429_with_retry_after(client):
    for _ in range(2):
        assert (await client.post("/api/generations", json=BUTTERFLY)).status_code == 200
    response = await client.post("/api/generations", json=BUTTERFLY)

    assert response.status_code == 429
    assert int(response.headers["retry-after"]) > 0
    meta = (await client.get("/api/meta")).json()
    assert meta["limits"] == {"per_hour": 2, "remaining": 0}


async def test_quota_behind_a_proxy_ignores_spoofed_forwarded_for(tmp_path):
    settings = Settings(
        llm_provider="fake",
        database_url=f"sqlite+aiosqlite:///{tmp_path / 'proxy.db'}",
        rate_limit_per_hour=1,
        trust_proxy=True,
    )
    app = create_app(settings, llm=FakeLLM(), film_source=FakeFilmSource())
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:

            async def post(forwarded: str) -> int:
                headers = {"X-Forwarded-For": forwarded}
                response = await http.post("/api/generations", json=BUTTERFLY, headers=headers)
                return response.status_code

            assert await post("9.9.9.9") == 200
            # same real client (appended by the proxy), new fake address in front
            assert await post("1.2.3.4, 9.9.9.9") == 429
            assert await post("5.5.5.5") == 200  # another real client


async def test_meta_lists_modes_directors_and_genres(client):
    meta = (await client.get("/api/meta")).json()
    assert [m["id"] for m in meta["modes"]] == ["butterfly", "genre_swap", "director_cut"]
    assert len(meta["directors"]) == 8
    assert "film noir" in meta["genres"]
    assert meta["model"] == "fake-llm (offline)"
    assert meta["offline"] is True


async def test_recorded_examples_are_listed_and_served_by_id(client):
    examples = (await client.get("/api/examples")).json()
    assert {e["title"] for e in examples} == {"The Matrix", "Titanic", "Spirited Away"}
    assert all(e["model"] and "fake" not in e["model"] for e in examples)

    stored = (await client.get(f"/api/generations/{examples[0]['id']}")).json()
    assert stored["status"] == "completed"
    assert stored["result"]["word_count"] > 300
    assert [s["agent"] for s in stored["steps"]][-1] == "formatter"
