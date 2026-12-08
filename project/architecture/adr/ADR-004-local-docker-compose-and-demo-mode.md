---
id: ADR-004
title: Local Docker Compose runtime (web, worker, Mailpit) and demo mode
status: PROPOSED
owner: software-architect
updated: 2026-12-08
links: [ARCH-001, ADR-003, ADR-013, ADR-014, REQ-029, REQ-150, REQ-151, REQ-153, STORY-035]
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
- Start sequence of `web`: `migrate`, then `seed_demo --if-empty` **only when `DEMO_MODE=true`**, then gunicorn. `worker` waits until `web` is healthy.
- **Demo mode:** `DEMO_MODE` (default `true` in `.env.example`) is parsed in `config/env.py`. `core.context_processors.demo` adds `demo_mode` to every template. `core/base_public.html`, `core/base_staff.html` and `core/base_error.html` render the `footer.demo` text as plain text (no link, no dismiss control) when it is true. The custom `handler500` renders `base_error.html` with the same flag, because Django's default 500 view has no context processors. Email templates append the same line (ADR-014).
- Reset: `make reset` = `docker compose down -v` then `up` (STORY-035 AC4).
- Gunicorn: 3 workers x 4 threads, timeout 120 s (photo uploads, REQ-132). **No gunicorn access log** (it would log client IPs and query strings, REQ-156, REQ-122).
- Images: multi-stage, `python:3.12-slim` base pinned by tag (digest in a later production ADR), non-root user, read-only root filesystem except `/data` and `/tmp`, `HEALTHCHECK` on `/healthz`.

## Consequences

- Positive: one command, the same on every OS. The worker guarantees retention while the stack runs, and runs once at start-up to catch up after the laptop was off (ADR-013).
- Positive: the demo label cannot be missed on any page while the demo flag is on.
- Negative: no TLS locally. "Use my location" needs a secure context, so it works on `http://localhost` but not from a phone over plain LAN HTTP (risk R4; the STORY-005 AC3 message is shown).
- Negative: the label follows the flag, not the data. Runbook note: never set `DEMO_MODE=false` without `make reset` and an empty database.
- Follow-up for devops-engineer (WP-004): Makefile targets, healthchecks, `.env.example`, CI.
