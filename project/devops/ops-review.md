---
id: DEVOPS-001
title: Ops review of the local Docker Compose prototype (WP-004 input)
status: DRAFT
owner: devops-engineer
updated: 2026-12-08
links: [ADR-003, ADR-004, ADR-013, ADR-014, ADR-015, WP-004]
---
# Ops review: local Docker Compose prototype

## 1. Verdict

**APPROVE WITH CHANGES.** The design (web + worker + optional Mailpit, one named volume, SQLite WAL, localhost binds) is the simplest thing that meets REQ-150/151 and needs no new M-type decision. Nothing blocks WP-004. The 14 items in section 2 should be folded into WP-004 (most are devops-owned details); items marked CR need a change request to another owner.

## 2. Issues in the compose layout

| # | Area | Issue | Proposed fix | Owner |
|---|---|---|---|---|
| 1 | Secrets / REQ-150 | App refuses `change-me` placeholders, and `.env` is gitignored. A fresh clone running `docker compose up` fails at start-up, which breaks "one command in 5 minutes". Demo passwords must also pass REQ-112 | `scripts/devctl.py init` (Python, stdlib `secrets`) copies `.env.example` to `.env` and fills `SECRET_KEY`, `THROTTLE_HMAC_KEY` and the 3 demo passwords with random values. It prints the demo logins once and never overwrites an existing `.env`. `devctl up` runs `init` first | devops |
| 2 | Windows | `make` is not on Windows, so a Makefile-only interface breaks REQ-150 (Linux, macOS, Windows) | Put logic in `scripts/devctl.py` (`init up down reset logs retention seed-perf smoke ci`). The Makefile is a thin wrapper. Docs also give the raw `docker compose` commands | devops |
| 3 | Windows | Git `autocrlf` turns `docker/entrypoint-*.sh` into CRLF, and the container then fails with `exec ... no such file` | CR to software-developer (WP-001): add `.gitattributes` with `*.sh text eol=lf`. Or write the entrypoint in Python. I recommend `.gitattributes` | CR developer |
| 4 | Non-root, read-only rootfs | Gunicorn writes worker heartbeat files to `/tmp` (disk-backed on a read-only rootfs). `.pyc` writes also fail | `read_only: true` plus `tmpfs: [/tmp]`, `--worker-tmp-dir /dev/shm`, `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUNBUFFERED=1` | devops |
| 5 | Volume permissions | A new named volume is root-owned unless the image has the mount point owned by the app user, so the non-root user cannot write `/data` | In the runtime stage: `mkdir -p /data/media && chown -R 10001:10001 /data` before `USER 10001`. A fresh named volume inherits that ownership. Web and worker must run as the same uid | devops |
| 6 | SQLite across 2 containers | WAL needs the shared-memory `-shm` file. This works for two containers on one volume on one host (Linux, and Docker Desktop, where volumes live inside the VM). It fails over bind mounts or network shares | Named volume only (already in ADR-003). Never mount `:ro` on the worker. Only `web` runs `migrate`. Document "do not scale the worker" (a second worker would only be stopped by the ADR-013 overlap guard) | devops |
| 7 | Healthchecks | `python:slim` has no `curl`. Image `HEALTHCHECK` is `/healthz` (ADR-004), but compose gating needs the DB. Migrate and seed run before gunicorn, so a cold start is slow | Use `python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/readyz', timeout=3)"`. Compose: `interval 10s, timeout 5s, retries 5, start_period 60s`. Image `HEALTHCHECK` stays on `/healthz`; the compose override uses `/readyz` | devops |
| 8 | Worker health | `run_worker` has no health signal, so `docker compose ps` cannot show a stuck loop | CR to software-developer (WP-014): touch `/tmp/worker.heartbeat` after each cycle. Healthcheck: file modified within `2 x HOUSEKEEPING_INTERVAL_SECONDS`. Until then: no worker healthcheck, `restart: unless-stopped` | CR developer |
| 9 | Worker start order | ADR says "worker waits until web is healthy" | `depends_on: web: condition: service_healthy`. Add `stop_grace_period: 30s` so SIGTERM is handled between tasks, and `init: true` on both services | devops |
| 10 | Mailpit | Profile `email` is correct. Hard `depends_on` would break when the profile is off. Mailpit may check GitHub for new versions, which contradicts "no external services". Unpinned `latest` is not reproducible | `web` has no `depends_on` on mailpit. Pin an exact image tag in WP-016 (digest later). Set `MP_DISABLE_VERSION_CHECK=1` (verify the variable name against the pinned version). Publish only `127.0.0.1:8025`; SMTP 1025 stays on the compose network. Set `MP_MAX_MESSAGES`, with no volume (a reset empties the mailbox). Put `COMPOSE_PROFILES=email` and `FEATURE_EMAIL_UPDATES=true` together in `.env.example` at WP-016, so one edit turns email on | devops (WP-016) |
| 11 | Ports and LAN | Bind is `127.0.0.1` only (good). The phone-on-Wi-Fi override is undocumented, and geolocation fails there anyway | `${WEB_BIND:-127.0.0.1}:${WEB_PORT:-8000}:8000`. Document the override with `ALLOWED_HOSTS` and `SITE_BASE_URL`, plus the warning that the data is then exposed to the LAN and geolocation still needs a secure context. `WEB_BIND` and `WEB_PORT` are compose-only variables (not in contracts section 11): the architect should list them | devops, CR architect (doc) |
| 12 | Destructive commands | `make reset` runs `down -v` and deletes all data. `make smoke` also runs compose, and could wipe the user's own stack if it shares the project name | Fixed `name: incident-reporting` in compose. `smoke` uses `-p incident-smoke` and a free port, and only ever removes its own project. `devctl reset` asks for confirmation unless `--yes` | devops |
| 13 | Logs | Default json-file logging has no size limit, and logs are the only record | `logging: {driver: json-file, options: {max-size: 10m, max-file: "3"}}`. No gunicorn access log (REQ-156). Use `--error-logfile -` | devops |
| 14 | Host Python | `.python-version` is 3.12 and the image is `python:3.12-slim`, but the sandbox host has 3.13 | Run tests with `uv sync` (uv fetches 3.12 when the network is available). Never run host tests against 3.13 and trust the result. CI script checks `python --version` against `.python-version` and fails with a clear message | devops |

