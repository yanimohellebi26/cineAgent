"""Writer agent: write (or revise) the alternate ending, streaming it token by token."""

from __future__ import annotations

import re
from typing import Any

from app.agents.catalog import DIRECTORS
from app.agents.common import AgentError, Emit
from app.agents.enrichment import film_brief
from app.agents.state import Mode, PipelineState
from app.services.llm import LLM

SYSTEM = """You are the Writer agent of CineAgent, a writers' room that reimagines film \
endings. You write the alternate ending as vivid prose fiction.
Rules:
- About {words} words, in English, present tense, cinematic and concrete.
- The first line is a title for this ending: "# <title>". Then the prose, in paragraphs.
- Stay true to who the characters are, even when events change.
- Follow the analyst's plan; you may improve on it but not ignore it.
- No preamble, no notes, no headings other than the title."""


def mode_brief(state: PipelineState) -> str:
    mode = state["mode"]
    if mode == Mode.BUTTERFLY:
        return f'Butterfly Effect. The one change: "{state.get("butterfly_change")}".'
    if mode == Mode.GENRE_SWAP:
        return f"Genre Swap. The ending becomes a {state.get('target_genre')}."
    director = DIRECTORS[state.get("director") or ""]
    return f"Director's Cut by {director['name']}. Style: {director['style']}"


def build_prompt(state: PipelineState) -> str:
    analysis = state["analysis"]
    parts = [
        f"Film facts (JSON):\n{film_brief(state['film'])}",
        f"Mode: {mode_brief(state)}",
        f"Branching point: {analysis.get('chosen_divergence') or 'the final act'}",
        f"Analyst's plan:\n{analysis.get('plan')}",
    ]
    critiques = state.get("critiques") or []
    if critiques and state.get("draft"):
        last = critiques[-1]
        holes = "\n".join(f"- {h}" for h in last["plot_holes"]) or "- none listed"
        parts += [
            f"Your previous draft:\n{state['draft']}",
            f"The Critic scored it {last['overall']}/10. Feedback: {last['feedback']}\n"
            f"Plot holes:\n{holes}",
            "Write a revised version that fixes these points. Output the full ending again.",
        ]
    else:
        parts.append("Write the alternate ending now.")
    return "\n\n".join(parts)


def clean_draft(text: str) -> str:
    """Normalise whitespace and make sure the draft starts with a '# title' line."""
    text = re.sub(r"\n{3,}", "\n\n", text.strip())
    if not text:
        raise AgentError("The Writer returned an empty ending.")
    if not text.startswith("# "):
        text = "# Alternate Ending\n\n" + text
    return text


def make_writer_agent(llm: LLM, target_words: int):
    async def writer(state: PipelineState, emit: Emit) -> tuple[dict[str, Any], str]:
        revision = len(state.get("critiques") or [])
        chunks: list[str] = []
        async for chunk in llm.stream(
            role="writer", system=SYSTEM.format(words=target_words), user=build_prompt(state)
        ):
            chunks.append(chunk)
            emit({"type": "token", "text": chunk, "revision": revision})
        draft = clean_draft("".join(chunks))
        words = len(draft.split())
        verb = "Revised" if revision else "Wrote"
        summary = f"{verb} draft {revision + 1} ({words} words)."
        return {"draft": draft, "revision": revision}, summary

    return writer
