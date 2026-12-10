"""Context Enrichment agent: find the film and extract structured facts about it."""

from __future__ import annotations

import json
from typing import Any

from app.agents.common import AgentError, Emit, as_str, as_str_list
from app.agents.state import Character, FilmFacts, PipelineState
from app.services.film_cache import FilmCache
from app.services.llm import LLM, complete_json
from app.services.wikipedia import FilmLookupError, FilmSource

SYSTEM = """You are the Context Enrichment agent of CineAgent, a writers' room that \
reimagines film endings. You turn raw reference text about a film into structured facts.
Rules:
- Use only the source text. If something is not in it, leave the field empty.
- The synopsis covers the whole plot in 120-200 words, including the ending.
- original_ending describes how the film actually ends, in 2-4 sentences.
- List at most 6 characters, the most important first.
Answer with one JSON object with exactly these keys:
{"title": str, "year": str, "synopsis": str, "original_ending": str,
 "characters": [{"name": str, "role": str, "description": str}],
 "themes": [str], "genre": str, "tone": str}"""


def _characters(value: Any) -> list[Character]:
    if not isinstance(value, list):
        return []
    out: list[Character] = []
    for item in value[:6]:
        if isinstance(item, dict) and as_str(item.get("name")):
            out.append(
                Character(
                    name=as_str(item.get("name"), limit=80),
                    role=as_str(item.get("role"), limit=80),
                    description=as_str(item.get("description"), limit=300),
                )
            )
    return out


def facts_from_json(data: dict[str, Any], fallback_title: str) -> FilmFacts:
    facts = FilmFacts(
        title=as_str(data.get("title"), fallback_title, limit=200),
        year=as_str(data.get("year"), limit=10),
        synopsis=as_str(data.get("synopsis"), limit=3000),
        original_ending=as_str(data.get("original_ending"), limit=1500),
        characters=_characters(data.get("characters")),
        themes=as_str_list(data.get("themes"), limit=6),
        genre=as_str(data.get("genre"), limit=80),
        tone=as_str(data.get("tone"), limit=120),
    )
    if not facts["synopsis"]:
        raise AgentError("Could not extract a synopsis for this film.")
    return facts


def make_enrichment_agent(llm: LLM, source: FilmSource, cache: FilmCache):
    async def enrichment(state: PipelineState, emit: Emit) -> tuple[dict[str, Any], str]:
        title = state["title"]
        user_synopsis = state.get("user_synopsis")

        if user_synopsis:
            source_text = f"Title given by the user: {title}\n\nSynopsis:\n{user_synopsis}"
            origin, url = "user", ""
        else:
            cached = await cache.get(title)
            if cached:
                return {"film": cached}, f"Reused cached facts for {cached['title']}."
            try:
                page = await source.find_film(title)
            except FilmLookupError as exc:
                raise AgentError(str(exc)) from exc
            if page is None or not (page.plot or page.lead):
                raise AgentError(
                    f'Could not find a film called "{title}" on Wikipedia. '
                    "Check the title, or paste a short synopsis."
                )
            emit({"type": "source", "title": page.title, "url": page.url})
            source_text = f"Article: {page.title}\n\nIntroduction:\n{page.lead}"
            if page.plot:
                source_text += f"\n\nPlot:\n{page.plot}"
            origin, url = "wikipedia", page.url

        data = await complete_json(llm, role="enrichment", system=SYSTEM, user=source_text)
        facts = facts_from_json(data, title)
        facts["source"] = origin
        facts["source_url"] = url
        if origin == "wikipedia":
            await cache.put(title, facts)

        names = ", ".join(c["name"] for c in facts["characters"][:3]) or "no named characters"
        summary = f"{facts['title']} ({facts.get('year') or 'n.d.'}): {facts['genre']}; {names}."
        return {"film": facts}, summary

    return enrichment


def film_brief(film: FilmFacts) -> str:
    """Compact JSON of the film facts, reused in the other agents' prompts."""
    return json.dumps(
        {k: film.get(k) for k in ("title", "year", "genre", "tone", "themes", "characters")}
        | {"synopsis": film.get("synopsis"), "original_ending": film.get("original_ending")},
        ensure_ascii=False,
    )