### Points confirmed OK

- **Offline-vendored assets.** Leaflet 1.9.4 is vendored and `collectstatic` runs in the builder, so no CDN is needed at run time. Only tiles need the network (`MAP_TILE_URL`). Add a CI check (section 4) that fails if any template or static file references an external `http(s)://` host other than the vendored licence text and the tile and attribution settings. Build-time network access (base image, `uv sync --frozen`) is unavoidable and should be stated in the docs as "first build needs internet".
- **SQLite with one writer process model.** `web` (3 workers x 4 threads) plus `worker` is fine at 20 users (ADR-003). Busy timeout 20 s is below the gunicorn timeout of 120 s. The REQ-131 perf run must grep the logs for `database is locked` (ADR-003 exit criterion).
- **Housekeeping worker.** The same image with a different command is right. It runs once at start-up, so a laptop that was off catches up (ADR-013). Retention must tolerate `exec` from `make retention` while the loop runs (the overlap guard covers it).
- **Secrets.** `.env` is excluded in `.dockerignore` and `.gitignore`, and never baked into the image. Compose injects it with `env_file`. `.env.example` holds placeholders only, and the CI test checks that every contract section 11 variable is present.

## 3. Proposed Dockerfile outline

```dockerfile
# syntax=docker/dockerfile:1
FROM python:3.12-slim AS builder          # pin exact tag, e.g. 3.12.x-slim (digest in a later production ADR)
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy
RUN apt-get update && apt-get install -y --no-install-recommends gettext && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:<pinned> /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev --no-install-project
COPY . .
RUN uv sync --frozen --no-dev \
 && python manage.py compilemessages \
 && python manage.py collectstatic --noinput    # needs dummy env: SECRET_KEY etc. set inline for build only, not persisted

FROM python:3.12-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH=/app/.venv/bin:$PATH DATA_DIR=/data
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin app \
 && mkdir -p /data/media && chown -R 10001:10001 /data
WORKDIR /app
COPY --from=builder --chown=root:root /app /app          # code is read-only to the app user
COPY docker/ /app/docker/
USER 10001
VOLUME /data
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=60s --retries=3 \
  CMD ["python","-c","import urllib.request as u; u.urlopen('http://127.0.0.1:8000/healthz', timeout=3)"]
ENTRYPOINT ["/app/docker/entrypoint-web.sh"]    # migrate; check_translations (warn); seed_demo --if-empty if DEMO_MODE=true; exec gunicorn
# gunicorn: -w 3 --threads 4 -t 120 -b 0.0.0.0:8000 --worker-tmp-dir /dev/shm --error-logfile - (no --access-logfile)
```

