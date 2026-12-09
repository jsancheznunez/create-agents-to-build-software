# Thin wrapper. The logic lives in scripts/devctl.py (works without make, e.g. on Windows:
# py scripts\devctl.py up). Override the interpreter with: make PY=python3.12 ci
PY ?= python3
DEVCTL = $(PY) scripts/devctl.py

.PHONY: help install up down reset logs credentials retention smoke local ci lint format typecheck test audit

help:
	@$(DEVCTL) --help

install:
	$(PY) -m pip install -r requirements-dev.lock

# Docker path
up:
	@$(DEVCTL) up
down:
	@$(DEVCTL) down
reset:
	@$(DEVCTL) reset
logs:
	@$(DEVCTL) logs
credentials:
	@$(DEVCTL) credentials
retention:
	@$(DEVCTL) retention
smoke:
	@$(DEVCTL) smoke

# No-Docker path
local:
	@$(DEVCTL) local

# Checks (host Python)
ci:
	@$(DEVCTL) ci
lint:
	$(PY) -m ruff check .
	$(PY) -m ruff format --check .
format:
	$(PY) -m ruff format .
typecheck:
	$(PY) -m mypy src
test:
	$(PY) -m pytest -q
audit:
	$(PY) -m pip_audit -r requirements.lock
