"""Film lookup on Wikipedia (no API key needed).

Finds the article of a film and returns its lead section and its plot section as plain
text. The Context Enrichment agent turns that raw text into structured facts.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import Protocol

import httpx

log = logging.getLogger(__name__)

USER_AGENT = "CineAgent/0.1 (open-source demo; alternate film endings)"
POLICY_URL = "https://meta.wikimedia.org/wiki/User-Agent_policy"
PLOT_HEADINGS = ("plot", "synopsis", "story", "plot summary", "premise")
MAX_PLOT_CHARS = 7000
MAX_LEAD_CHARS = 1500


@dataclass(frozen=True)
class FilmPage:
    title: str
    url: str
    lead: str
    plot: str


class FilmLookupError(RuntimeError):
    """The film source could not be queried (as opposed to: the film does not exist)."""


class FilmSource(Protocol):
    async def find_film(self, title: str) -> FilmPage | None: ...


def user_agent(contact: str = "") -> str:
    """Wikimedia rejects API clients whose User-Agent carries no contact (URL or e-mail)."""
    return f"{USER_AGENT[:-1]}; {contact})" if contact else USER_AGENT


_HEADING = re.compile(r"^(==+)\s*(.+?)\s*\1\s*$", re.MULTILINE)


def split_sections(extract: str) -> tuple[str, dict[str, str]]:
    """Split a plain-text extract into (lead, {lowercased level-2 heading: body})."""
    matches = list(_HEADING.finditer(extract))
    lead = extract[: matches[0].start()].strip() if matches else extract.strip()
    sections: dict[str, str] = {}
    for i, match in enumerate(matches):
        if len(match.group(1)) != 2:  # keep only level-2 headings; subsections stay inside
            continue
        end = len(extract)
        for nxt in matches[i + 1 :]:
            if len(nxt.group(1)) == 2:
                end = nxt.start()
                break
        body = _HEADING.sub("", extract[match.end() : end]).strip()
        sections[match.group(2).strip().lower()] = body
    return lead, sections


def pick_plot(sections: dict[str, str]) -> str:
    for heading in PLOT_HEADINGS:
        if sections.get(heading):
            return sections[heading]
    return ""


def _looks_like_film(title: str, snippet: str) -> bool:
    text = f"{title} {snippet}".lower()
    return "film" in text or "movie" in text or "animated" in text


class WikipediaClient:
    def __init__(
        self, lang: str = "en", contact: str = "", client: httpx.AsyncClient | None = None
    ) -> None:
        self._api = f"https://{lang}.wikipedia.org/w/api.php"
        self._client = client or httpx.AsyncClient(
            timeout=15.0, headers={"User-Agent": user_agent(contact)}, follow_redirects=True
        )

    async def aclose(self) -> None:
        await self._client.aclose()

    async def _get(self, **params: str | int) -> dict:
        try:
            response = await self._client.get(
                self._api, params={"format": "json", "formatversion": 2, **params}
            )
        except httpx.HTTPError as exc:
            raise FilmLookupError(f"Wikipedia is unreachable ({type(exc).__name__}).") from exc
        if response.status_code == 403:
            raise FilmLookupError(
                "Wikipedia refused the request. The server must set WIKIPEDIA_CONTACT "
                f"(a URL or e-mail, see {POLICY_URL}). You can also paste a synopsis."
            )
        if response.status_code >= 400:
            raise FilmLookupError(f"Wikipedia answered HTTP {response.status_code}.")
        return response.json()

    async def _search(self, query: str) -> list[dict]:
        data = await self._get(action="query", list="search", srsearch=query, srlimit=5)
        return data.get("query", {}).get("search", [])

    async def find_film(self, title: str) -> FilmPage | None:
        hits = await self._search(f"{title} film")
        candidates = [h for h in hits if _looks_like_film(h["title"], h.get("snippet", ""))]
        if not candidates:
            log.info("wikipedia: no film article for %r", title)
            return None
        page_title = candidates[0]["title"]
        data = await self._get(
            action="query",
            prop="extracts|info",
            explaintext=1,
            inprop="url",
            redirects=1,
            titles=page_title,
        )
        pages = data.get("query", {}).get("pages", [])
        if not pages or "extract" not in pages[0]:
            return None
        page = pages[0]
        lead, sections = split_sections(page["extract"])
        return FilmPage(
            title=page["title"],
            url=page.get("fullurl", ""),
            lead=lead[:MAX_LEAD_CHARS],
            plot=pick_plot(sections)[:MAX_PLOT_CHARS],
        )