Notes: `gettext` stays in the builder only. Add OCI labels with the licence list (REQ-151), or `THIRD_PARTY.md`. `.dockerignore` excludes `.git`, `.env*` (except `.env.example`), `tests/`, `project/`, `docs/`, `.venv`, `__pycache__`, `*.sqlite3`.

## 4. Proposed compose.yaml outline

```yaml
name: incident-reporting
x-app: &app
  image: incident-reporting:local
  env_file: .env
  user: "10001:10001"
  read_only: true
  tmpfs: [/tmp]
  init: true
  restart: unless-stopped
  security_opt: ["no-new-privileges:true"]
  cap_drop: [ALL]
  volumes: [appdata:/data]
  logging: {driver: json-file, options: {max-size: 10m, max-file: "3"}}

services:
  web:
    <<: *app
    build: .
    ports: ["${WEB_BIND:-127.0.0.1}:${WEB_PORT:-8000}:8000"]
    healthcheck: {test: [CMD, python, -c, "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/readyz', timeout=3)"],
                  interval: 10s, timeout: 5s, retries: 5, start_period: 60s}
  worker:
    <<: *app
    command: ["python", "-m", "incident_reporting", "run_worker"]
    entrypoint: []                       # skip the web entrypoint (no migrate/seed here)
    depends_on: {web: {condition: service_healthy}}
    stop_grace_period: 30s
    # healthcheck added once WP-014 writes /tmp/worker.heartbeat (issue 8)
  mailpit:
    profiles: [email]
    image: axllent/mailpit:<pinned-tag>
    ports: ["127.0.0.1:8025:8025"]       # UI only; SMTP 1025 not published
    environment: {MP_MAX_MESSAGES: "500", MP_DISABLE_VERSION_CHECK: "1"}
    restart: unless-stopped
    read_only: true
volumes:
  appdata:
```

## 5. CI outline (local-first, no hosted CI needed)

One entry point: `python scripts/devctl.py ci` (alias `make ci`). It stops at the first failure and prints the failing step name and its command. Each step has its own subcommand as well.

| Step | Command | Notes |
|---|---|---|
| 0 Environment | check `.python-version`, `uv`, `docker` presence | Missing docker: skip steps 7-8 with a loud `SKIPPED (no docker)` and exit code 3 at the end, never a silent pass |
| 1 Install | `uv sync --frozen` | |
| 2 Lint | `uv run ruff check . && uv run ruff format --check .` | includes `S` bandit rules |
| 3 Types | `uv run mypy src` | |
| 4 Tests | `uv run pytest tests/unit tests/integration` | covers deny-by-default, i18n coverage, privacy, contract tests (ADR-015) |
| 5 Translations | `python -m incident_reporting check_translations --strict` | |
| 6 Static checks | `scripts/check_offline_assets.py` (no external host in templates and static files), `scripts/check_env_example.py` (every contract section 11 variable present, no real secret, placeholders only), `scripts/scan_secrets.py` (stdlib regex scan; use `gitleaks` too when installed) | No new dependency |
| 7 Image | `docker build .`, then check `docker run --rm --entrypoint id <image>` is not uid 0 | |
| 8 Smoke | `devctl smoke`: `-p incident-smoke`, free port, `up -d`, wait for `/readyz`, fetch `/`, assert the 911 banner and the demo label, check response headers (CSP, no gunicorn access log lines in `logs`), `down -v` for that project only | The WP-004 `make smoke` |
| 9 Audit | `uv run pip-audit` | Needs the network: reported as a warning when offline, a failure when online |
| Optional | `make test-e2e` (needs `playwright install chromium`) | Not in the default `ci` |

