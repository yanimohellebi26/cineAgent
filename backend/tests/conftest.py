"""Shared fixtures. Every test runs offline: FakeLLM + an in-memory film source."""

from __future__ import annotations

import json

import pytest

from app.agents.graph import Pipeline, PipelineConfig
from app.services.film_cache import InMemoryFilmCache
from app.services.llm import FakeLLM
from app.services.wikipedia import FilmPage


class FakeFilmSource:
    def __init__(self, pages: dict[str, FilmPage] | None = None) -> None:
        self.pages = pages if pages is not None else {"the matrix": MATRIX_PAGE}
        self.lookups: list[str] = []

    async def find_film(self, title: str) -> FilmPage | None:
        self.lookups.append(title)
        return self.pages.get(title.lower())


MATRIX_PAGE = FilmPage(
    title="The Matrix",
    url="https://en.wikipedia.org/wiki/The_Matrix",
    lead="The Matrix is a 1999 science fiction action film.",
    plot="Thomas Anderson, a hacker known as Neo, learns that the world is a simulation...",
)


def critic_answer(score: float, feedback: str = "Tighten the climax.") -> str:
    return json.dumps(
        {
            "coherence": score,
            "creativity": score,
            "fidelity": score,
            "surprise": score,
            "feedback": feedback,
            "plot_holes": [] if score >= 6 else ["Why does Morpheus not notice?"],
        }
    )


def make_pipeline(llm: FakeLLM, source: FakeFilmSource | None = None, **config) -> Pipeline:
    return Pipeline(llm, source or FakeFilmSource(), InMemoryFilmCache(), PipelineConfig(**config))


@pytest.fixture
def llm() -> FakeLLM:
    return FakeLLM()


@pytest.fixture
def source() -> FakeFilmSource:
    return FakeFilmSource()


BUTTERFLY = {
    "title": "The Matrix",
    "mode": "butterfly",
    "butterfly_change": "Neo takes the blue pill",
}
