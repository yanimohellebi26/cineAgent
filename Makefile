PY      := backend/.venv/bin/python
PIP     := $(PY) -m pip
FILMS   ?= "The Matrix" "Titanic" "Spirited Away"
API_PORT ?= 8000
# Contact sent to Wikipedia in the User-Agent (required by Wikimedia) unless set.
REPO_URL := https://github.com/yanimohellebi26/cineAgent

.PHONY: help setup setup-backend setup-frontend dev-backend dev-frontend test lint \
        lint-backend lint-frontend format typecheck build e2e e2e-record docker-up docker-down

help:
	@grep -E '^[a-z-]+:.*?## ' $(MAKEFILE_LIST) | awk -F':.*?## ' '{printf "  %-16s %s\n", $$1, $$2}'

setup: setup-backend setup-frontend ## Install backend (venv) and frontend dependencies

setup-backend: ## Create backend/.venv and install the backend with dev extras
	test -d backend/.venv || python3 -m venv backend/.venv
	$(PIP) install -q --upgrade pip
	$(PIP) install -q -e "backend[dev]"

setup-frontend: ## Install frontend dependencies
	cd frontend && npm install

dev-backend: ## Run the API on :8000 (reads backend/.env; API_PORT=... to change)
	cd backend && .venv/bin/uvicorn app.main:create_app --factory --reload --port $(API_PORT)

dev-frontend: ## Run the Next.js app on :3000
	cd frontend && npm run dev

test: ## Backend test suite (offline: fake LLM, mocked HTTP)
	cd backend && .venv/bin/python -m pytest -q

lint: lint-backend lint-frontend ## Ruff (backend) + ESLint (frontend)

lint-backend: ## Ruff lint + format check
	cd backend && .venv/bin/ruff check . && .venv/bin/ruff format --check .

lint-frontend: ## ESLint
	cd frontend && npm run lint

format: ## Auto-format the backend
	cd backend && .venv/bin/ruff check --fix . && .venv/bin/ruff format .

typecheck: ## TypeScript type check
	cd frontend && npx tsc --noEmit

build: ## Production build of the frontend
	cd frontend && npm run build

e2e: ## Full pipeline on 3 films with the provider configured in backend/.env
	cd backend && WIKIPEDIA_CONTACT="$${WIKIPEDIA_CONTACT:-$(REPO_URL)}" \
		timeout 600 .venv/bin/python -m scripts.e2e $(FILMS)

e2e-record: ## Same, and save the results to docs/examples (Markdown) and app/examples (JSON)
	cd backend && WIKIPEDIA_CONTACT="$${WIKIPEDIA_CONTACT:-$(REPO_URL)}" \
		timeout 600 .venv/bin/python -m scripts.e2e --save ../docs/examples --record app/examples $(FILMS)

docker-up: ## Start backend + frontend with Docker Compose
	docker compose up --build -d

docker-down: ## Stop and remove the containers
	docker compose down