`.github/workflows/ci.yml` (WP-004): keep it as a thin file that runs `python scripts/devctl.py ci` with `permissions: contents: read` and actions pinned by SHA. It cannot run until the repository is pushed, and a push needs the CEO's approval, so it is not on the critical path. Its YAML will be linted locally (`python -c "import yaml"` or `actionlint` if present). I will pin the SHAs only when I can look them up.

## 6. Exact commands the docs should say

Prerequisites: Docker Engine or Docker Desktop 24+ with Compose v2 (`docker --version`, `docker compose version`); Python 3.12+ on the host only for the helper script (`python3 --version`; Windows: `py --version`); internet for the first build only.

| Goal | Linux / macOS | Windows (PowerShell) |
|---|---|---|
| First run (one command) | `python3 scripts/devctl.py up` | `py scripts\devctl.py up` |
| Same, in two steps | `python3 scripts/devctl.py init` then `docker compose up --build -d` | `py scripts\devctl.py init` then `docker compose up --build -d` |
| Open the app | http://localhost:8000 | same |
| Status | `docker compose ps` (web should be `healthy`) | same |
| Logs | `docker compose logs -f web worker` | same |
| Run retention now | `docker compose exec worker python -m incident_reporting run_retention` | same |
| Open the mailbox (after email is enabled) | set `COMPOSE_PROFILES=email` in `.env`, run `docker compose up -d`, open http://localhost:8025 | same |
| Stop, keep data | `docker compose down` | same |
| Reset to fresh demo data (deletes all data) | `python3 scripts/devctl.py reset` (= `docker compose down -v`, then `up --build -d`) | `py scripts\devctl.py reset` |
| Tests on the host | `uv sync && make test` (or `uv run pytest tests/unit tests/integration`) | `uv sync; uv run pytest tests/unit tests/integration` |
| Full local CI | `python3 scripts/devctl.py ci` | `py scripts\devctl.py ci` |

Docs must also say: `make up`, `make reset`, `make logs`, `make test` and so on exist as shortcuts on Linux and macOS; `.env` holds the generated demo logins and is never committed; never set `DEMO_MODE=false` without a reset; while the laptop is off nothing is anonymised, and the worker catches up at start-up; the data lives in the Docker volume `incident-reporting_appdata`.

## 7. Sandbox tooling check (run 2026-12-08)

| Check | Result |
|---|---|
| `python3 --version` | `Python 3.13.18` (host is 3.13, the project pins 3.12: see issue 14) |
| `docker --version` | **Not run.** The sandbox required approval for the command and it was not granted. I did not try to work around it |
| `which docker uv make` | `/usr/bin/docker`, `/root/.local/bin/uv` and `/usr/bin/make` exist. This shows a docker CLI is installed. It does not show a running daemon: `/var/run/docker.sock` could not be listed (outside the allowed directories), so the daemon is unverified |

Assessment: a docker CLI binary is present, but a daemon is unlikely in a sandbox (usually no privileged access or nested containers). Plan for no docker at build time: the Dockerfile and compose file can be checked statically only (`docker compose config` needs the CLI, but not the daemon, and may be allowed). Steps 1-6 of the CI outline run without docker. Images and smoke tests must be verified on a machine with Docker before the CEO sees the prototype. The final report must say whether they ran.

## 8. Change requests and questions

- CHANGE REQUEST for software-developer (WP-001): add `.gitattributes` with `*.sh text eol=lf` (issue 3).
- CHANGE REQUEST for software-developer (WP-014): `run_worker` writes `/tmp/worker.heartbeat` after each cycle (issue 8).
- CHANGE REQUEST for software-architect: list the compose-only variables `WEB_BIND`, `WEB_PORT` in contracts section 11 (or declare them out of scope), and confirm that a host-side `devctl init` generating secrets is acceptable (issue 1).
- No M1-M7 decision is needed. Mailpit (M3) and the dev tools (M3) are already covered by the design approval request.
