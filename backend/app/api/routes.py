"""HTTP routes. Generation progress is streamed with Server-Sent Events."""

from __future__ import annotations

import json
import logging
import time
import uuid
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse

from app.agents.catalog import DIRECTORS, GENRES
from app.agents.graph import AGENTS, Pipeline
from app.agents.state import MODE_LABELS
from app.api.schemas import GenerationRequest
from app.db.repository import GenerationRepository
from app.services.examples import example_summaries, load_examples
from app.services.rate_limit import GenerationQuota, QuotaExceeded

log = logging.getLogger(__name__)
router = APIRouter(prefix="/api")


def client_ip(request: Request) -> str:
    """Behind one trusted proxy, the right-most X-Forwarded-For entry is the address the
    proxy saw; the left-most ones are whatever the client chose to send."""
    if request.app.state.settings.trust_proxy:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[-1].strip()
    return request.client.host if request.client else "unknown"


def sse(event: str, data: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.get("/health")
async def health(request: Request) -> dict[str, str]:
    return {"status": "ok", "model": request.app.state.pipeline.model_name}


@router.get("/meta")
async def meta(request: Request) -> dict[str, Any]:
    quota: GenerationQuota = request.app.state.quota
    return {
        "model": request.app.state.pipeline.model_name,
        "offline": request.app.state.settings.llm_provider == "fake",
        "agents": list(AGENTS),
        "modes": [{"id": str(m), "label": label} for m, label in MODE_LABELS.items()],
        "directors": [{"id": d["id"], "name": d["name"]} for d in DIRECTORS.values()],
        "genres": GENRES,
        "limits": {
            "per_hour": request.app.state.settings.rate_limit_per_hour,
            "remaining": quota.remaining(client_ip(request)),
        },
    }


@router.post("/generations")
async def create_generation(body: GenerationRequest, request: Request) -> StreamingResponse:
    try:
        request.app.state.quota.check_and_consume(client_ip(request))
    except QuotaExceeded as exc:
        raise HTTPException(
            429, detail=str(exc), headers={"Retry-After": str(exc.retry_after_s)}
        ) from exc

    pipeline: Pipeline = request.app.state.pipeline
    repo: GenerationRepository = request.app.state.generations
    generation_id = str(uuid.uuid4())
    params = body.model_dump(mode="json", exclude_none=True)

    async def events() -> AsyncIterator[str]:
        started = time.perf_counter()
        yield sse("start", {"id": generation_id, "model": pipeline.model_name})
        final: dict[str, Any] = {}
        try:
            async for event in pipeline.stream(params):
                if event["type"] == "end":
                    final = event["state"]
                else:
                    yield sse(event["type"], event)
        except Exception:
            log.exception("generation %s crashed", generation_id)
            final = {"error": "Unexpected server error."}

        error = final.get("error") or (None if final.get("result") else "No result produced.")
        result = None if error else final["result"]
        try:
            await repo.save(
                id=generation_id,
                title=params["title"],
                mode=params["mode"],
                params=params,
                status="failed" if error else "completed",
                result=result,
                steps=list(final.get("steps", [])),
                overall=(result or {}).get("scores", {}).get("overall") if result else None,
                revisions=(result or {}).get("revisions", 0),
                error=error,
                model=pipeline.model_name,
                duration_ms=int((time.perf_counter() - started) * 1000),
            )
        except Exception:
            log.exception("could not persist generation %s", generation_id)

        if error:
            yield sse("error", {"id": generation_id, "message": error})
        else:
            yield sse("result", {"id": generation_id, "result": result})

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/generations")
async def recent_generations(request: Request, limit: int = 12) -> list[dict[str, Any]]:
    return await request.app.state.generations.recent(min(max(limit, 1), 50))


@router.get("/examples")
async def examples() -> list[dict[str, Any]]:
    """Recorded runs of the real pipeline (see ``app/services/examples.py``)."""
    return example_summaries()


@router.get("/generations/{generation_id}")
async def get_generation(generation_id: str, request: Request) -> dict[str, Any]:
    found = load_examples().get(generation_id)
    if found is None:
        found = await request.app.state.generations.get(generation_id)
    if found is None:
        raise HTTPException(404, detail="Generation not found.")
    return found
