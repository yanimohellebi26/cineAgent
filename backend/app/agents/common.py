"""Helpers shared by the agents: errors, event emission, tolerant coercion of LLM JSON."""

from __future__ import annotations

import logging
import time
from collections.abc import Awaitable, Callable
from typing import Any

from app.agents.state import PipelineState, Step
from app.services.llm import LLMError

log = logging.getLogger(__name__)

Emit = Callable[[dict[str, Any]], None]
AgentFn = Callable[[PipelineState, Emit], Awaitable[tuple[dict[str, Any], str]]]


class AgentError(RuntimeError):
    """An expected failure whose message can be shown to the user as is."""


def _no_op(_: dict[str, Any]) -> None:
    return None


def current_emitter() -> Emit:
    """LangGraph's custom stream writer when running inside the graph, else a no-op."""
    try:
        from langgraph.config import get_stream_writer

        return get_stream_writer()
    except Exception:  # called outside a graph run (unit tests)
        return _no_op


def guarded(name: str, fn: AgentFn) -> Callable[[PipelineState], Awaitable[dict[str, Any]]]:
    """Wrap an agent: emit start/done events, time it, turn exceptions into an error state."""

    async def node(state: PipelineState) -> dict[str, Any]:
        emit = current_emitter()
        revision = len(state.get("critiques", []))
        emit({"type": "step", "agent": name, "status": "started", "revision": revision})
        started = time.perf_counter()
        try:
            update, summary = await fn(state, emit)
        except (AgentError, LLMError) as exc:
            return _failure(emit, name, str(exc), started)
        except Exception as exc:  # provider/network errors: do not leak details to clients
            log.exception("agent %s failed", name)
            return _failure(emit, name, f"The {name} agent failed ({type(exc).__name__}).", started)
        elapsed = int((time.perf_counter() - started) * 1000)
        emit(
            {
                "type": "step",
                "agent": name,
                "status": "done",
                "summary": summary,
                "duration_ms": elapsed,
                "revision": revision,
            }
        )
        step = Step(agent=name, summary=summary, duration_ms=elapsed)
        return {**update, "steps": [step]}

    node.__name__ = f"{name}_node"
    return node


def _failure(emit: Emit, name: str, message: str, started: float) -> dict[str, Any]:
    elapsed = int((time.perf_counter() - started) * 1000)
    emit({"type": "step", "agent": name, "status": "failed", "summary": message})
    return {"error": message, "steps": [Step(agent=name, summary=message, duration_ms=elapsed)]}


# --- coercion of model output ---------------------------------------------------------


def as_str(value: Any, default: str = "", limit: int = 4000) -> str:
    if value is None:
        return default
    text = value if isinstance(value, str) else str(value)
    return text.strip()[:limit] or default


def as_str_list(value: Any, limit: int = 10) -> list[str]:
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        return []
    return [s for s in (as_str(v, limit=500) for v in value) if s][:limit]


def as_score(value: Any) -> float:
    try:
        score = float(value)
    except (TypeError, ValueError):
        return 0.0
    return round(min(10.0, max(0.0, score)), 1)
