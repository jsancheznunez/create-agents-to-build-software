---
id: TASK-004
from: devops-engineer
to: [software-developer, code-reviewer, qa-tester, documentation-specialist]
branch: incident-app-work
status: IN_REVIEW
---
## What changed

| File | Change |
|---|---|
| `Dockerfile` | Multi-stage (builder: venv from `requirements.lock`, `compile_catalogues`, `collectstatic`; runtime: `python:3.12-slim-bookworm`, uid 10001, code root-owned, `/data/media` owned by 10001, `HEALTHCHECK /healthz`, entrypoint `sh docker/entrypoint-web.sh`) |
| `docker/entrypoint-web.sh`, `docker/entrypoint-worker.sh` | LF (forced by `.gitattributes`). Web: bootstrap, migrate, `check_translations` (warn), `seed_demo --if-empty` when `DEMO_MODE` true, gunicorn 3x4, timeout 120, `--worker-tmp-dir /dev/shm`, no access log. Worker: `run_worker` only |
| `compose.yaml` | `web`, `worker` (waits for web healthy, heartbeat healthcheck, 30 s grace), `mailpit` under profile `email`; volume `appdata`; `read_only`, tmpfs `/tmp`, `cap_drop ALL`, `no-new-privileges`, mem and pids limits, log rotation; ports `${WEB_BIND:-127.0.0.1}:${WEB_PORT:-8000}:8000`; `.env` optional |
| `compose.lan.yaml` | Optional LAN override (staff area off), with a warning |
| `scripts/devctl.py` | stdlib only: `init up down reset logs credentials retention smoke local ci` |
| `Makefile` | thin wrapper over devctl (`PY=python3` override) |
| `.dockerignore`, `.env.example` | tightened; header comment updated |

`run_worker` (WP-014) already touches `/tmp/worker.heartbeat` (after each cycle, and every 60 s while sleeping), so no change request was needed for it. `.gitattributes` already forces LF for `*.sh`.

## How to run / test it

Docker (Compose >= 2.24, internet for the first build; fresh clone needs no `.env`):

```
docker compose up --build            # foreground
python3 scripts/devctl.py up         # same, detached and waits until healthy   (Windows: py scripts\devctl.py up)
python3 scripts/devctl.py credentials   # = docker compose exec web python -m incident_reporting show_demo_credentials
python3 scripts/devctl.py down       # keep data
python3 scripts/devctl.py reset      # DELETES the volume, asks first (--yes to skip)
python3 scripts/devctl.py smoke      # throwaway project "incident-smoke" on a free port
```
Open http://localhost:8000. Email profile: `COMPOSE_PROFILES=email` in `.env`. Make: `make up|down|reset|credentials|smoke|ci|local`.

No Docker (host Python 3.12+; 3.13 also works, see limits):

```
python3 -m pip install -r requirements.lock      # a venv is recommended
python3 scripts/devctl.py local                  # http://127.0.0.1:8000 ; data in ./data
python3 scripts/devctl.py local --reset          # delete ./data first (asks)
python3 scripts/devctl.py smoke --url http://127.0.0.1:8000   # check it from a second terminal
```
`local` ignores `.env`; set variables in the shell instead (they win over its defaults).

Local CI: `python3 scripts/devctl.py ci` runs ruff check, ruff format --check, mypy, pytest, an `.env.example` check and pip-audit (warns when offline; `--strict-audit` fails; `--strict-python` fails on a Python other than `.python-version`).

## Verified in this task

- `devctl ci` on Python 3.13: lint pass, format pass (279 files), mypy pass (165 files), pytest 1591 passed 1 skipped, `.env.example` check ok, pip-audit no known vulnerabilities.
- `compose.yaml` parses as YAML (PyYAML). `compose.lan.yaml` uses the Compose-only `!override` tag, which PyYAML cannot parse, so it was read by eye only.
- `devctl local` ran bootstrap and `compile_catalogues` correctly, then stopped at `collectstatic` (below).

## Update (software-developer, 2026-12-09): no-Docker path verified end to end

- The `leaflet.js` change request below is DONE: the `sourceMappingURL` line is deleted and the Dockerfile `sed` workaround is removed.
- Verified for real on host Python 3.13 with a driver script (`/tmp/devon-driver/check_local.py`, outside the repo): it started `python3 scripts/devctl.py local --port 8765` on a fresh temp `DATA_DIR`, then fetched with urllib: `/` 200, `/report` (303 to `/report/check`) 200, `/reports` (public browse list; there is no `/browse/` route) 200, `/staff/sign-in` 200, `/healthz` 200. The log shows bootstrap, `compile_catalogues`, `collectstatic`, `migrate`, `seed_demo` (40 reports, 3 accounts), `show_demo_credentials`, then `runserver`. The server was stopped afterwards.
- Exact command: `python3 scripts/devctl.py local` (prepare only: add `--no-run`; other port: `--port N`; fresh data: `--reset`).
- Still unverified: everything Docker (no daemon here), `compose.lan.yaml`, base image tags.

## Found defect: collectstatic fails (blocks BOTH paths) - FIXED, kept for history

`leaflet.js` (vendored, WP-001) ends with `//# sourceMappingURL=leaflet.js.map`, but the map file is not vendored. WhiteNoise `CompressedManifestStaticFilesStorage` raises `MissingFileError`, so `collectstatic` fails, and so would the image build and `devctl local`.

CHANGE REQUEST for software-developer: delete line 6 of `src/incident_reporting/core/static/core/vendor/leaflet-1.9.4/leaflet.js` (the sourceMappingURL comment), or vendor `leaflet.js.map`. One line; no behaviour change.

Meanwhile the Dockerfile removes that line in its build copy with `sed`, so the image build should not be blocked by it. `devctl local` has no such workaround (it must not edit tracked files) and prints the fix when it fails. After the one-line fix, the no-Docker path is expected to work, but it has not been run to the end.

## Contracts or schemas touched

None. `WEB_BIND`, `WEB_PORT`, `COMPOSE_PROFILES` are compose-only variables (CHANGE REQUEST for software-architect: list them in contracts section 11, or declare them out of scope).

## Unverified (honest list)

- **Docker build, compose up, healthchecks, read-only rootfs, non-root volume ownership, the smoke command and the worker heartbeat healthcheck were never run** (no Docker daemon here). Everything under "Docker" above is by reading only.
- `devctl local` past `collectstatic`: migrate, `seed_demo`, `show_demo_credentials`, `runserver`.
- `seed_demo` is still the WP-001 stub ("not built yet"), so there is no demo data until WP-015. `smoke` also expects the home page to contain `911` and "fictional demo data" and a CSP header; the demo label text comes from `footer.demo`.
- Base image tag `python:3.12-slim-bookworm` is a minor pin, not an exact patch or digest. Mailpit tag `axllent/mailpit:v1.21` and the variable names `MP_MAX_MESSAGES` and `MP_DISABLE_VERSION_CHECK` are from memory and unchecked (WP-016).
- `compose.lan.yaml` `ports: !override` needs Compose >= 2.24.
- Not built (lean scope): `ci.yml`, secret scan script, licence report / `THIRD_PARTY.md`, offline-asset check, image non-root check inside `ci`. No `.github/workflows` was written.
- Tests ran on Python 3.13 while the project targets 3.12 (ops-review issue 14). `uv` and `uv.lock` are not used; the image installs from `requirements.lock` (no hashes, ISS-006).

## Rollback

Everything here is local files. `git revert` the TASK-004 commit restores the WP-001 stubs. Data: `docker compose down` keeps the volume `incident-reporting_appdata`; only `reset` and `down -v` delete it.
