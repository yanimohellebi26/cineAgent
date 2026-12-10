"""The LangGraph state machine that chains the agents.

    START → enrichment → analyst → writer → critic ─┬─→ formatter → END
                                       ↑            │
                                       └─ revise ───┘   (while score < threshold and
                                                         revisions remain)

Any agent that fails sets ``error`` and the graph stops at END.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass
from typing import Any

from langgraph.graph import END, START, StateGraph

from app.agents.analyst import make_analyst_agent
from app.agents.common import guarded
from app.agents.critic import make_critic_agent, needs_revision
from app.agents.enrichment import make_enrichment_agent
from app.agents.formatter import formatter
from app.agents.state import Mode, PipelineState
from app.agents.writer import make_writer_agent
from app.services.film_cache import FilmCache
from app.services.llm import LLM
from app.services.wikipedia import FilmSource

AGENTS = ("enrichment", "analyst", "writer", "critic", "formatter")


@dataclass(frozen=True)
class PipelineConfig:
    critic_threshold: float = 6.0
    max_revisions: int = 1
    writer_target_words: int = 700


def _then(next_node: str) -> Callable[[PipelineState], str]:
    def route(state: PipelineState) -> str:
        return END if state.get("error") else next_node

    return route


def build_graph(llm: LLM, source: FilmSource, cache: FilmCache, config: PipelineConfig):
    graph = StateGraph(PipelineState)
    graph.add_node("enrichment", guarded("enrichment", make_enrichment_agent(llm, source, cache)))
    graph.add_node("analyst", guarded("analyst", make_analyst_agent(llm)))
    graph.add_node("writer", guarded("writer", make_writer_agent(llm, config.writer_target_words)))
    graph.add_node(
        "critic",
        guarded("critic", make_critic_agent(llm, config.critic_threshold, config.max_revisions)),
    )
    graph.add_node("formatter", guarded("formatter", formatter))

    def after_critic(state: PipelineState) -> str:
        if state.get("error"):
            return END
        return "writer" if needs_revision(state, config.max_revisions) else "formatter"

    graph.add_edge(START, "enrichment")
    graph.add_conditional_edges("enrichment", _then("analyst"), ["analyst", END])
    graph.add_conditional_edges("analyst", _then("writer"), ["writer", END])
    graph.add_conditional_edges("writer", _then("critic"), ["critic", END])
    graph.add_conditional_edges("critic", after_critic, ["writer", "formatter", END])
    graph.add_edge("formatter", END)
    return graph.compile()


def initial_state(request: dict[str, Any]) -> PipelineState:
    return PipelineState(
        title=request["title"].strip(),
        mode=Mode(request["mode"]),
        director=request.get("director"),
        target_genre=request.get("target_genre"),
        butterfly_moment=request.get("butterfly_moment"),
        butterfly_change=request.get("butterfly_change"),
        user_synopsis=request.get("synopsis"),
        revision=0,
        critiques=[],
        steps=[],
        error=None,
    )


class Pipeline:
    """Runs the compiled graph and exposes its progress as a flat stream of events."""

    def __init__(
        self, llm: LLM, source: FilmSource, cache: FilmCache, config: PipelineConfig
    ) -> None:
        self.llm = llm
        self.config = config
        self.graph = build_graph(llm, source, cache, config)

    @property
    def model_name(self) -> str:
        return self.llm.model_name

    async def stream(self, request: dict[str, Any]) -> AsyncIterator[dict[str, Any]]:
        """Yield agent events (``step``, ``token``, ``source``), then one ``end`` event
        carrying the final state."""
        final: dict[str, Any] = {}
        async for mode, chunk in self.graph.astream(
            initial_state(request), stream_mode=["custom", "values"]
        ):
            if mode == "custom":
                yield chunk
            else:
                final = chunk
        yield {"type": "end", "state": final}

    async def run(self, request: dict[str, Any]) -> PipelineState:
        return await self.graph.ainvoke(initial_state(request))
