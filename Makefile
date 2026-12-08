# STUB from WP-001 part A. WP-004 (devops-engineer) owns this file and adds up/reset/smoke/audit
# and the devctl.py wrapper. Targets here work against the active Python environment.
.PHONY: install lint format typecheck test up down

install:
	python -m pip install -r requirements-dev.lock

lint:
	ruff check .
	ruff format --check .

format:
	ruff format .

typecheck:
	mypy src

test:
	pytest tests/unit tests/integration

up:
	docker compose up --build

down:
	docker compose down
