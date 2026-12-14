"""LLM access for the agents.

Agents depend on the small :class:`LLM` protocol, not on a vendor SDK. The production
implementation wraps LangChain's ``ChatOpenAI``, which speaks to any OpenAI-compatible
endpoint, so switching to a cheaper provider is a matter of ``LLM_BASE_URL`` and
``LLM_MODEL``. :class:`FakeLLM` is a deterministic offline stand-in for tests and demos.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
import time
from collections.abc import AsyncIterator, Callable
from typing import Any, Protocol

from app.config import Settings

log = logging.getLogger(__name__)


class LLMError(RuntimeError):
    """Raised when the model cannot produce a usable answer."""


class LLM(Protocol):
    @property
    def model_name(self) -> str: ...

    async def complete(self, *, role: str, system: str, user: str) -> str:
        """Return the full answer (analytical calls, low temperature)."""
        ...

    def stream(self, *, role: str, system: str, user: str) -> AsyncIterator[str]:
        """Yield the answer chunk by chunk (creative calls, higher temperature)."""
        ...


# --------------------------------------------------------------------------------------
# JSON helpers
# --------------------------------------------------------------------------------------

_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.MULTILINE)


def parse_json_object(text: str) -> dict[str, Any]:
    """Extract the first JSON object from a model answer (tolerates code fences and prose)."""
    cleaned = _FENCE.sub("", text.strip())
    try:
        value = json.loads(cleaned)
    except json.JSONDecodeError:
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start == -1 or end <= start:
            raise LLMError(f"model did not return JSON: {text[:200]!r}") from None
        try:
            value = json.loads(cleaned[start : end + 1])
        except json.JSONDecodeError as exc:
            raise LLMError(f"model returned malformed JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise LLMError("model returned JSON that is not an object")
    return value


async def complete_json(llm: LLM, *, role: str, system: str, user: str) -> dict[str, Any]:
    """Ask for a JSON object; retry once with a reminder if the first answer is not JSON."""
    answer = await llm.complete(role=role, system=system, user=user)
    try:
        return parse_json_object(answer)
    except LLMError:
        log.warning("%s: non-JSON answer, retrying once", role)
        reminder = user + "\n\nAnswer with a single valid JSON object and nothing else."
        return parse_json_object(await llm.complete(role=role, system=system, user=reminder))


# --------------------------------------------------------------------------------------
# OpenAI-compatible implementation (LangChain)
# --------------------------------------------------------------------------------------


class ChatLLM:
    """Two ChatOpenAI clients: a precise one for analysis, a creative one for the Writer."""

    def __init__(self, settings: Settings, http_client: Any = None) -> None:
        from langchain_openai import ChatOpenAI

        common: dict[str, Any] = {
            "api_key": settings.llm_api_key or "not-needed",
            "base_url": settings.llm_base_url,
            "timeout": settings.llm_timeout_s,
            "max_retries": settings.llm_max_retries,
        }
        if http_client is not None:  # tests: an httpx.AsyncClient with a mock transport
            common["http_async_client"] = http_client
        self._precise = ChatOpenAI(model=settings.llm_model, temperature=0.2, **common)
        self._creative = ChatOpenAI(
            model=settings.creative_model, temperature=0.9, max_tokens=2500, **common
        )
        self._name = settings.llm_model
        if settings.creative_model != settings.llm_model:
            self._name = f"{settings.llm_model} + {settings.creative_model}"

    @property
    def model_name(self) -> str:
        return self._name

    async def complete(self, *, role: str, system: str, user: str) -> str:
        started = time.perf_counter()
        message = await self._precise.ainvoke([("system", system), ("human", user)])
        _log_call(role, started, getattr(message, "usage_metadata", None))
        return _text(message.content)

    async def stream(self, *, role: str, system: str, user: str) -> AsyncIterator[str]:
        started = time.perf_counter()
        async for chunk in self._creative.astream([("system", system), ("human", user)]):
            text = _text(chunk.content)
            if text:
                yield text
        _log_call(role, started, None)


def _text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):  # content blocks
        return "".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in content)
    return str(content)


def _log_call(role: str, started: float, usage: Any) -> None:
    elapsed = int((time.perf_counter() - started) * 1000)
    tokens = usage.get("total_tokens") if isinstance(usage, dict) else None
    log.info("llm call role=%s latency_ms=%d tokens=%s", role, elapsed, tokens)


# --------------------------------------------------------------------------------------
# Gemini on Vertex AI (REST, API key)
# --------------------------------------------------------------------------------------


class VertexLLM:
    """Gemini through the Vertex AI REST API, authenticated with an API key.

    The key travels in the ``x-goog-api-key`` header, never in the URL, so it cannot end
    up in request logs. Transient errors (429, 5xx, timeouts) are retried with backoff.
    """

    RETRYABLE = {429, 500, 502, 503, 504}

    def __init__(self, settings: Settings, http_client: Any = None) -> None:
        import httpx

        model, location = settings.gemini_model, settings.vertex_location or "global"
        host = "aiplatform.googleapis.com"
        if location != "global":
            host = f"{location}-{host}"
        path = f"publishers/google/models/{model}"
        if settings.vertex_project:
            path = f"projects/{settings.vertex_project}/locations/{location}/{path}"
        self._base = f"https://{host}/v1/{path}"
        self._http = http_client or httpx.AsyncClient(timeout=settings.llm_timeout_s)
        self._headers = {"x-goog-api-key": settings.vertex_api_key}
        self._retries = settings.llm_max_retries
        self._name = model

    @property
    def model_name(self) -> str:
        return self._name

    @staticmethod
    def _body(system: str, user: str, temperature: float) -> dict[str, Any]:
        return {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {"temperature": temperature, "maxOutputTokens": 8192},
        }

    @staticmethod
    def _chunk_text(payload: dict[str, Any]) -> str:
        candidates = payload.get("candidates") or [{}]
        parts = (candidates[0].get("content") or {}).get("parts") or []
        return "".join(p.get("text", "") for p in parts if not p.get("thought"))

    async def _send(self, method: str, body: dict[str, Any], *, stream: bool = False) -> Any:
        import httpx

        url = f"{self._base}:{method}" + ("?alt=sse" if stream else "")
        for attempt in range(self._retries + 1):
            try:
                request = self._http.build_request("POST", url, json=body, headers=self._headers)
                response = await self._http.send(request, stream=stream)
            except httpx.TransportError as exc:
                if attempt == self._retries:
                    raise LLMError(f"Vertex AI unreachable: {type(exc).__name__}") from exc
            else:
                if response.status_code < 400:
                    return response
                if stream:
                    await response.aread()
                if response.status_code not in self.RETRYABLE or attempt == self._retries:
                    raise LLMError(
                        f"Vertex AI answered HTTP {response.status_code}: {response.text[:300]}"
                    )
            await asyncio.sleep(min(2**attempt, 20))
        raise LLMError("Vertex AI: retries exhausted")  # pragma: no cover

    async def complete(self, *, role: str, system: str, user: str) -> str:
        started = time.perf_counter()
        response = await self._send("generateContent", self._body(system, user, 0.2))
        payload = response.json()
        text = self._chunk_text(payload)
        usage = payload.get("usageMetadata") or {}
        _log_call(role, started, {"total_tokens": usage.get("totalTokenCount")})
        if not text:
            reason = (payload.get("candidates") or [{}])[0].get("finishReason")
            raise LLMError(f"Vertex AI returned no text (finishReason={reason})")
        return text

    async def stream(self, *, role: str, system: str, user: str) -> AsyncIterator[str]:
        started = time.perf_counter()
        response = await self._send(
            "streamGenerateContent", self._body(system, user, 0.9), stream=True
        )
        try:
            async for line in response.aiter_lines():
                if line.startswith("data:"):
                    text = self._chunk_text(json.loads(line[5:]))
                    if text:
                        yield text
        finally:
            await response.aclose()
        _log_call(role, started, None)


# --------------------------------------------------------------------------------------
# Offline implementation
# --------------------------------------------------------------------------------------

Responder = Callable[[str, str], str]


class FakeLLM:
    """Deterministic LLM. Answers are chosen by agent ``role``.

    ``script`` maps a role to either a string, a list of strings (consumed in order, the
    last one repeats) or a callable ``(system, user) -> str``. Calls are recorded in
    ``calls`` so tests can assert on the prompts each agent sent.
    """

    def __init__(
        self, script: dict[str, Any] | None = None, *, name: str = "fake-llm (offline)"
    ) -> None:
        self._script = {**default_fake_script(), **(script or {})}
        self._name = name
        self.calls: list[dict[str, str]] = []

    @property
    def model_name(self) -> str:
        return self._name

    def _answer(self, role: str, system: str, user: str) -> str:
        self.calls.append({"role": role, "system": system, "user": user})
        entry = self._script.get(role)
        if entry is None:
            raise LLMError(f"FakeLLM has no answer for role {role!r}")
        if isinstance(entry, Exception):
            raise entry
        if callable(entry):
            return entry(system, user)
        if isinstance(entry, list):
            index = sum(1 for c in self.calls if c["role"] == role) - 1
            return entry[min(index, len(entry) - 1)]
        return str(entry)

    async def complete(self, *, role: str, system: str, user: str) -> str:
        return self._answer(role, system, user)

    async def stream(self, *, role: str, system: str, user: str) -> AsyncIterator[str]:
        text = self._answer(role, system, user)
        for word in re.findall(r"\S+\s*", text):
            yield word


def _fake_enrichment(_system: str, user: str) -> str:
    """Echo the requested title so offline runs stay readable."""
    match = re.search(r"^(?:Article|Title given by the user): (.+)$", user, re.MULTILINE)
    title = match.group(1).strip() if match else _FAKE_FILM["title"]
    return json.dumps({**_FAKE_FILM, "title": title})


_FAKE_FILM: dict[str, Any] = {
    "title": "Sample Film",
    "year": "1999",
    "synopsis": "A hacker learns that reality is a simulation and joins a rebellion.",
    "original_ending": "The hero accepts his role and defeats the agents.",
    "characters": [
        {"name": "Neo", "role": "protagonist", "description": "A hacker."},
        {"name": "Trinity", "role": "ally", "description": "A rebel."},
    ],
    "themes": ["choice", "reality"],
    "genre": "science fiction",
    "tone": "dark, kinetic",
}


def default_fake_script() -> dict[str, Any]:
    return {
        "enrichment": _fake_enrichment,
        "analyst": json.dumps(
            {
                "acts": ["Setup.", "Confrontation.", "Resolution."],
                "divergence_points": [
                    {
                        "moment": "The pill choice",
                        "original_outcome": "He takes the red pill.",
                        "what_if": "He takes the blue pill.",
                    }
                ],
                "chosen_divergence": "The pill choice",
                "plan": "Follow the consequences of the change through the final act.",
            }
        ),
        "writer": "# The Other Pill\n\nNeo wakes up in his bed. The city hums as always.\n\n"
        "Weeks later he still dreams of a door he never opened.",
        "critic": json.dumps(
            {
                "coherence": 8,
                "creativity": 7,
                "fidelity": 8,
                "surprise": 6,
                "feedback": "Solid. Sharpen the final image.",
                "plot_holes": [],
            }
        ),
    }


def build_llm(settings: Settings) -> LLM:
    if settings.llm_provider == "fake":
        from app.services.demo_llm import DEMO_MODEL_NAME, demo_script

        return FakeLLM(demo_script(), name=DEMO_MODEL_NAME)
    if settings.llm_provider == "vertex":
        return VertexLLM(settings)
    return ChatLLM(settings)
