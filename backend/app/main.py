"""FastAPI application factory."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import async_sessionmaker

from app import __version__
from app.agents.graph import Pipeline, PipelineConfig
from app.api.routes import router
from app.config import Settings, get_settings
from app.db.repository import FilmRepository, GenerationRepository, create_engine, create_schema
from app.services.llm import LLM, build_llm
from app.services.rate_limit import GenerationQuota
from app.services.wikipedia import FilmSource, WikipediaClient

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def create_app(
    settings: Settings | None = None,
    *,
    llm: LLM | None = None,
    film_source: FilmSource | None = None,
) -> FastAPI:
    """Build the app. ``llm`` and ``film_source`` can be injected (tests, offline runs)."""
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        engine = create_engine(settings.database_url)
        await create_schema(engine)
        sessions = async_sessionmaker(engine, expire_on_commit=False)
        wikipedia = (
            None
            if film_source
            else WikipediaClient(settings.wikipedia_lang, settings.wikipedia_contact)
        )
        app.state.settings = settings
        app.state.generations = GenerationRepository(sessions)
        app.state.quota = GenerationQuota(
            settings.rate_limit_per_hour, settings.daily_generation_cap
        )
        app.state.pipeline = Pipeline(
            llm or build_llm(settings),
            film_source or wikipedia,
            FilmRepository(sessions, settings.film_cache_ttl_hours),
            PipelineConfig(
                critic_threshold=settings.critic_threshold,
                max_revisions=settings.max_revisions,
                writer_target_words=settings.writer_target_words,
            ),
        )
        try:
            yield
        finally:
            if wikipedia:
                await wikipedia.aclose()
            await engine.dispose()

    app = FastAPI(
        title="CineAgent API",
        version=__version__,
        description="A LangGraph writers' room that reimagines film endings.",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )
    app.include_router(router)
    return app
