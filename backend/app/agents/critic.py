"""Critic agent: score the draft on four axes and give the Writer actionable feedback."""

from __future__ import annotations

from typing import Any

from app.agents.common import Emit, as_score, as_str, as_str_list
from app.agents.enrichment import film_brief
from app.agents.state import Critique, PipelineState
from app.agents.writer import mode_brief
from app.services.llm import LLM, complete_json

WEIGHTS = {"coherence": 0.30, "creativity": 0.25, "fidelity": 0.25, "surprise": 0.20}

SYSTEM = """You are the Critic agent of CineAgent, a demanding script editor. You score an \
alternate film ending from 0 to 10 on four axes:
- coherence: does the ending follow logically from the branching point and the brief?
- creativity: is it original rather than a cliché?
- fidelity: do the characters act like themselves?
- surprise: does it subvert expectations in a meaningful way?
Use the whole scale; 6 means acceptable, 8 means strong, 10 is rare.
Answer with one JSON object with exactly these keys:
{"coherence": number, "creativity": number, "fidelity": number, "surprise": number,
 "feedback": str, "plot_holes": [str]}
- feedback: 2-3 sentences the writer can act on.
- plot_holes: logical inconsistencies, empty list if none."""


def overall_score(scores: dict[str, float]) -> float:
    """Weighted mean computed here rather than trusting the model's arithmetic."""
    return round(sum(scores[axis] * weight for axis, weight in WEIGHTS.items()), 1)


def critique_from_json(data: dict[str, Any], threshold: float) -> Critique:
    scores = {axis: as_score(data.get(axis)) for axis in WEIGHTS}
    overall = overall_score(scores)
    return Critique(
        coherence=scores["coherence"],
        creativity=scores["creativity"],
        fidelity=scores["fidelity"],
        surprise=scores["surprise"],
        overall=overall,
        feedback=as_str(data.get("feedback"), limit=800),
        plot_holes=as_str_list(data.get("plot_holes"), limit=6),
        passed=overall >= threshold,
    )


def needs_revision(state: PipelineState, max_revisions: int) -> bool:
    """Route after the critic: rewrite while the draft fails and revisions remain."""
    critiques = state.get("critiques") or []
    return bool(critiques) and not critiques[-1]["passed"] and len(critiques) <= max_revisions


def make_critic_agent(llm: LLM, threshold: float, max_revisions: int):
    async def critic(state: PipelineState, emit: Emit) -> tuple[dict[str, Any], str]:
        user = (
            f"Film facts (JSON):\n{film_brief(state['film'])}\n\n"
            f"Brief: {mode_brief(state)}\n"
            f"Branching point: {state['analysis'].get('chosen_divergence') or 'final act'}\n\n"
            f"Alternate ending to review:\n{state['draft']}"
        )
        data = await complete_json(llm, role="critic", system=SYSTEM, user=user)
        critique = critique_from_json(data, threshold)
        if critique["passed"]:
            verdict = "passes"
        elif len(state.get("critiques") or []) < max_revisions:
            verdict = f"below {threshold:g}, asks for a revision"
        else:
            verdict = f"below {threshold:g}, no revision left"
        summary = f"Overall {critique['overall']}/10, {verdict}."
        return {"critique": critique, "critiques": [critique]}, summary

    return critic
