---
id: ADR-004
title: Local Docker Compose runtime (web, worker, Mailpit) and demo mode
status: PROPOSED
owner: software-architect
updated: 2026-12-08
links: [ARCH-001, DEVOPS-001, TM-001, SECREQ-001, SEC-007, SEC-008, SEC-013, SEC-015, ADR-003, ADR-005, ADR-008, ADR-013, ADR-014, REQ-029, REQ-150, REQ-151, REQ-153, STORY-035]
---
# ADR-004: Local Docker Compose runtime (web, worker, Mailpit) and demo mode

Approval type: **M1** (hosting target). PROPOSED until the CEO approves the design. The devops-engineer details it in WP-004.

## Context

- D10: local prototype with Docker Compose and seeded demo data. No public deployment (an M7 approval would be needed).
- REQ-150: one documented command, usable within 5 minutes, on Linux, macOS or Windows.
- STORY-034: retention runs at least daily without anyone pressing a button.
- REQ-029 / STORY-035 AC7-AC8: every public and staff page, including error pages, shows the demo label while the demo dataset is in use. ui-spec DEC-12 asks for one flag that controls both seeding and the label.
- PM decision: render `footer.demo` from the shared layout, tied to a demo flag.

## Options considered

Runtime:

| Option | Pros | Cons |
|---|---|---|
| A Docker Compose on the laptop | One command on every OS. Same image for web and worker. Reset by removing the volume | Needs Docker installed |
| B Plain venv + `runserver` | No Docker | Different on every OS. Breaks REQ-150. Dev server is not for demos |
| C Free PaaS tier | Shareable link | A public deployment (M7). External service (M3). Against D10 |

Scheduled housekeeping:

| Option | Pros | Cons |
|---|---|---|
| A Second container, same image, a Python loop (`run_worker`) | Portable. Visible in `docker compose ps`. Unit-testable | One more process |
| B cron inside a container | Familiar | Extra package, root in the image, poor logs |
| C In-process scheduler thread in gunicorn (or APScheduler) | No extra container | Runs once per gunicorn worker. New dependency for C |

Demo label:

| Option | Pros | Cons |
|---|---|---|
| A Environment flag `DEMO_MODE` read once; a `core` context processor exposes it to every template, including error pages, and email templates append the label | One switch for seeding and label (DEC-12). No DB query per page | The label is not tied to the data itself: if someone turns the flag off with demo data still loaded, the label disappears (documented) |
| B Detect seeded rows in the DB on every request | Tied to data | A query on every page, including the 500 page. More moving parts |
| C Always show the label | Simplest | Cannot be removed for a future real use without a code change |

## Decision

We will use **A / A / A**.

