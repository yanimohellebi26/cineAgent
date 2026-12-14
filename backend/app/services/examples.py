"""Recorded runs of the real pipeline, shipped with the app.

``python -m scripts.e2e --record app/examples …`` saves each completed run as JSON in the
shape of ``GET /api/generations/{id}``. The API lists them under ``/api/examples`` and
serves them by id, so a deployment without an API key still shows real model output,
labelled with the model and date that produced it.
"""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

EXAMPLES_DIR = Path(__file__).resolve().parents[1] / "examples"


def slug(request: dict[str, Any]) -> str:
    title = re.sub(r"[^a-z0-9]+", "-", request["title"].lower()).strip("-")
    return f"{title}-{request['mode']}"


def make_record(
    request: dict[str, Any], state: dict[str, Any], model: str, duration_ms: int
) -> dict[str, Any]:
    result = state["result"]
    return {
        "id": f"example-{slug(request)}",
        "title": request["title"],
        "mode": request["mode"],
        "headline": result["headline"],
        "overall": (result.get("scores") or {}).get("overall"),
        "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "status": "completed",
        "params": request,
        "result": result,
        "steps": list(state.get("steps", [])),
        "revisions": result.get("revisions", 0),
        "error": None,
        "model": model,
        "duration_ms": duration_ms,
    }


def write_record(folder: Path, record: dict[str, Any]) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{record['id'].removeprefix('example-')}.json"
    path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


@lru_cache
def load_examples(folder: Path = EXAMPLES_DIR) -> dict[str, dict[str, Any]]:
    records = (json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.json")))
    return {record["id"]: record for record in records}


def example_summaries(folder: Path = EXAMPLES_DIR) -> list[dict[str, Any]]:
    keys = ("id", "title", "mode", "headline", "overall", "created_at", "model")
    return [{k: r.get(k) for k in keys} for r in load_examples(folder).values()]
