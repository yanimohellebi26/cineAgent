"""Shared LangGraph state.

Every agent receives the full state and returns a *partial* dict with only the keys it
produces; LangGraph merges it. Nothing mutates the incoming state. ``steps`` and
``critiques`` use an additive reducer so each agent appends to the trace.
"""

from __future__ import annotations

import operator
from enum import StrEnum
from typing import Annotated, Any, TypedDict


class Mode(StrEnum):
    BUTTERFLY = "butterfly"
    GENRE_SWAP = "genre_swap"
    DIRECTOR_CUT = "director_cut"


MODE_LABELS: dict[Mode, str] = {
    Mode.BUTTERFLY: "Butterfly Effect",
    Mode.GENRE_SWAP: "Genre Swap",
    Mode.DIRECTOR_CUT: "Director's Cut",
}


class Character(TypedDict):
    name: str
    role: str
    description: str


class FilmFacts(TypedDict, total=False):
    title: str
    year: str
    synopsis: str
    original_ending: str
    characters: list[Character]
    themes: list[str]
    genre: str
    tone: str
    source: str  # "wikipedia" | "user"
    source_url: str


class DivergencePoint(TypedDict):
    moment: str
    original_outcome: str
    what_if: str


class Analysis(TypedDict, total=False):
    acts: list[str]
    divergence_points: list[DivergencePoint]
    chosen_divergence: str
    plan: str


class Critique(TypedDict):
    coherence: float
    creativity: float
    fidelity: float
    surprise: float
    overall: float
    feedback: str
    plot_holes: list[str]
    passed: bool


class Step(TypedDict, total=False):
    agent: str
    summary: str
    duration_ms: int


class PipelineState(TypedDict, total=False):
    # --- request ---
    title: str
    mode: Mode
    director: str | None
    target_genre: str | None
    butterfly_moment: str | None
    butterfly_change: str | None
    user_synopsis: str | None
    # --- produced by agents ---
    film: FilmFacts
    analysis: Analysis
    draft: str
    revision: int
    critique: Critique
    critiques: Annotated[list[Critique], operator.add]
    result: dict[str, Any]
    steps: Annotated[list[Step], operator.add]
    error: str | None
