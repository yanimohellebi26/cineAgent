"""LLM layer: JSON extraction and the OpenAI-compatible client (mocked HTTP)."""

from __future__ import annotations

import json

import httpx
import pytest

from app.config import Settings
from app.services.llm import ChatLLM, FakeLLM, LLMError, complete_json, parse_json_object


@pytest.mark.parametrize(
    "answer",
    [
        '{"a": 1}',
        '```json\n{"a": 1}\n```',
        'Sure! Here is the JSON:\n{"a": 1}\nHope it helps.',
    ],
)
def test_parse_json_object_tolerates_fences_and_prose(answer):
    assert parse_json_object(answer) == {"a": 1}


@pytest.mark.parametrize("answer", ["no json here", '{"a": 1,,}', "[1, 2]"])
def test_parse_json_object_rejects_unusable_answers(answer):
    with pytest.raises(LLMError):
        parse_json_object(answer)


async def test_complete_json_retries_once_with_a_reminder():
    llm = FakeLLM({"critic": ["I think it's great!", '{"coherence": 7}']})
    assert await complete_json(llm, role="critic", system="s", user="u") == {"coherence": 7}
    assert "single valid JSON object" in llm.calls[1]["user"]


# --- ChatLLM against a fake OpenAI-compatible server ----------------------------------


def completion(content: str) -> dict:
    return {
        "id": "x",
        "object": "chat.completion",
        "created": 0,
        "model": "test-model",
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": content},
                "finish_reason": "stop",
            }
        ],
        "usage": {"prompt_tokens": 5, "completion_tokens": 3, "total_tokens": 8},
    }


def stream_body(pieces: list[str]) -> bytes:
    chunks = [
        {
            "id": "x",
            "object": "chat.completion.chunk",
            "created": 0,
            "model": "test-model",
            "choices": [{"index": 0, "delta": {"content": p}, "finish_reason": None}],
        }
        for p in pieces
    ]
    lines = [f"data: {json.dumps(c)}\n\n" for c in chunks] + ["data: [DONE]\n\n"]
    return "".join(lines).encode()


@pytest.fixture
def server():
    seen: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        seen.append({"url": str(request.url), "auth": request.headers["authorization"], **body})
        if body.get("stream"):
            return httpx.Response(
                200,
                content=stream_body(["# Title", "\n\nOnce", " upon"]),
                headers={"content-type": "text/event-stream"},
            )
        return httpx.Response(200, json=completion('{"ok": true}'))

    return seen, httpx.AsyncClient(transport=httpx.MockTransport(handler))


def chat_llm(http_client) -> ChatLLM:
    settings = Settings(
        _env_file=None,
        llm_api_key="sk-test",
        llm_base_url="https://llm.example/v1",
        llm_model="cheap-model",
        llm_creative_model="creative-model",
    )
    return ChatLLM(settings, http_client=http_client)


async def test_chat_llm_complete_uses_configured_endpoint_and_model(server):
    seen, http_client = server
    llm = chat_llm(http_client)

    answer = await llm.complete(role="critic", system="be strict", user="rate this")

    assert json.loads(answer) == {"ok": True}
    request = seen[0]
    assert request["url"] == "https://llm.example/v1/chat/completions"
    assert request["auth"] == "Bearer sk-test"
    assert request["model"] == "cheap-model"
    assert [m["role"] for m in request["messages"]] == ["system", "user"]
    assert llm.model_name == "cheap-model + creative-model"


async def test_chat_llm_stream_uses_the_creative_model(server):
    seen, http_client = server
    llm = chat_llm(http_client)

    pieces = [p async for p in llm.stream(role="writer", system="write", user="go")]

    assert "".join(pieces) == "# Title\n\nOnce upon"
    assert seen[0]["model"] == "creative-model"
    assert seen[0]["stream"] is True
