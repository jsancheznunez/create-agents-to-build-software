---
name: build-and-ci
description: Making the project build, run and test reproducibly - package scripts, lockfiles, Dockerfile and docker compose, environment configuration, and GitHub Actions pipelines for lint, type check, tests and builds. Use when setting up or changing how the project is built, run or checked.
---

# Build and CI

## Developer experience contract

Every project must support these commands (via npm scripts, a Makefile or a task runner), documented in the README:

| Command | Does |
|---|---|
| `install` | Install dependencies from the lockfile (`npm ci`, `pip install -r requirements.lock`, `uv sync`) |
| `dev` | Run the app locally with reload |
| `lint` / `format` | Static checks / auto-format |
| `typecheck` | Type checking |
| `test` | Unit + integration tests |
| `test:e2e` | End-to-end tests (Playwright) |
| `build` | Production build |

### Python projects (the default)

| Command | Python implementation |
|---|---|
| `install` | `uv sync` (or `python -m venv .venv && pip install -e ".[dev]"`) |
| `dev` | `uvicorn app.main:app --reload` (web) or `python -m <package>` (CLI) |
| `lint` / `format` | `ruff check .` / `ruff format .` |
| `typecheck` | `mypy src` |
| `test` | `pytest` (or `python -m unittest discover -s tests` for stdlib-only projects) |
| `test:e2e` | `pytest tests/e2e` (Playwright for Python) |
| `build` | `uv build` / `python -m build` (packages), or `docker build` (services) |

Expose these commands through a `Makefile` or `[project.scripts]` / task-runner entries, and pin the Python version in `.python-version` and `requires-python`.

## Reproducibility

- Commit the lockfiles. Pin runtime versions (`.nvmrc`, `engines`, `.python-version`).
- No global tools are assumed. Put dev tools in dev dependencies.
- `.env.example` lists every variable with safe placeholder values.

## Docker

- Use a multi-stage build: a builder stage, then a slim runtime stage. Run as a non-root user and keep only the needed files (`.dockerignore`).
- Pin base images to a specific version (a digest for production).
- Add a `HEALTHCHECK` or health endpoint (`/healthz`).
- `docker compose up` starts the app and its dependencies (db, cache) for local development.

## GitHub Actions pipeline (`.github/workflows/ci.yml`)

Runs on pull requests and on pushes to `main`:

1. Checkout, then set up the runtime with dependency caching.
2. `install` (from the lockfile), then `lint`, `typecheck`, `test` (with a service container for the db if needed), `build`.
3. `test:e2e` against the built app (can be a separate job).
4. Security: dependency audit and secret scan (see the secure-coding skill).
5. Upload test reports and coverage as artifacts.

Rules: set `permissions:` to least privilege (`contents: read` by default) and pin third-party actions to a version or SHA. Keep secrets in GitHub Secrets only and never echo them. Fail fast, and never ignore test failures with `|| true`.

## Definition of done for build changes

A clean checkout can run `install && lint && typecheck && test && build` successfully, and the CI workflow YAML is valid.
