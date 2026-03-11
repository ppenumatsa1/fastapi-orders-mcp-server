SHELL := /bin/bash
COMPOSE ?= docker compose
COMPOSE_FILE ?= docker-compose.yml
PYTHON ?= python3

.PHONY: help setup deps precommit migrate seed up up-build down lint format test mcp-run mcp-test

help: ## Display available targets
	@grep -E '^[a-zA-Z_-]+:.*##' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*## "}; {printf "  %-12s %s\n", $$1, $$2}'

setup: deps precommit up migrate seed ## Bootstrap the local environment

deps: ## Install Python dependencies into the active environment
	$(PYTHON) -m pip install '.[dev]'
	rm -rf build

precommit: ## Install git hooks for lint/format enforcement
	@if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then \
		pre-commit install; \
	else \
		echo "Skipping pre-commit install (not inside a git repository)."; \
	fi

migrate: ## Apply the latest Alembic migrations
	@if [ -n "$$($(COMPOSE) -f $(COMPOSE_FILE) ps -q api)" ]; then \
		$(COMPOSE) -f $(COMPOSE_FILE) exec -T api sh -lc "python -m alembic upgrade head"; \
	else \
		bash ./infra/scripts/run_migrations.sh; \
	fi

seed: ## Seed the database with baseline ORDER data
	@if [ -n "$$($(COMPOSE) -f $(COMPOSE_FILE) ps -q api)" ]; then \
		$(COMPOSE) -f $(COMPOSE_FILE) exec -T api sh -lc "python scripts/seed_data.py"; \
	else \
		$(PYTHON) scripts/seed_data.py; \
	fi

up: ## Start the Docker Compose stack (API + PostgreSQL)
	$(COMPOSE) -f $(COMPOSE_FILE) up -d

up-build: ## Rebuild images and start the Docker Compose stack
	$(COMPOSE) -f $(COMPOSE_FILE) up --build -d

down: ## Stop the Docker Compose stack
	$(COMPOSE) -f $(COMPOSE_FILE) down

lint: ## Run Ruff checks
	./scripts/lint.sh

format: ## Run isort followed by Black
	./scripts/format.sh

test: ## Execute pytest suite
	./scripts/test.sh

mcp-run: ## Run the API app with mounted MCP endpoint
	$(PYTHON) -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

mcp-test: ## Run MCP-specific tests
	$(PYTHON) -m pytest tests/test_mcp_auth.py tests/test_mcp_orders.py
