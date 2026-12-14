"""Vercel entry point: the CineAgent API as one Python function.

Settings come from the project's environment variables as usual. The defaults below only
fill what is not set, so the deployment works out of the box:

- no ``LLM_API_KEY``: the public offline demo (``LLM_PROVIDER=fake``), where the Wikipedia
  lookup, the graph and the stream are real and the agents' texts are scripted;
- SQLite in ``/tmp`` (the only writable place; history is per instance and short-lived);
- the repository URL as the Wikipedia contact, and the client IP read from Vercel's
  ``X-Forwarded-For``.

Adding ``LLM_API_KEY`` (plus ``LLM_BASE_URL`` / ``LLM_MODEL``) in the Vercel dashboard turns
the same deployment into the real thing.
"""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

DEFAULTS = {
    "DATABASE_URL": "sqlite+aiosqlite:////tmp/cineagent.db",
    "WIKIPEDIA_CONTACT": "https://github.com/yanimohellebi26/cineAgent",
    "TRUST_PROXY": "true",
    "CORS_ORIGINS": '["https://cineagent-sigma.vercel.app", "http://localhost:3000"]',
}
if not (os.environ.get("LLM_API_KEY") or os.environ.get("VERTEX_API_KEY")):
    DEFAULTS["LLM_PROVIDER"] = "fake"
for name, value in DEFAULTS.items():
    os.environ.setdefault(name, value)

from app.main import create_app  # noqa: E402  (after the environment defaults)

api = create_app()
_startup_lock = asyncio.Lock()


class StartOnFirstRequest:
    """Run the app's lifespan startup on the first request if the platform has not."""

    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] == "http" and not hasattr(api.state, "pipeline"):
            async with _startup_lock:
                if not hasattr(api.state, "pipeline"):
                    await api.router.lifespan_context(api).__aenter__()
        await self.app(scope, receive, send)


api.add_middleware(StartOnFirstRequest)
app = api