- `compose.yaml` services: `web` (gunicorn), `worker` (`python -m incident_reporting run_worker`), and `mailpit` under the compose profile `email` (started only when the email stories ship, ADR-014). One named volume `appdata` mounted at `/data`. Ports bound to `127.0.0.1` only.
- Start sequence of `web` (Python entrypoint or `sh` with LF endings enforced by `.gitattributes`): (1) `python -m incident_reporting.bootstrap` (no Django import) writes any secret **not supplied by the environment** into `/data/.secrets.env`: `SECRET_KEY` (64 random URL-safe chars) and `THROTTLE_HMAC_KEY` (48), and, when `DEMO_MODE=true`, three demo passwords (`secrets.token_urlsafe(16)`, which pass REQ-112) into `/data/demo-credentials.txt`; both files mode 0600, owned by the app user, created once and reused on later starts; (2) `migrate`; (3) `check_translations` (warning mode); (4) `seed_demo --if-empty` **only when `DEMO_MODE=true`**; (5) gunicorn. `config/env.py` reads each secret from the environment first, then from `/data/.secrets.env`; placeholders (`change-me...`), short values and `SECRET_KEY == THROTTLE_HMAC_KEY` are refused (SR-010, SR-011). `worker` waits until `web` is healthy and reads the same file.
- **Demo credentials (PM decision 2026-12-08, SEC-008):** no fixed demo password exists anywhere (repo, docs, compose, `.env.example`, tests, CI). Passwords are never read from env, never printed to container stdout or logs, and are shown only by `python -m incident_reporting show_demo_credentials`, run through `docker compose exec web ...` (wrapped as `devctl credentials` / `make credentials`). A volume reset rotates every generated secret. Demo emails are on `example.org`. **One command still works:** a fresh clone runs `docker compose up --build` with no `.env` at all (compose `env_file` is marked `required: false`, Compose >= 2.24); `devctl init` (host, optional) only copies `.env.example` to `.env` and never generates secrets on the host.
- **Leaving demo mode:** start-up refuses `DEMO_MODE=false` unless `COOKIE_SECURE=true`, and refuses it while any active account created by `seed_demo` exists (SEC-013).
- **LAN override** (phone on the same Wi-Fi): a separate override file sets `WEB_BIND=0.0.0.0` and `STAFF_AREA_ENABLED=false` (`/staff/*` returns 404), plus `ALLOWED_HOSTS` and `SITE_BASE_URL`; the runbook warns against untrusted Wi-Fi (SEC-007).
- **Container hardening (SEC-015, SR-143, ops review issues 4-13):** non-root uid 10001 for web and worker, `read_only: true`, tmpfs `/tmp` (64 MiB), gunicorn `--worker-tmp-dir /dev/shm`, `PYTHONDONTWRITEBYTECODE=1`, `cap_drop: [ALL]`, `no-new-privileges`, `mem_limit` (web 2 GiB, worker 512 MiB), `pids_limit`, `init: true`, log rotation (`10m` x 3), fixed compose project name `incident-reporting`. Healthchecks use Python `urllib` (no `curl` in slim images): image `HEALTHCHECK` on `/healthz`, compose web check on `/readyz`, worker check on the heartbeat file (ADR-013). Mailpit pinned by tag, version check disabled, UI on `127.0.0.1:8025`, SMTP not published, no `depends_on` from web.
- **Demo mode:** `DEMO_MODE` (default `true` in `.env.example`) is parsed in `config/env.py`. `core.context_processors.demo` adds `demo_mode` to every template. `core/base_public.html`, `core/base_staff.html` and `core/base_error.html` render the `footer.demo` text as plain text (no link, no dismiss control) when it is true. The custom `handler500` renders `base_error.html` with the same flag, because Django's default 500 view has no context processors. Email templates append the same line (ADR-014).
- Commands: `scripts/devctl.py` (Python standard library; works on Windows without `make`) with `init up down reset logs credentials retention seed-perf smoke ci`; the Makefile is a thin wrapper for Linux and macOS (ops review issue 2). Reset: `devctl reset` = `docker compose down -v` then `up --build -d`, with a confirmation unless `--yes` (STORY-035 AC4). `smoke` uses its own project name (`incident-smoke`) and port and only ever removes its own project.
- Gunicorn: 3 workers x 4 threads, timeout 120 s (photo uploads, REQ-132), `--log-level warning`, error log through the app's JSON handler. **No gunicorn access log** (it would log client IPs and query strings, REQ-156, REQ-122).
- Images: multi-stage, `python:3.12-slim` base pinned by tag (digest in a later production ADR), non-root user, read-only root filesystem except `/data` and `/tmp`, `HEALTHCHECK` on `/healthz`.

## Consequences

- Positive: one command, the same on every OS. The worker guarantees retention while the stack runs, and runs once at start-up to catch up after the laptop was off (ADR-013).
- Positive: the demo label cannot be missed on any page while the demo flag is on.
- Negative: no TLS locally. "Use my location" needs a secure context, so it works on `http://localhost` but not from a phone over plain LAN HTTP (risk R4; the STORY-005 AC3 message is shown).
- Negative: the label follows the flag, not the data. Runbook note: never set `DEMO_MODE=false` without a reset and an empty database (now also enforced by the SEC-013 start-up guard).
- Negative: generated secrets sit in the same volume as the data. Acceptable locally; a real deployment needs a secret store (risk R10).
- Negative: the per-network throttles see one address for every client inside Docker (SEC-005, ADR-008).
- Follow-up for devops-engineer (WP-004): Dockerfile, compose, `devctl.py`, healthchecks, `.env.example`, local CI script and `ci.yml`. WP-001 builds `bootstrap.py`, the env fallback and `show_demo_credentials`; WP-015 reads the demo passwords from the credentials file.
