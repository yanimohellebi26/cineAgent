"""Database access. All queries go through these two repositories."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker, create_async_engine

from app.agents.state import FilmFacts
from app.db.models import Base, Film, Generation, utcnow
from app.services.film_cache import normalize_title


def create_engine(database_url: str) -> AsyncEngine:
    return create_async_engine(database_url, pool_pre_ping=True)


async def create_schema(engine: AsyncEngine) -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


class FilmRepository:
    """Implements the ``FilmCache`` protocol on top of the ``films`` table."""

    def __init__(self, sessions: async_sessionmaker, ttl_hours: int) -> None:
        self._sessions = sessions
        self._ttl = timedelta(hours=ttl_hours)

    async def get(self, title: str) -> FilmFacts | None:
        async with self._sessions() as session:
            film = await session.get(Film, normalize_title(title))
        if film is None:
            return None
        updated = film.updated_at
        if updated.tzinfo is None:  # SQLite drops the timezone
            updated = updated.replace(tzinfo=UTC)
        if datetime.now(UTC) - updated > self._ttl:
            return None
        return FilmFacts(**film.facts)

    async def put(self, title: str, facts: FilmFacts) -> None:
        async with self._sessions() as session, session.begin():
            await session.merge(
                Film(
                    key=normalize_title(title),
                    title=facts["title"],
                    facts=dict(facts),
                    updated_at=utcnow(),
                )
            )


class GenerationRepository:
    def __init__(self, sessions: async_sessionmaker) -> None:
        self._sessions = sessions

    async def save(self, **fields: Any) -> None:
        async with self._sessions() as session, session.begin():
            session.add(Generation(**fields))

    async def get(self, generation_id: str) -> dict[str, Any] | None:
        async with self._sessions() as session:
            row = await session.get(Generation, generation_id)
        return _to_dict(row) if row else None

    async def recent(self, limit: int = 12) -> list[dict[str, Any]]:
        query = (
            select(Generation)
            .where(Generation.status == "completed")
            .order_by(Generation.created_at.desc())
            .limit(limit)
        )
        async with self._sessions() as session:
            rows = (await session.scalars(query)).all()
        return [_summary(r) for r in rows]


def _summary(row: Generation) -> dict[str, Any]:
    return {
        "id": row.id,
        "title": row.title,
        "mode": row.mode,
        "headline": (row.result or {}).get("headline"),
        "overall": row.overall,
        "created_at": row.created_at.isoformat(),
    }


def _to_dict(row: Generation) -> dict[str, Any]:
    return _summary(row) | {
        "status": row.status,
        "params": row.params,
        "result": row.result,
        "steps": row.steps,
        "revisions": row.revisions,
        "error": row.error,
        "model": row.model,
        "duration_ms": row.duration_ms,
    }
