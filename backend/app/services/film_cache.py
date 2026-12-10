"""Cache of enriched film facts, keyed by normalised title.

Enrichment (Wikipedia + one LLM call) is the same for every generation on a film, so it
is done once and reused for ``film_cache_ttl_hours``.
"""

from __future__ import annotations

import re
import time
import unicodedata
from typing import Protocol

from app.agents.state import FilmFacts


def normalize_title(title: str) -> str:
    text = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


class FilmCache(Protocol):
    async def get(self, title: str) -> FilmFacts | None: ...

    async def put(self, title: str, facts: FilmFacts) -> None: ...


class InMemoryFilmCache:
    def __init__(self, ttl_seconds: float = 24 * 3600) -> None:
        self._ttl = ttl_seconds
        self._items: dict[str, tuple[float, FilmFacts]] = {}

    async def get(self, title: str) -> FilmFacts | None:
        item = self._items.get(normalize_title(title))
        if item is None or time.monotonic() - item[0] > self._ttl:
            return None
        return item[1]

    async def put(self, title: str, facts: FilmFacts) -> None:
        self._items[normalize_title(title)] = (time.monotonic(), facts)
