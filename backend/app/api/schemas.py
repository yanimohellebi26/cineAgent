"""Request validation."""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator, model_validator

from app.agents.catalog import DIRECTORS, GENRES
from app.agents.state import Mode


def _blank_to_none(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    return value or None


class GenerationRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200, examples=["The Matrix"])
    mode: Mode
    director: str | None = Field(None, examples=["nolan"])
    target_genre: str | None = Field(None, examples=["film noir"])
    butterfly_change: str | None = Field(None, max_length=400)
    butterfly_moment: str | None = Field(None, max_length=400)
    synopsis: str | None = Field(
        None, max_length=6000, description="Optional: used instead of Wikipedia."
    )

    @field_validator(
        "title", "director", "target_genre", "butterfly_change", "butterfly_moment", "synopsis"
    )
    @classmethod
    def _strip(cls, value: str | None) -> str | None:
        return _blank_to_none(value)

    @model_validator(mode="after")
    def _mode_fields(self) -> GenerationRequest:
        if not self.title:
            raise ValueError("title must not be blank")
        if self.mode == Mode.BUTTERFLY and not self.butterfly_change:
            raise ValueError("butterfly mode needs butterfly_change (what changes?)")
        if self.mode == Mode.GENRE_SWAP:
            if not self.target_genre:
                raise ValueError("genre_swap mode needs target_genre")
            if self.target_genre.lower() not in GENRES:
                raise ValueError(f"target_genre must be one of: {', '.join(GENRES)}")
            self.target_genre = self.target_genre.lower()
        if self.mode == Mode.DIRECTOR_CUT and self.director not in DIRECTORS:
            raise ValueError(f"director must be one of: {', '.join(DIRECTORS)}")
        return self
