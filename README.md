# CineAgent

[![CI](https://github.com/yanimohellebi26/cineAgent/actions/workflows/ci.yml/badge.svg)](https://github.com/yanimohellebi26/cineAgent/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB)
![LangGraph](https://img.shields.io/badge/LangGraph-1.x-1C3C3C)
![Next.js 16](https://img.shields.io/badge/Next.js-16-black)

**A LangGraph writers' room that reimagines film endings.** Enter a film, pick a twist
(change one moment, swap the genre, or hand it to a famous director) and watch five
agents work live: one looks the film up on Wikipedia, one plans the new ending, one writes
it token by token, one critiques it and sends it back for a rewrite if it is weak, and one
assembles the result.

**Live demo: [cineagent-sigma.vercel.app](https://cineagent-sigma.vercel.app)** (no sign-up,
nothing to install). The public demo runs without an LLM key: the Wikipedia lookup, the
LangGraph graph and the live stream are real, the agents' texts are scripted and say so.
Three [endings written by Gemini](#example-runs) through the same pipeline are one click
away on the page.

![CineAgent interface](docs/screenshot.png)

<sub>Screenshot taken in offline mode (`LLM_PROVIDER=fake`): the agents, the streaming,
the scores and the layout are real, but the short ending shown is the scripted placeholder
of the fake LLM, not a model output.</sub>

## How it works

```mermaid
flowchart LR
    START([request]) --> E["Context enrichment<br/>Wikipedia + LLM extraction"]
    E --> A["Story analyst<br/>acts, divergence points, plan"]
    A --> W["Writer<br/>streams the ending"]
    W --> C{"Critic<br/>4 scores + feedback"}
    C -- "below 6 and a revision left" --> W
    C -- "passes, or no revision left" --> F[Formatter]
    F --> END([result])
    E & A & W & C -. error .-> STOP(["stop with a readable message"])
```

| Agent | Input | Output | LLM call |
|---|---|---|---|
| **Context enrichment** | film title (or a pasted synopsis) | synopsis, real ending, characters, themes, genre, tone | JSON extraction from the Wikipedia lead and plot sections |
| **Story analyst** | film facts + the user's twist | three acts, 3–5 divergence points, the branching point, a 4–6 beat plan | JSON |
| **Writer** | facts, plan, and on a rewrite the previous draft and the critique | the ending (~700 words), streamed | streaming prose, higher temperature, optional separate model |
| **Critic** | facts, brief, draft | coherence, creativity, fidelity, surprise (0–10), feedback, plot holes | JSON |
| **Formatter** | final state | the payload the UI renders | none |

Design choices worth noting:

- **Grounded, not recalled.** Film facts come from the Wikipedia article (lead and plot
  sections), so the agents work from the actual plot. Facts are cached per title for 24 h
  in the database; if the film is not on Wikipedia, the user can paste a synopsis.
- **A real feedback loop.** The critic's overall score is a weighted mean computed in code
  (coherence 0.30, creativity 0.25, fidelity 0.25, surprise 0.20), not the model's own
  arithmetic. Below the threshold the graph routes back to the writer with the feedback and
  the plot holes; `MAX_REVISIONS` caps the loop.
- **Live progress.** Each node emits `started`/`done` events and the writer emits its
  tokens through LangGraph's custom stream mode; FastAPI relays them as Server-Sent Events
  and the frontend reads them with `fetch` (EventSource cannot POST).
- **Provider-agnostic.** Agents depend on a two-method `LLM` protocol. One implementation
  wraps LangChain's `ChatOpenAI`, so any OpenAI-compatible API works (OpenAI, Groq,
  OpenRouter, DeepSeek, Mistral, a local Ollama) by setting `LLM_BASE_URL` and
  `LLM_MODEL`; another calls Gemini on Vertex AI over REST with an API key
  (`VERTEX_API_KEY`). A deterministic `FakeLLM` runs the tests and the offline mode.
- **Safe to expose.** The API key stays on the server; each IP gets a few generations per
  hour and the server has a daily cap. Unexpected provider errors are logged, not sent to
  the browser.
- **Simpler than the original plan.** [`PLAN.md`](PLAN.md) proposed Celery, Redis,
  PostgreSQL and Tavily. Streaming the graph directly from the request, SQLite (PostgreSQL
  through `DATABASE_URL`) and the keyless Wikipedia API cover the MVP with far less to run.

## Run it locally

Requirements: Python 3.11+, Node 20+.

```bash
make setup                                # backend venv + frontend node_modules
cp backend/.env.example backend/.env      # then set LLM_API_KEY (or VERTEX_API_KEY for Gemini)
make dev-backend                          # API on http://localhost:8000 (docs at /docs)
make dev-frontend                         # UI on http://localhost:3000
```

No API key? Set `LLM_PROVIDER=fake` in `backend/.env` to try the whole interface offline.

To look films up on Wikipedia, set `WIKIPEDIA_CONTACT` to a URL or e-mail: Wikimedia's
[User-Agent policy](https://meta.wikimedia.org/wiki/User-Agent_policy) requires it and the
API answers 403 without it. Without it, paste a synopsis in the form instead.

Every setting is documented in [`backend/.env.example`](backend/.env.example).

With Docker instead: `docker compose up --build -d` (reads `backend/.env`), then
`docker compose down` to stop.

## Deploy

The API key never reaches the browser: the UI only talks to the API, which holds the key
and applies the quotas (`RATE_LIMIT_PER_HOUR` per IP, `DAILY_GENERATION_CAP` overall).

The public demo runs on Vercel as two projects from this repository:

- **API** (`backend/`): [`backend/api/index.py`](backend/api/index.py) serves the FastAPI app
  as one Python function. With no `LLM_API_KEY` (or `VERTEX_API_KEY`) in the project's
  environment it starts the scripted offline demo; adding one (plus `LLM_BASE_URL` /
  `LLM_MODEL`) turns the same deployment into the real thing. SQLite lives in `/tmp`.
- **UI** (`frontend/`): builds on Vercel point at the demo API unless
  `NEXT_PUBLIC_API_URL` is set (see [`next.config.ts`](frontend/next.config.ts)).

Both Vercel projects are connected to this repository with *Root Directory* `backend` and
`frontend`, so a push to `master` redeploys them. If the UI gets another domain, add it to
`CORS_ORIGINS` on the API.

Or with Docker:

1. **API on Render**: *New → Blueprint* on this repository uses [`render.yaml`](render.yaml)
   (Docker, free plan, health check). Fill in `LLM_API_KEY`, `LLM_BASE_URL`,
   `LLM_MODEL`, `WIKIPEDIA_CONTACT` (the demo URL) and `CORS_ORIGINS` (the Vercel URL, as a
   JSON list). The same image runs on a Hugging Face Docker Space with `PORT=7860`.
2. **UI on Vercel**: import the repository with *Root Directory* `frontend` and set
   `NEXT_PUBLIC_API_URL` to the Render URL.

On Render's free plan the SQLite file is ephemeral (history resets on redeploy) and the
service sleeps when idle, so the first request after a pause is slow.

## API

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/generations` | Run the pipeline. Body: `title`, `mode` (`butterfly`, `genre_swap`, `director_cut`) and its option (`butterfly_change`, `target_genre` or `director`); optional `butterfly_moment`, `synopsis`. Answers with an SSE stream. |
| `GET` | `/api/generations/{id}` | A stored run: result, agent trace, model, duration |
| `GET` | `/api/generations` | Latest successful endings |
| `GET` | `/api/examples` | The recorded runs (read them with `/api/generations/{id}`) |
| `GET` | `/api/meta` | Modes, directors, genres, model name, remaining quota |
| `GET` | `/api/health` | Liveness |

SSE events: `start` (id, model) · `step` (agent, `started`/`done`/`failed`, summary,
duration) · `source` (Wikipedia article) · `token` (writer text, revision number) ·
`result` or `error`.

```bash
curl -N -X POST localhost:8000/api/generations -H 'Content-Type: application/json' \
  -d '{"title": "The Matrix", "mode": "butterfly", "butterfly_change": "Neo takes the blue pill"}'
```

## Tests and quality

```bash
make test        # 60 backend tests, offline (fake LLM, mocked HTTP), about 2 s
make lint        # ruff + eslint
make typecheck   # tsc
make build       # next build
make e2e         # the real pipeline on 3 films with the provider in backend/.env
make e2e-record  # same, saved to docs/examples (Markdown) and backend/app/examples (JSON)
```

The tests cover the graph (happy path, revision loop, revision cap, unknown film), the SSE
API (event order, persistence, validation, per-IP quota including spoofed
`X-Forwarded-For`), the critic's scoring rules, JSON
extraction from chatty answers, the `ChatOpenAI` wrapper against a mocked
OpenAI-compatible server, the Vertex AI client (endpoint, key in a header, streaming,
retries), the scripted offline demo, and the Wikipedia client. CI runs the same checks on
every push.

## Example runs

`make e2e-record` ran the whole pipeline with `gemini-3.5-flash` (Vertex AI) on
2026-12-14. The outputs are kept as they came, with the agent trace:

| Film | Mode | Ending | Critic | Time |
|---|---|---|---|---|
| The Matrix | Butterfly Effect: Neo takes the blue pill | [The Blue Pill Awakening](docs/examples/the-matrix-butterfly.md) | 8.0 | 253 s |
| Titanic | Genre Swap: comedy | [A Very First-Class Sinking](docs/examples/titanic-genre_swap.md) | 8.8 | 83 s |
| Spirited Away | Director's Cut: David Lynch | [The Hum of the New House](docs/examples/spirited-away-director_cut.md) | 8.8 | 39 s |

The critic is the same model as the writer, so its scores are a self-assessment, not a
benchmark. No draft fell below the threshold in these runs, so the revision loop was not
triggered (the tests cover it). The run time is mostly model latency and varies a lot
between calls.

## Project layout

```
backend/
  app/agents/     state.py, graph.py, one module per agent, catalog.py (directors, genres)
  app/services/   llm.py (ChatLLM, FakeLLM), wikipedia.py, film_cache.py, rate_limit.py
  app/api/        routes.py (SSE), schemas.py (request validation)
  app/db/         SQLAlchemy models and repositories
  app/examples/   recorded runs served by /api/examples
  api/index.py    Vercel entry point (keyless defaults)
  scripts/e2e.py  run the pipeline on several films from the command line
  tests/
frontend/
  src/app/        page.tsx (main flow), g/[id]/page.tsx (permalink)
  src/components/ form, agent timeline, streaming draft, result, scores
  src/lib/        api.ts (SSE over fetch), useGeneration.ts (reducer)
```

## Status and limits

- Run end to end with a real model on three films only (above); the OpenAI-compatible
  path is tested against a mocked server, not yet against a live provider.
- Quotas are kept in memory, which is right for a single demo instance; several instances
  would need Redis. On Vercel each function instance counts on its own and keeps its own
  short-lived SQLite history, which is acceptable for the keyless demo (it costs nothing)
  but not for a deployment with a paid key.
- English Wikipedia by default (`WIKIPEDIA_LANG` changes it); the prompts ask for English.

Next ideas, from the product plan: screenplay output, a debate mode with two writers,
retelling from another character's point of view.

## License

[MIT](LICENSE)
