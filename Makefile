.PHONY: setup init test lint audit evals dev dream prune
UV = uv run --project backend

setup:
	uv sync --project backend --dev
init:
	./scripts/init.sh
test:
	$(UV) pytest -q backend/tests
lint:
	$(UV) ruff check backend
audit:
	$(UV) harness audit
evals:
	$(UV) harness evals
dev:
	$(UV) harness serve
dream:
	$(UV) harness dream
prune:
	$(UV) harness prune
