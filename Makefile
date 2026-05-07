.PHONY: help install install-api install-web migrate seed dev dev-api dev-web test test-api test-web lint lint-api lint-web typecheck typecheck-api typecheck-web e2e bench bench-smoke bench-regress clean

help:
	@echo "Targets:"
	@echo "  install        Install api + web deps"
	@echo "  migrate        Run Django migrations"
	@echo "  seed           Seed plans + a demo user"
	@echo "  dev            Run both services (web + api) — uses honcho if installed, else two terminals"
	@echo "  test           Run all tests (api + web)"
	@echo "  lint           Lint api + web"
	@echo "  typecheck      Typecheck api (mypy) + web (tsc)"
	@echo "  e2e            Run Playwright e2e suite"
	@echo "  clean          Remove build artifacts"

install: install-api install-web

install-api:
	cd apps/api && poetry install --no-root

install-web:
	cd apps/web && pnpm install --frozen-lockfile

migrate:
	cd apps/api && poetry run python manage.py migrate

seed:
	cd apps/api && poetry run python manage.py seed_demo

dev-api:
	cd apps/api && poetry run python manage.py runserver 0.0.0.0:8000

dev-web:
	cd apps/web && pnpm dev

dev:
	@echo "Run 'make dev-api' and 'make dev-web' in separate terminals, or use docker compose up"

test: test-api test-web

test-api:
	cd apps/api && poetry run pytest

test-web:
	cd apps/web && pnpm test --run

lint: lint-api lint-web

lint-api:
	cd apps/api && poetry run ruff check .

lint-web:
	cd apps/web && pnpm lint

typecheck: typecheck-api typecheck-web

typecheck-api:
	cd apps/api && poetry run mypy apps config

typecheck-web:
	cd apps/web && pnpm typecheck

e2e:
	cd apps/web && pnpm exec playwright test

bench:
	cd apps/api && poetry run python ../../bench/load.py --users 100 --duration 300

bench-smoke:
	cd apps/api && poetry run python ../../bench/load.py --users 10 --duration 30

bench-regress:
	@CURRENT=$$(ls -t bench/results/*.json | head -1); \
	if [ -z "$$CURRENT" ]; then echo "no bench result found; run make bench or bench-smoke first" >&2; exit 1; fi; \
	cd apps/api && poetry run python ../../bench/regress.py --baseline ../../bench/baseline.json --current ../../$$CURRENT

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type d -name .pytest_cache -exec rm -rf {} +
	find . -type d -name .mypy_cache -exec rm -rf {} +
	find . -type d -name .ruff_cache -exec rm -rf {} +
	rm -rf apps/web/.next apps/web/node_modules apps/web/coverage apps/web/playwright-report
	rm -rf apps/api/.venv apps/api/htmlcov apps/api/coverage.xml
