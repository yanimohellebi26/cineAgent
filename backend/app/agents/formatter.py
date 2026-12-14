"""Output Formatter agent: assemble the final, frontend-ready result (no LLM call)."""

from __future__ import annotations

from typing import Any

from app.agents.catalog import DIRECTORS
from app.agents.common import Emit
from app.agents.state import MODE_LABELS, Mode, PipelineState


def split_title(draft: str) -> tuple[str, str]:
    first, _, rest = draft.partition("\n")
    if first.startswith("# "):
        return first[2:].strip() or "Alternate Ending", rest.strip()
    return "Alternate Ending", draft.strip()


def premise(state: PipelineState) -> str:
    mode = state["mode"]
    chosen = (state["analysis"].get("chosen_divergence") or "").strip().rstrip(".")
    where = f"“{chosen}”" if chosen else "the final act"
    if mode == Mode.BUTTERFLY:
        change = (state.get("butterfly_change") or "").strip().rstrip(".")
        return f"At {where}, one thing changes: {change}."
    if mode == Mode.GENRE_SWAP:
        return f"From {where}, the film turns into a {state.get('target_genre')}."
    director = DIRECTORS[state.get("director") or ""]
    return f"{director['name']} re-cuts the ending from {where}."


def build_result(state: PipelineState) -> dict[str, Any]:
    film = state["film"]
    headline, body = split_title(state["draft"])
    critiques = state.get("critiques") or []
    return {
        "headline": headline,
        "ending": body,
        "word_count": len(body.split()),
        "mode": str(state["mode"]),
        "mode_label": MODE_LABELS[state["mode"]],
        "premise": premise(state),
        "film": {
            "title": film["title"],
            "year": film.get("year", ""),
            "genre": film.get("genre", ""),
            "original_ending": film.get("original_ending", ""),
            "source": film.get("source", ""),
            "source_url": film.get("source_url", ""),
        },
        "divergence_points": state["analysis"].get("divergence_points", []),
        "scores": critiques[-1] if critiques else None,
        "score_history": [c["overall"] for c in critiques],
        "revisions": max(0, len(critiques) - 1),
    }


async def formatter(state: PipelineState, emit: Emit) -> tuple[dict[str, Any], str]:
    result = build_result(state)
    return {"result": result}, f"Formatted “{result['headline']}” ({result['word_count']} words)."
