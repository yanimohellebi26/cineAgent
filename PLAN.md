# Implementation Plan: CineAgent -- AI-Powered Alternate Film Endings Platform

## Overview

CineAgent is a full-stack web application with a Python/LangGraph multi-agent backend and a Next.js frontend. Users enter a film title, the system enriches context via web search, analyzes narrative structure, and generates alternate endings in multiple modes (Butterfly Effect, Genre Swap, Director's Cut). This plan covers Phase 1 (MVP) in exhaustive detail and outlines Phases 2-3 at a higher level.

## Current State

The project directory (`C:\Users\yanim\OneDrive\Documents\projects\cineAgent`) is empty except for `CineAgent_Cahier_des_Charges.docx`. Everything must be built from scratch.

---

## Architecture Decisions

### Monorepo Structure

A single repository with two top-level directories: `backend/` (Python) and `frontend/` (Next.js). This simplifies CI/CD, shared types generation, and developer onboarding.

### Backend

- **Python 3.11+** with **FastAPI** for HTTP/WebSocket endpoints
- **LangGraph** for multi-agent orchestration (state machine with typed state)
- **PostgreSQL** via **SQLAlchemy** (async) for persistence
- **Redis** for caching enriched film data, rate limiting
- **Celery + Redis** for async generation jobs
- **Tavily** as primary web search provider (best LangChain integration)

### Frontend

- **Next.js 14+** with App Router and Server Components
- **Tailwind CSS + shadcn/ui** for rapid, polished UI
- **Zustand** for client-side state
- **SSE (Server-Sent Events)** for streaming generation output

### Key Design Choices

1. **Immutable state pattern**: LangGraph state (`FilmContext`) is a TypedDict; each agent returns a new partial state dict, never mutating the existing one.
2. **Repository pattern**: All database access goes through repository classes with a consistent interface.
3. **API envelope format**: Every endpoint returns `{ success: bool, data: T | null, error: string | null }`.
4. **Feature flags**: Simple env-var-based flags to toggle modes during development.

---

## Project Directory Structure (Phase 1 Target)

```
cineAgent/
├── .github/
│   └── workflows/
│       ├── backend-ci.yml
│       └── frontend-ci.yml
├── backend/
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/
│   │       └── 001_initial_schema.py
│   ├── alembic.ini
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                    # FastAPI app factory
│   │   ├── config.py                  # Settings via pydantic-settings
│   │   ├── dependencies.py            # FastAPI dependency injection
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── router.py             # Top-level router
│   │   │   ├── endpoints/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── films.py          # POST /films/search
│   │   │   │   ├── generations.py    # POST /generations, GET /generations/{id}
│   │   │   │   └── health.py         # GET /health
│   │   │   └── schemas/
│   │   │       ├── __init__.py
│   │   │       ├── film.py           # FilmSearchRequest, FilmContextResponse
│   │   │       ├── generation.py     # GenerationRequest, GenerationResponse
│   │   │       └── common.py         # ApiResponse envelope
│   │   ├── agents/
│   │   │   ├── __init__.py
│   │   │   ├── graph.py             # LangGraph graph definition
│   │   │   ├── state.py             # FilmContext TypedDict + enums
│   │   │   ├── orchestrator.py      # Routing logic
│   │   │   ├── context_enrichment.py # Web search + parsing
│   │   │   ├── story_analyst.py     # Narrative mapping + divergence points
│   │   │   ├── writer.py            # Prose generation
│   │   │   ├── critic.py            # Quality scoring + feedback
│   │   │   └── output_formatter.py  # Format final output
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── search.py            # Tavily search wrapper
│   │   │   ├── llm.py               # Multi-provider LLM factory
│   │   │   └── cache.py             # Redis cache service
│   │   ├── db/
│   │   │   ├── __init__.py
│   │   │   ├── session.py           # Async SQLAlchemy session
│   │   │   ├── models.py            # SQLAlchemy ORM models
│   │   │   └── repositories/
│   │   │       ├── __init__.py
│   │   │       ├── base.py          # Abstract repository
│   │   │       ├── film_repo.py     # Film context persistence
│   │   │       └── generation_repo.py # Generated endings persistence
│   │   └── workers/
│   │       ├── __init__.py
│   │       └── generation_task.py   # Celery task for async generation
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── conftest.py              # Fixtures
│   │   ├── unit/
│   │   │   ├── test_state.py
│   │   │   ├── test_context_enrichment.py
│   │   │   ├── test_story_analyst.py
│   │   │   ├── test_writer.py
│   │   │   ├── test_critic.py
│   │   │   └── test_output_formatter.py
│   │   ├── integration/
│   │   │   ├── test_graph.py
│   │   │   ├── test_api_films.py
│   │   │   └── test_api_generations.py
│   │   └── e2e/
│   │       └── test_full_pipeline.py
│   ├── pyproject.toml
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx
│   │   │   ├── page.tsx               # Landing / home
│   │   │   ├── globals.css
│   │   │   ├── generate/
│   │   │   │   └── page.tsx           # Main generation page
│   │   │   └── result/
│   │   │       └── [id]/
│   │   │           └── page.tsx       # Result display page
│   │   ├── components/
│   │   │   ├── ui/                    # shadcn/ui components
│   │   │   ├── film-search.tsx        # Film title input + autocomplete
│   │   │   ├── mode-selector.tsx      # Mode selection cards
│   │   │   ├── generation-stream.tsx  # SSE streaming display
│   │   │   ├── result-card.tsx        # Formatted ending display
│   │   │   ├── director-picker.tsx    # Director's Cut selector
│   │   │   ├── genre-picker.tsx       # Genre Swap selector
│   │   │   ├── butterfly-input.tsx    # Butterfly Effect moment + change input
│   │   │   └── score-display.tsx      # Critic scores visualization
│   │   ├── lib/
│   │   │   ├── api.ts                 # API client (fetch wrapper)
│   │   │   ├── sse.ts                 # SSE connection handler
│   │   │   └── constants.ts           # Genres, directors, modes
│   │   ├── stores/
│   │   │   └── generation-store.ts    # Zustand store
│   │   └── types/
│   │       └── index.ts              # Shared TypeScript types
│   ├── public/
│   │   └── og-default.png
│   ├── tailwind.config.ts
│   ├── next.config.js
│   ├── package.json
│   ├── tsconfig.json
│   ├── Dockerfile
│   └── .env.example
├── docker-compose.yml                 # PostgreSQL + Redis + backend + frontend
├── Makefile                           # Common commands
├── README.md
└── .gitignore
```

---

## Implementation Steps

### Phase 1: MVP (Weeks 1-3)

---

### Sub-Phase 1A: Project Scaffolding and Infrastructure (Days 1-2)

#### Step 1. Initialize repository and tooling

**Files:**
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\.gitignore`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\README.md`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\Makefile`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\docker-compose.yml`

**Actions:**
- Initialize git repository
- Create `.gitignore` covering Python (`__pycache__`, `.venv`, `.env`), Node (`node_modules`, `.next`), and IDE files
- Create `README.md` with project overview, setup instructions, architecture diagram (ASCII)
- Create `Makefile` with targets: `setup`, `dev`, `test`, `lint`, `docker-up`, `docker-down`, `migrate`
- Create `docker-compose.yml` with services: `postgres` (port 5432), `redis` (port 6379), `backend` (port 8000), `frontend` (port 3000)

**Dependencies:** None
**Risk:** Low
**Complexity:** Low

#### Step 2. Scaffold Python backend

**Files:**
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\pyproject.toml`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\.env.example`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\Dockerfile`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\app\__init__.py`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\app\config.py`

**Actions:**
- Create `pyproject.toml` with dependencies:
  - Core: `fastapi`, `uvicorn[standard]`, `langgraph`, `langchain`, `langchain-openai`, `langchain-anthropic`, `langchain-community`, `pydantic`, `pydantic-settings`
  - Database: `sqlalchemy[asyncio]`, `asyncpg`, `alembic`
  - Cache/Queue: `redis`, `celery[redis]`
  - Search: `tavily-python`
  - Dev: `pytest`, `pytest-asyncio`, `pytest-cov`, `httpx`, `ruff`, `mypy`
- Create `config.py` using `pydantic-settings.BaseSettings` with fields for all env vars: `DATABASE_URL`, `REDIS_URL`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `TAVILY_API_KEY`, LLM model names, `ENVIRONMENT` (dev/staging/prod), rate limit settings
- Validate required secrets are present at startup (fail fast)
- Create `.env.example` documenting every variable

**Dependencies:** Step 1
**Risk:** Low
**Complexity:** Low

#### Step 3. Scaffold Next.js frontend

**Files:**
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\frontend\package.json`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\frontend\next.config.js`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\frontend\tailwind.config.ts`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\frontend\tsconfig.json`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\frontend\src\app\layout.tsx`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\frontend\src\app\globals.css`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\frontend\.env.example`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\frontend\Dockerfile`

**Actions:**
- Initialize Next.js 14+ with App Router, TypeScript, Tailwind CSS, ESLint
- Install dependencies: `zustand`, `framer-motion`, `lucide-react`
- Initialize shadcn/ui and add base components: `button`, `card`, `input`, `select`, `badge`, `tabs`, `skeleton`, `toast`
- Configure `next.config.js` with `NEXT_PUBLIC_API_URL` env var
- Create app layout with dark cinema-themed design (dark background, gold/amber accents)
- Create `.env.example` with `NEXT_PUBLIC_API_URL=http://localhost:8000`

**Dependencies:** Step 1
**Risk:** Low
**Complexity:** Low

#### Step 4. Set up CI/CD pipelines

**Files:**
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\.github\workflows\backend-ci.yml`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\.github\workflows\frontend-ci.yml`

**Actions:**
- Backend CI: lint (ruff), type check (mypy), test (pytest with coverage), on push to `main` and PRs
- Frontend CI: lint (eslint), type check (tsc), build check, on push to `main` and PRs
- Both pipelines use caching for dependencies
- Backend CI spins up PostgreSQL and Redis service containers for integration tests

**Dependencies:** Steps 2, 3
**Risk:** Low
**Complexity:** Low

---

### Sub-Phase 1B: Database and Core Backend (Days 2-4)

#### Step 5. Define database models and migrations

**Files:**
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\app\db\session.py`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\app\db\models.py`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\alembic.ini`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\alembic\env.py`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\alembic\versions\001_initial_schema.py`

**Actions:**
- Create async SQLAlchemy engine and session factory in `session.py`
- Define models in `models.py`:
  - `Film`: id (UUID), title, synopsis, characters (JSONB), themes (JSONB), genre, tone, narrative_structure (JSONB), divergence_points (JSONB), raw_search_data (JSONB), created_at, updated_at
  - `Generation`: id (UUID), film_id (FK), mode (enum: butterfly/genre_swap/director_cut), format (enum: narrative/scenario/interactive), user_preferences (JSONB), alternate_ending (TEXT), scores (JSONB), iteration_count (INT), status (enum: pending/processing/completed/failed), error_message (TEXT nullable), created_at, completed_at
- Configure Alembic for async usage
- Create initial migration
- All models use `server_default` for timestamps, never client-side mutation

**Dependencies:** Step 2
**Risk:** Low
**Complexity:** Medium

#### Step 6. Implement repository layer

**Files:**
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\app\db\repositories\base.py`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\app\db\repositories\film_repo.py`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\app\db\repositories\generation_repo.py`

**Actions:**
- `BaseRepository`: abstract class with `find_by_id`, `find_all`, `create`, `update`, `delete` -- all return new objects (immutable pattern)
- `FilmRepository`: extends base, adds `find_by_title(title: str)` for cache lookup, uses parameterized queries
- `GenerationRepository`: extends base, adds `find_by_film_id(film_id: UUID)`, `update_status(id, status, result?)`
- All methods are async, accept a session parameter

**Dependencies:** Step 5
**Risk:** Low
**Complexity:** Medium

#### Step 7. Create FastAPI app skeleton with health endpoint

**Files:**
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\app\main.py`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\app\dependencies.py`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\app\api\router.py`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\app\api\schemas\common.py`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\app\api\endpoints\health.py`

**Actions:**
- `main.py`: FastAPI app factory with CORS middleware (allow frontend origin), lifespan handler for DB/Redis connection setup and teardown
- `dependencies.py`: dependency injection for DB session, Redis client, settings
- `common.py`: `ApiResponse[T]` generic envelope schema: `{ success: bool, data: T | None, error: str | None }`
- `health.py`: `GET /health` checks DB and Redis connectivity, returns status
- `router.py`: includes all endpoint routers under `/api/v1` prefix
- Add rate limiting middleware (simple token bucket via Redis)

**Dependencies:** Steps 5, 6
**Risk:** Low
**Complexity:** Low

#### Step 8. Implement Redis cache service

**Files:**
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\app\services\cache.py`

**Actions:**
- `CacheService` class wrapping async Redis client
- Methods: `get(key) -> dict | None`, `set(key, value, ttl_seconds)`, `delete(key)`, `exists(key) -> bool`
- Film context cache key format: `film:{normalized_title}` with 24-hour TTL
- Generation cache key: `generation:{id}` with 1-hour TTL
- All methods handle Redis connection errors gracefully (log + continue without cache)

**Dependencies:** Step 2
**Risk:** Low
**Complexity:** Low

---

### Sub-Phase 1C: Multi-Agent System -- Core Agents (Days 4-10)

This is the **critical path** of the entire project. Everything depends on the agent graph working correctly.

#### Step 9. Define shared state (FilmContext TypedDict)

**Files:**
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\app\agents\state.py`

**Actions:**
- Define enums:
  - `GenerationMode`: `butterfly`, `genre_swap`, `director_cut`
  - `OutputFormat`: `narrative`, `scenario`, `interactive`
  - `GenerationStatus`: `enriching`, `analyzing`, `writing`, `critiquing`, `formatting`, `completed`, `failed`
- Define TypedDicts:
  - `Character`: name, role, description, arc
  - `NarrativeAct`: act_number, summary, key_events (list[str])
  - `NarrativeMap`: acts (list[NarrativeAct]), inciting_incident, climax, resolution, themes
  - `DivergencePoint`: moment_description, timestamp_in_story, original_outcome, potential_changes (list[str])
  - `CriticScore`: coherence (0-10), creativity (0-10), fidelity (0-10), surprise (0-10), overall (0-10), feedback (str), plot_holes (list[str])
  - `FilmContext` (the LangGraph state): title, synopsis, characters, themes, genre, tone, narrative_structure, divergence_points, mode, output_format, user_preferences (dict), alternate_ending (str), scores (CriticScore | None), iteration_count (int), status, error (str | None), director_style (str | None), target_genre (str | None), butterfly_moment (str | None), butterfly_change (str | None)
- All types are immutable (TypedDict, not dataclass with mutation)

**Dependencies:** Step 2
**Risk:** Low
**Complexity:** Medium

#### Step 10. Implement LLM factory service

**Files:**
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\app\services\llm.py`

**Actions:**
- `LLMFactory` class that creates LangChain chat model instances based on purpose:
  - `get_structured_model()` -> GPT-4o-mini (for Context, Analyst, Critic, Tree Builder -- structured output, lower cost)
  - `get_creative_model()` -> Claude Sonnet 4 (for Writer -- maximum creative quality)
  - `get_fallback_model()` -> GPT-4o-mini (if primary fails)
- Each method accepts optional `temperature`, `max_tokens` overrides
- Uses config from `Settings` (model names are configurable via env vars)
- Includes retry logic with exponential backoff (3 attempts)
- Never hardcodes API keys -- pulls from config

**Dependencies:** Step 2
**Risk:** Medium -- API key management, model availability
**Complexity:** Medium

#### Step 11. Implement web search service

**Files:**
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\app\services\search.py`

**Actions:**
- `SearchService` class wrapping Tavily client
- Method: `search_film(title: str) -> dict` that performs multiple targeted searches:
  1. `"{title} film synopsis plot summary"` -- gets plot details
  2. `"{title} film main characters cast"` -- gets character info
  3. `"{title} film themes analysis"` -- gets thematic analysis
  4. `"{title} film ending explained"` -- gets ending details for divergence
- Each search returns max 5 results, extracts content
- Combines results into a single structured document
- Caches raw search results via `CacheService` (24-hour TTL)
- Handles Tavily errors: returns empty results with error flag, does not crash

**Dependencies:** Steps 8, 10
**Risk:** Medium -- search quality varies, rate limits
**Complexity:** Medium

#### Step 12. Implement Context Enrichment Agent

**Files:**
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\app\agents\context_enrichment.py`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\tests\unit\test_context_enrichment.py`

**Actions:**
- Agent function signature: `async def context_enrichment_agent(state: FilmContext) -> dict` (returns partial state update)
- Steps within agent:
  1. Check cache for existing enriched context for this title
  2. If not cached, call `SearchService.search_film(title)`
  3. Pass raw search results to structured LLM (GPT-4o-mini with JSON mode) with prompt:
     - Extract: synopsis (str), characters (list[Character]), themes (list[str]), genre (str), tone (str)
  4. Return partial state dict with enriched fields
  5. If search returns no results, set `error` field with message asking user for manual synopsis
- **Tests (TDD)**:
  - Test with mocked search returning valid results -> verify extracted fields
  - Test with mocked search returning empty -> verify error state
  - Test cache hit -> verify no search call made
  - Test LLM extraction failure -> verify graceful error

**Dependencies:** Steps 9, 10, 11
**Risk:** Medium -- extraction quality depends on search results
**Complexity:** High

#### Step 13. Implement Story Analyst Agent

**Files:**
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\app\agents\story_analyst.py`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\tests\unit\test_story_analyst.py`

**Actions:**
- Agent function: `async def story_analyst_agent(state: FilmContext) -> dict`
- Takes enriched context (synopsis, characters, themes) and produces:
  1. `NarrativeMap`: 3-act structure with key events per act, inciting incident, climax, resolution
  2. `divergence_points`: 3-5 moments where the story could branch differently
  3. Mode-specific analysis:
     - **Butterfly Effect**: If `butterfly_moment` is provided, analyze cascade implications of `butterfly_change`
     - **Genre Swap**: Analyze which narrative elements must transform for `target_genre`, which stay constant
     - **Director's Cut**: Load director style profile (hardcoded profiles for 8 directors: Nolan, Tarantino, Wes Anderson, Miyazaki, Kubrick, Villeneuve, Coppola, Lynch) and identify style markers
- Uses GPT-4o-mini with structured output (JSON schema enforcement)
- Director style profiles stored as constants in a separate dict within the file (name -> style description, signature techniques, tonal qualities, thematic obsessions)
- **Tests (TDD)**:
  - Test narrative structure extraction from known film synopsis
  - Test divergence point generation
  - Test butterfly cascade analysis
  - Test genre swap analysis
  - Test director style profile loading

**Dependencies:** Steps 9, 10, 12
**Risk:** Medium -- narrative analysis quality is subjective
**Complexity:** High

#### Step 14. Implement Writer Agent

**Files:**
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\app\agents\writer.py`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\tests\unit\test_writer.py`

**Actions:**
- Agent function: `async def writer_agent(state: FilmContext) -> dict`
- Takes full enriched + analyzed context and generates alternate ending
- Mode-specific prompts:
  - **Standard/Butterfly**: "Given the divergence at [moment], where [change] happens instead, write the alternate ending..."
  - **Genre Swap**: "Rewrite the ending of [title] as if it were a [target_genre] film. Maintain the same characters and core arc but transform tone, imagery, and resolution..."
  - **Director's Cut**: "Rewrite the ending of [title] in the style of [director]. Apply their signature techniques: [style markers from analyst]..."
- Output format for MVP: narrative prose (800-2000 words)
- Uses Claude Sonnet (creative model) for maximum prose quality
- Includes critic feedback in prompt if this is iteration 2 (feedback loop)
- Prompt structure: system message (role + constraints) + user message (context + task)
- **Tests (TDD)**:
  - Test prompt construction for each mode (verify all context variables are included)
  - Test word count enforcement (mock LLM, verify post-processing)
  - Test feedback incorporation on iteration 2
  - Test error handling when LLM fails

**Dependencies:** Steps 9, 10, 13
**Risk:** High -- creative quality is the product's core value proposition
**Complexity:** High

#### Step 15. Implement Critic Agent

**Files:**
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\app\agents\critic.py`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\tests\unit\test_critic.py`

**Actions:**
- Agent function: `async def critic_agent(state: FilmContext) -> dict`
- Takes the generated ending + original context and scores it on 5 axes (0-10 each):
  - **Coherence**: Does the ending logically follow from the divergence point?
  - **Creativity**: Is it surprising and original?
  - **Fidelity**: Are the characters consistent with their established personalities?
  - **Surprise**: Does it subvert expectations meaningfully?
  - **Overall**: Weighted average (coherence 0.3, creativity 0.25, fidelity 0.25, surprise 0.2)
- Also produces:
  - `feedback`: specific actionable feedback for the Writer (2-3 sentences)
  - `plot_holes`: list of identified logical inconsistencies
- Uses GPT-4o-mini with structured JSON output (enforced schema for scores)
- Decision logic: if `overall >= 6` OR `iteration_count >= 2`, proceed to formatting. Otherwise, return state with incremented `iteration_count` and feedback for Writer retry.
- **Tests (TDD)**:
  - Test score parsing from LLM response
  - Test pass/fail threshold logic (score >= 6 passes, < 6 fails on first iteration)
  - Test max iteration enforcement (always passes on iteration 2)
  - Test feedback format

**Dependencies:** Steps 9, 10, 14
**Risk:** Medium -- scoring consistency
**Complexity:** Medium

#### Step 16. Implement Output Formatter Agent

**Files:**
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\app\agents\output_formatter.py`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\tests\unit\test_output_formatter.py`

**Actions:**
- Agent function: `async def output_formatter_agent(state: FilmContext) -> dict`
- For MVP, formats the narrative prose output with:
  - Title header
  - Mode badge (Butterfly Effect / Genre Swap / Director's Cut)
  - Film title and divergence point summary
  - The alternate ending text
  - Critic scores summary
- Output as structured JSON with sections for frontend rendering
- Returns final state with `status: completed`
- **Tests (TDD)**:
  - Test output structure contains all required sections
  - Test each mode produces correct badge
  - Test scores are included when present

**Dependencies:** Steps 9, 15
**Risk:** Low
**Complexity:** Low

#### Step 17. Build LangGraph state machine

**Files:**
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\app\agents\graph.py`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\app\agents\orchestrator.py`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\tests\integration\test_graph.py`

**Actions:**
- `orchestrator.py`: routing functions
  - `should_retry(state) -> str`: returns `"writer"` if score < 6 and iteration < 2, else `"formatter"`
  - `route_entry(state) -> str`: always starts at `"context_enrichment"` (simple for MVP)
- `graph.py`: LangGraph `StateGraph` definition
  ```
  Entry -> context_enrichment -> story_analyst -> writer -> critic -> [conditional: retry or format] -> output_formatter -> END
  ```
  - The conditional edge after critic is the feedback loop (max 2 iterations)
  - Each node wraps the agent function and handles errors (catches exceptions, sets error state)
  - Graph is compiled once at module level (singleton)
- `run_graph(title, mode, preferences) -> FilmContext`: convenience function that creates initial state and invokes the compiled graph
- **Integration tests**:
  - Test full graph execution with mocked LLM calls -> verify state transitions
  - Test feedback loop triggers when critic score < 6
  - Test feedback loop terminates after 2 iterations
  - Test error in any agent -> graceful failure with error state
  - Test each mode (butterfly, genre_swap, director_cut) routes correctly

**Dependencies:** Steps 12, 13, 14, 15, 16 (all agents)
**Risk:** High -- this is the critical integration point
**Complexity:** High

---

### Sub-Phase 1D: API Endpoints and Async Processing (Days 10-13)

#### Step 18. Implement Celery worker for async generation

**Files:**
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\app\workers\generation_task.py`

**Actions:**
- Celery app configuration using Redis as broker and result backend
- Task: `generate_alternate_ending(generation_id: str, title: str, mode: str, preferences: dict)`
  1. Update generation status to `processing` in DB
  2. Call `run_graph(title, mode, preferences)`
  3. On success: update generation with result, scores, status `completed`
  4. On failure: update generation with error message, status `failed`
- Task has a soft time limit of 120 seconds, hard limit of 150 seconds
- Retry policy: 1 retry with 10-second delay on transient errors (API timeouts)

**Dependencies:** Steps 6, 17
**Risk:** Medium -- async error handling complexity
**Complexity:** Medium

#### Step 19. Implement film search endpoint

**Files:**
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\app\api\schemas\film.py`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\app\api\endpoints\films.py`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\tests\integration\test_api_films.py`

**Actions:**
- Schema: `FilmSearchRequest(title: str)`, `FilmContextResponse` (mirrors enriched FilmContext fields)
- Endpoint: `POST /api/v1/films/search`
  1. Validate title (non-empty, max 200 chars)
  2. Check cache for existing enriched context
  3. If not cached, run context enrichment agent only (not full graph)
  4. Store/update Film in database
  5. Return enriched context with divergence points
- This endpoint is called first so the user can see the film context and choose a mode before generation
- Rate limit: 10 requests per minute per IP
- **Tests**:
  - Test valid title returns enriched context
  - Test empty title returns 422
  - Test cache hit avoids re-enrichment
  - Test rate limiting

**Dependencies:** Steps 7, 12
**Risk:** Low
**Complexity:** Medium

#### Step 20. Implement generation endpoints

**Files:**
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\app\api\schemas\generation.py`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\app\api\endpoints\generations.py`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\tests\integration\test_api_generations.py`

**Actions:**
- Schemas:
  - `GenerationRequest`: film_id (UUID), mode (enum), preferences (dict: target_genre?, director_style?, butterfly_moment?, butterfly_change?)
  - `GenerationStatusResponse`: id, status, progress_message
  - `GenerationResultResponse`: id, film_title, mode, alternate_ending, scores, created_at
- Endpoints:
  - `POST /api/v1/generations` -- creates Generation record (status: pending), dispatches Celery task, returns generation ID immediately
  - `GET /api/v1/generations/{id}` -- returns current status or completed result
  - `GET /api/v1/generations/{id}/stream` -- SSE endpoint that polls generation status every 2 seconds and streams status updates, then the final result
- Input validation:
  - film_id must exist in DB
  - Mode-specific required fields: butterfly mode requires butterfly_moment + butterfly_change, genre_swap requires target_genre, director_cut requires director_style
  - director_style must be one of the 8 supported directors
- Rate limit: 5 generations per hour per IP (MVP, no auth yet)
- **Tests**:
  - Test generation creation returns ID + pending status
  - Test polling returns status transitions
  - Test completed generation returns full result
  - Test validation errors for missing mode-specific fields
  - Test rate limiting

**Dependencies:** Steps 7, 18
**Risk:** Medium -- SSE streaming correctness
**Complexity:** High

#### Step 21. Implement SSE streaming endpoint

**Files:**
- Already in `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\app\api\endpoints\generations.py` (the `/stream` endpoint from Step 20)

**Actions:**
- Use FastAPI's `StreamingResponse` with `text/event-stream` content type
- Event format: `data: {"status": "enriching", "message": "Searching for film information..."}\n\n`
- Status messages per phase:
  - `enriching`: "Searching for film information..."
  - `analyzing`: "Analyzing narrative structure..."
  - `writing`: "Crafting your alternate ending..."
  - `critiquing`: "Quality review in progress..."
  - `writing` (iteration 2): "Refining based on feedback..."
  - `formatting`: "Preparing final output..."
  - `completed`: includes full result payload
  - `failed`: includes error message
- Poll generation status from DB every 2 seconds
- Timeout after 180 seconds with error event
- Include `Cache-Control: no-cache` and `Connection: keep-alive` headers

**Dependencies:** Step 20
**Risk:** Medium -- SSE connection management, timeouts
**Complexity:** Medium

---

### Sub-Phase 1E: Frontend (Days 11-17)

#### Step 22. Create TypeScript types and API client

**Files:**
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\frontend\src\types\index.ts`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\frontend\src\lib\api.ts`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\frontend\src\lib\sse.ts`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\frontend\src\lib\constants.ts`

**Actions:**
- `types/index.ts`: Mirror backend schemas in TypeScript
  - `FilmContext`, `Character`, `NarrativeMap`, `DivergencePoint`, `CriticScore`
  - `GenerationMode`, `OutputFormat`, `GenerationStatus` enums
  - `ApiResponse<T>` generic type
- `lib/api.ts`: Fetch wrapper with:
  - Base URL from env
  - Automatic JSON parsing
  - Error handling (non-2xx -> throw with message from response)
  - Methods: `searchFilm(title)`, `createGeneration(request)`, `getGeneration(id)`
- `lib/sse.ts`: SSE connection helper
  - `connectToStream(generationId, onEvent, onError, onComplete)` function
  - Uses `EventSource` API
  - Auto-reconnect on connection drop (max 3 retries)
  - Parses JSON data from events
- `lib/constants.ts`: Static data
  - `DIRECTORS`: array of { id, name, description, style_keywords }
  - `GENRES`: array of genre options for Genre Swap
  - `MODES`: array of { id, name, description, icon }

**Dependencies:** Step 3
**Risk:** Low
**Complexity:** Low

#### Step 23. Create Zustand store

**Files:**
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\frontend\src\stores\generation-store.ts`

**Actions:**
- Store state:
  - `filmContext: FilmContext | null`
  - `selectedMode: GenerationMode | null`
  - `preferences: Record<string, string>` (mode-specific options)
  - `generationId: string | null`
  - `generationStatus: GenerationStatus | null`
  - `statusMessage: string`
  - `result: GenerationResult | null`
  - `error: string | null`
  - `isSearching: boolean`
  - `isGenerating: boolean`
- Actions (all create new state, no mutation):
  - `searchFilm(title)` -> calls API, sets filmContext
  - `setMode(mode)` -> sets selectedMode, resets preferences
  - `setPreference(key, value)` -> returns new preferences object
  - `startGeneration()` -> calls API, connects SSE, updates status
  - `reset()` -> returns to initial state
- SSE integration: `startGeneration` connects to stream, updates `generationStatus` and `statusMessage` on each event, sets `result` on completion

**Dependencies:** Steps 22
**Risk:** Low
**Complexity:** Medium

#### Step 24. Build landing page

**Files:**
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\frontend\src\app\page.tsx`

**Actions:**
- Hero section: large title "CineAgent", tagline "Reimagine any film's ending with AI", CTA button linking to `/generate`
- Three feature cards: Butterfly Effect, Genre Swap, Director's Cut -- each with icon, title, 1-line description
- Dark cinema theme: deep navy/black background, gold/amber accent color, film reel or clapperboard decorative elements
- Responsive design (mobile-first)
- Uses shadcn/ui Card, Button components
- Framer Motion entrance animations (fade up on scroll)

**Dependencies:** Step 3
**Risk:** Low
**Complexity:** Low

#### Step 25. Build film search component

**Files:**
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\frontend\src\components\film-search.tsx`

**Actions:**
- Large, prominent text input with search icon
- Debounced input (300ms) -- but for MVP, search triggers on Enter or button click, not autocomplete
- Loading state with skeleton animation while searching
- On successful search, display film context card: title, genre, synopsis preview (truncated), character names
- Error state: "Film not found" message with option to try different title
- Uses Zustand `searchFilm` action
- Accessible: proper labels, keyboard navigation, focus management

**Dependencies:** Steps 22, 23
**Risk:** Low
**Complexity:** Medium

#### Step 26. Build mode selector component

**Files:**
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\frontend\src\components\mode-selector.tsx`

**Actions:**
- Three large clickable cards in a row (stack on mobile):
  - **Butterfly Effect**: butterfly icon, "Change one moment, alter everything"
  - **Genre Swap**: masks/theater icon, "Same story, different genre"
  - **Director's Cut**: camera/director chair icon, "Reimagined by a master"
- Selected card has highlighted border (gold/amber)
- Only shown after film context is loaded
- Uses Zustand `setMode` action

**Dependencies:** Steps 22, 23
**Risk:** Low
**Complexity:** Low

#### Step 27. Build mode-specific input components

**Files:**
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\frontend\src\components\butterfly-input.tsx`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\frontend\src\components\genre-picker.tsx`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\frontend\src\components\director-picker.tsx`

**Actions:**
- **butterfly-input.tsx**:
  - Displays list of divergence points from film context as selectable items
  - Text input for "What changes?" (the butterfly_change)
  - Both fields required before generation can start
- **genre-picker.tsx**:
  - Grid of genre cards (Horror, Comedy, Romance, Sci-Fi, Thriller, Musical, Western, Film Noir, Animation, Documentary)
  - Single selection, highlighted when selected
- **director-picker.tsx**:
  - Grid of 8 director cards with name and brief style description
  - Single selection, highlighted when selected
- Each component updates Zustand `preferences` via `setPreference`
- Shown conditionally based on selected mode

**Dependencies:** Steps 22, 23, 26
**Risk:** Low
**Complexity:** Low

#### Step 28. Build generation streaming component

**Files:**
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\frontend\src\components\generation-stream.tsx`

**Actions:**
- Animated status display showing current phase:
  - Step indicator (1-5) with progress bar
  - Current phase name + message (from SSE events)
  - Each completed phase shows checkmark
  - Animated loading indicator for active phase
- Uses Framer Motion for smooth transitions between phases
- On error: displays error message with "Try Again" button
- On completion: smooth transition to result display
- Accessibility: live region for screen readers announcing status changes

**Dependencies:** Steps 22, 23
**Risk:** Medium -- animation smoothness, SSE reliability
**Complexity:** Medium

#### Step 29. Build result display component

**Files:**
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\frontend\src\components\result-card.tsx`
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\frontend\src\components\score-display.tsx`

**Actions:**
- **result-card.tsx**:
  - Mode badge at top (color-coded)
  - Film title and divergence point summary
  - The alternate ending text (formatted prose with paragraph breaks)
  - Critic scores section (uses score-display)
  - Action buttons: "Generate Another", "Try Different Mode", "Copy to Clipboard"
  - Smooth entrance animation
- **score-display.tsx**:
  - 4 score bars (coherence, creativity, fidelity, surprise) with labels and numeric values
  - Color coding: red (0-3), yellow (4-6), green (7-10)
  - Overall score prominently displayed
  - Uses shadcn/ui Progress component for bars

**Dependencies:** Steps 22, 23
**Risk:** Low
**Complexity:** Low

#### Step 30. Build main generation page

**Files:**
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\frontend\src\app\generate\page.tsx`

**Actions:**
- Orchestrates the full user flow as a single-page wizard:
  1. Film search (always visible at top, collapsible after search)
  2. Film context display + mode selector (shown after successful search)
  3. Mode-specific inputs (shown after mode selection)
  4. "Generate" button (enabled when all required inputs are filled)
  5. Generation streaming display (replaces inputs during generation)
  6. Result display (replaces streaming on completion)
- Back navigation between steps
- "Start Over" button always accessible
- Reads all state from Zustand store
- Responsive layout: single column on mobile, wider content area on desktop

**Dependencies:** Steps 25, 26, 27, 28, 29
**Risk:** Medium -- state management complexity across wizard steps
**Complexity:** High

---

### Sub-Phase 1F: Integration, Testing, and Deployment (Days 17-21)

#### Step 31. End-to-end integration testing

**Files:**
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\tests\e2e\test_full_pipeline.py`

**Actions:**
- Test the complete flow: API call -> agent graph -> result
- Test each mode end-to-end with a well-known film (e.g., "The Matrix")
- Use real LLM calls (with very low token limits for cost control) or comprehensive mocks
- Verify:
  - Film search returns valid enriched context
  - Generation request returns ID and starts processing
  - Polling eventually returns completed result
  - Result contains all expected fields
  - Scores are within valid ranges
  - Status transitions follow expected order

**Dependencies:** Steps 17, 18, 19, 20
**Risk:** Medium -- flaky tests with real LLM calls
**Complexity:** Medium

#### Step 32. Deployment configuration

**Files:**
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\Dockerfile` (finalize)
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\frontend\Dockerfile` (finalize)
- `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\docker-compose.yml` (finalize)

**Actions:**
- Backend Dockerfile: multi-stage build, Python 3.11-slim base, install deps from pyproject.toml, run uvicorn
- Frontend Dockerfile: multi-stage build, Node 20-alpine, build Next.js, serve with Node
- docker-compose.yml: all services with health checks, proper networking, volume mounts for DB data
- Environment variable documentation in both `.env.example` files
- Verify `docker compose up` starts all services and they communicate correctly

**Dependencies:** All previous steps
**Risk:** Medium -- Docker networking, environment parity
**Complexity:** Medium

#### Step 33. Monitoring and observability setup

**Files:**
- Integration into `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\backend\app\main.py`
- Integration into `C:\Users\yanim\OneDrive\Documents\projects\cineAgent\frontend\next.config.js`

**Actions:**
- Backend: Add structured logging (JSON format) with request IDs
- Backend: Add request duration logging middleware
- Backend: Log all LLM calls with token counts, latency, model used
- Frontend: Add basic error boundary component
- Both: Prepare Sentry integration points (import + init, but actual DSN via env var -- optional for MVP)
- Add `/api/v1/metrics` endpoint returning: total generations, success rate, average latency, cache hit rate

**Dependencies:** Steps 7, 30
**Risk:** Low
**Complexity:** Low

---

## Phase 2: Engagement Features (Weeks 4-7) -- High-Level Plan

### Scenario + Interactive Output Formats
- Extend Writer Agent with screenplay formatting prompts
- Implement Tree Builder Agent for interactive mode
- Add format selection to frontend mode options
- Build interactive tree viewer (React Flow)

### Debate Mode
- Spin up 2 Writer Agent instances with different creative directives
- Critic Agent scores both, provides comparative analysis
- Frontend: side-by-side display with vote buttons
- Store vote results in database

### POV Switch
- New mode in Story Analyst that identifies secondary characters
- Writer Agent prompt variant: rewrite from specific character's perspective
- Frontend: character selector from enriched film context

### Co-Write Mode
- WebSocket endpoint for real-time back-and-forth
- User writes a paragraph, AI continues, alternating
- Frontend: collaborative editor with turn indicator
- Session persistence in Redis

### User Accounts
- NextAuth.js integration (Google, GitHub, email)
- User table in database, link generations to users
- Generation history page
- Basic profile page

---

## Phase 3: Community Features (Weeks 8-12) -- High-Level Plan

### Interactive Narrative Tree Visualization
- D3.js or React Flow tree rendering
- Clickable nodes showing alternate paths
- Shared tree URLs

### Community Gallery
- Public feed of user-generated endings
- Upvote/downvote system
- Leaderboard (most creative, most voted)
- Badge system (first generation, 10 generations, genre master, etc.)

### Social Sharing
- OG card generation (dynamic image with film title + mode + snippet)
- Share to Twitter/X, Reddit, copy link
- Public result pages with SEO

---

## Testing Strategy

### Unit Tests (80%+ coverage target)
- Every agent function tested in isolation with mocked LLM calls
- Repository methods tested with test database
- Service layer tested with mocked dependencies
- Frontend components tested with React Testing Library

### Integration Tests
- Full LangGraph execution with mocked LLMs
- API endpoints with test database and mocked Celery
- Frontend API client with MSW (Mock Service Worker)

### End-to-End Tests
- Complete user flow: enter title -> select mode -> generate -> view result
- Test with 2-3 well-known films per mode
- Can use real LLM calls in a nightly CI job (with budget cap)

---

## Risks and Mitigations

| Risk | Probability | Impact | Mitigation |
|------|------------|--------|------------|
| **LLM hallucination on film facts** | Medium | High | Cross-check web search results, Critic Agent flags inconsistencies, add disclaimer in UI: "AI-generated content may not be factually accurate" |
| **API cost explosion during development** | High | High | Use GPT-4o-mini for all development/testing, set daily spending alerts, implement per-user rate limits from day 1, cache aggressively (24h for film context) |
| **LangGraph complexity / debugging difficulty** | Medium | Medium | Build and test each agent independently before graph integration, extensive logging at each state transition, graph visualization for debugging |
| **SSE streaming reliability** | Medium | Medium | Implement reconnection logic on frontend, fallback to polling if SSE fails, timeout after 180s |
| **Search API returns poor results for obscure films** | Medium | Low | Fallback prompt asking user to provide synopsis manually, graceful degradation |
| **Generation takes > 30 seconds** | High | Medium | Show progress streaming so user knows work is happening, cache film context to skip enrichment on repeat titles, parallelize independent agent work where possible |
| **Writer Agent produces low-quality endings** | Medium | High | Critic feedback loop (max 2 iterations), use Claude Sonnet for creative writing, carefully crafted prompts with examples |

---

## Critical Path

The critical path for Phase 1 MVP is:

```
Step 1 (repo) -> Step 2 (backend scaffold) -> Step 9 (state) -> Step 10 (LLM factory)
-> Step 11 (search) -> Step 12 (Context Agent) -> Step 13 (Analyst Agent)
-> Step 14 (Writer Agent) -> Step 15 (Critic Agent) -> Step 17 (Graph)
-> Step 18 (Celery) -> Step 20 (API endpoints) -> Step 31 (E2E tests)
```

The frontend (Steps 22-30) can be developed **in parallel** with the agent system (Steps 12-17) once the API schemas are defined (after Step 9). The frontend team/effort can mock API responses and work independently.

---

## Success Criteria for Phase 1

- [ ] User can enter a film title and receive enriched context (synopsis, characters, themes, divergence points)
- [ ] User can generate an alternate ending in Butterfly Effect mode
- [ ] User can generate an alternate ending in Genre Swap mode
- [ ] User can generate an alternate ending in Director's Cut mode (8 directors)
- [ ] Generation shows real-time progress via SSE streaming
- [ ] Critic Agent scores every ending and triggers retry if score < 6/10
- [ ] Results display the alternate ending with scores
- [ ] Film context is cached for 24 hours (no redundant searches)
- [ ] Rate limiting prevents abuse (5 generations/hour/IP)
- [ ] P50 latency < 20 seconds, P95 < 45 seconds (acceptable for MVP)
- [ ] All backend unit tests pass with 80%+ coverage
- [ ] Application runs via `docker compose up` with no manual steps beyond env vars
- [ ] CI pipeline passes lint, type check, and tests on every push

---

This plan is ready for your review. I will not write any code until you confirm the plan or request changes. Let me know if you want me to adjust scope, reorder priorities, add detail to any specific step, or modify the architecture decisions.