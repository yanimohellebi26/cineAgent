"""Story Analyst agent: map the narrative and plan the alternate ending for the chosen mode."""

from __future__ import annotations

from typing import Any

from app.agents.catalog import DIRECTORS
from app.agents.common import AgentError, Emit, as_str, as_str_list
from app.agents.enrichment import film_brief
from app.agents.state import Analysis, DivergencePoint, Mode, PipelineState
from app.services.llm import LLM, complete_json

SYSTEM = """You are the Story Analyst agent of CineAgent, a writers' room that reimagines \
film endings. You read the facts about a film, map its structure, and write a precise plan \
that the Writer agent will follow. Be concrete: name characters, places and objects.
Answer with one JSON object with exactly these keys:
{"acts": [str, str, str],
 "divergence_points": [{"moment": str, "original_outcome": str, "what_if": str}],
 "chosen_divergence": str,
 "plan": str}
- acts: one sentence per act of the original film.
- divergence_points: 3 to 5 moments where the story could have gone another way.
- chosen_divergence: the moment the alternate ending branches from (see the task).
- plan: 4 to 6 numbered beats, 150 words at most, for the alternate ending."""


def mode_task(state: PipelineState) -> str:
    mode = state["mode"]
    if mode == Mode.BUTTERFLY:
        change = state.get("butterfly_change") or ""
        moment = state.get("butterfly_moment")
        where = (
            f'The change happens at this moment: "{moment}".'
            if moment
            else "Pick the moment where this change fits best and use it as chosen_divergence."
        )
        return (
            f'Mode: Butterfly Effect. One thing changes: "{change}". {where}\n'
            "In the plan, follow the chain of consequences from that moment to a new ending. "
            "Each beat must be caused by the previous one."
        )
    if mode == Mode.GENRE_SWAP:
        genre = state.get("target_genre") or ""
        return (
            f"Mode: Genre Swap. Rewrite the final act as a {genre}.\n"
            "chosen_divergence is where the final act starts. In the plan, say what must "
            f"change (tone, stakes, imagery, resolution) to make it a true {genre}, and what "
            "stays the same (characters, their goals, the core conflict)."
        )
    director = DIRECTORS[state.get("director") or ""]
    return (
        f"Mode: Director's Cut by {director['name']}.\nTheir signature: {director['style']}\n"
        "chosen_divergence is the point from which this director would re-cut the ending. "
        "In the plan, apply three or four of their signature techniques to specific scenes."
    )


def _divergences(value: Any) -> list[DivergencePoint]:
    if not isinstance(value, list):
        return []
    points: list[DivergencePoint] = []
    for item in value[:5]:
        if isinstance(item, dict) and as_str(item.get("moment")):
            points.append(
                DivergencePoint(
                    moment=as_str(item.get("moment"), limit=300),
                    original_outcome=as_str(item.get("original_outcome"), limit=300),
                    what_if=as_str(item.get("what_if"), limit=300),
                )
            )
    return points


def make_analyst_agent(llm: LLM):
    async def analyst(state: PipelineState, emit: Emit) -> tuple[dict[str, Any], str]:
        user = f"Film facts (JSON):\n{film_brief(state['film'])}\n\nTask:\n{mode_task(state)}"
        data = await complete_json(llm, role="analyst", system=SYSTEM, user=user)
        analysis = Analysis(
            acts=as_str_list(data.get("acts"), limit=3),
            divergence_points=_divergences(data.get("divergence_points")),
            chosen_divergence=as_str(
                state.get("butterfly_moment") or data.get("chosen_divergence"), limit=500
            ),
            plan=as_str(data.get("plan"), limit=2000),
        )
        if not analysis["plan"]:
            raise AgentError("The Story Analyst returned an empty plan.")
        count = len(analysis["divergence_points"])
        summary = (
            f"{count} divergence point{'' if count == 1 else 's'}; "
            f"branching at: {analysis['chosen_divergence'].rstrip('.') or 'final act'}."
        )
        return {"analysis": analysis}, summary

    return analyst
