"""Gemini on Vertex AI: endpoint, key handling, streaming and retries (mocked HTTP)."""

from __future__ import annotations

import json

import httpx
import pytest
from pydantic import ValidationError

from app.config import Settings
from app.services.llm import LLMError, VertexLLM, build_llm


def settings(**overrides) -> Settings:
    values = {"vertex_api_key": "test-key", "gemini_model": "gemini-test", **overrides}
    return Settings(_env_file=None, **values)


def answer(text: str, *, thought: str | None = None) -> dict:
    parts = ([{"text": thought, "thought": True}] if thought else []) + [{"text": text}]
    return {
        "candidates": [{"content": {"role": "model", "parts": parts}, "finishReason": "STOP"}],
        "usageMetadata": {"totalTokenCount": 12},
    }


def test_vertex_is_picked_when_only_a_vertex_key_is_set():
    assert settings().llm_provider == "vertex"
    assert isinstance(build_llm(settings()), VertexLLM)
    assert settings(llm_provider="fake").llm_provider == "fake"
    with pytest.raises(ValidationError, match="VERTEX_API_KEY is required"):
        Settings(_env_file=None, llm_provider="vertex")


async def test_complete_sends_the_key_in_a_header_and_skips_thoughts():
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=answer('{"ok": true}', thought="Let me think"))

    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    llm = VertexLLM(settings(vertex_project="demo", vertex_location="europe-west1"), http)

    assert await llm.complete(role="critic", system="be strict", user="rate") == '{"ok": true}'
    request = seen[0]
    assert str(request.url) == (
        "https://europe-west1-aiplatform.googleapis.com/v1/projects/demo/locations/"
        "europe-west1/publishers/google/models/gemini-test:generateContent"
    )
    assert "test-key" not in str(request.url)
    assert request.headers["x-goog-api-key"] == "test-key"
    body = json.loads(request.content)
    assert body["systemInstruction"]["parts"][0]["text"] == "be strict"
    assert llm.model_name == "gemini-test"


async def test_stream_reads_server_sent_events_on_the_express_endpoint():
    events = "".join(f"data: {json.dumps(answer(t))}\r\n\r\n" for t in ["# Title", "\n\nOnce"])

    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == (
            "https://aiplatform.googleapis.com/v1/publishers/google/models/"
            "gemini-test:streamGenerateContent?alt=sse"
        )
        return httpx.Response(200, text=events, headers={"content-type": "text/event-stream"})

    llm = VertexLLM(settings(), httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    pieces = [p async for p in llm.stream(role="writer", system="write", user="go")]
    assert "".join(pieces) == "# Title\n\nOnce"


async def test_transient_errors_are_retried_and_client_errors_are_not(monkeypatch):
    monkeypatch.setattr("app.services.llm.asyncio.sleep", _no_sleep)
    statuses = [503, 200]

    def flaky(_request: httpx.Request) -> httpx.Response:
        status = statuses.pop(0)
        return httpx.Response(status, json=answer("fine") if status == 200 else {})

    llm = VertexLLM(settings(), httpx.AsyncClient(transport=httpx.MockTransport(flaky)))
    assert await llm.complete(role="analyst", system="s", user="u") == "fine"

    def forbidden(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, json={"error": {"message": "denied"}})

    llm = VertexLLM(settings(), httpx.AsyncClient(transport=httpx.MockTransport(forbidden)))
    with pytest.raises(LLMError, match="HTTP 403"):
        await llm.complete(role="analyst", system="s", user="u")


async def _no_sleep(_seconds: float) -> None:
    return None
