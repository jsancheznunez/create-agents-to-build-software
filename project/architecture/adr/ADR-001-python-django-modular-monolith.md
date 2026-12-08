---
id: ADR-001
title: Python 3.12 and Django 5.2 LTS as a modular monolith
status: PROPOSED
owner: software-architect
updated: 2026-12-08
links: [ARCH-001, ADR-002, ADR-003, ADR-005, ADR-015, REQ-150, REQ-151]
---
# ADR-001: Python 3.12 and Django 5.2 LTS as a modular monolith

Approval type: **M1** (stack and architecture style). PROPOSED until the CEO approves the design.

## Context

- Company rule (CLAUDE.md rule 6): Python first for the backend.
- PM direction: server-rendered Python UI, minimal dependencies, no build step, $0, OSS only.
- The product needs, out of the box: forms with server-side validation, CSRF on every POST, sessions (public drafts and staff), password hashing and auth, i18n with gettext (EN/ES, more later), an ORM with migrations, and templates with auto-escaping.
- Work is split into packages that each fit one agent run, so the framework must be mainstream and well known to AI agents (fewer invented APIs).
- Load: at most 20 concurrent users and 1,000 reports on a laptop (REQ-131). No performance NFR demands anything other than Python.

## Options considered

Weighted score (tech-stack-selection matrix, 1-5 per criterion):

| Criterion (weight) | A Django 5.2 LTS | B FastAPI + Jinja2 + SQLAlchemy/Alembic | C Flask + extensions | D Python API + React/TypeScript SPA |
|---|---|---|---|---|
| Fit to requirements (5) | 5: auth, sessions, CSRF, forms, i18n, migrations built in | 3: CSRF, sessions, forms, auth and i18n come from 4-5 add-ons | 3: Flask-WTF, Flask-Login, Flask-Babel, SQLAlchemy, Alembic | 2: two codebases, a JSON API for every screen, client-side a11y work |
| Maturity (4) | 5: LTS with support until April 2028 | 4 | 5 | 4 |
| Ecosystem (4) | 5 | 4 | 4 | 5 |
| AI/team familiarity (4) | 5 | 4 | 4 | 4 |
| Security track record (3) | 5: security team, CSRF/XSS defaults | 3: more glue code we own | 3 | 3 |
| Operability (3) | 4 | 4 | 4 | 3: Node build toolchain |
| Licence and cost (3) | 5: BSD | 5 | 5 | 5 |
| Performance (2) | 4 | 5 | 4 | 4 |
| **Weighted total (max 140)** | **135** | **109** | **111** | **103** |

| Option | Pros | Cons |
|---|---|---|
| A Django 5.2 LTS | Fewest dependencies (5 at runtime). The security-relevant pieces (CSRF, sessions, password hashers, auto-escaping) are maintained upstream | ORM is Django-specific; framework conventions to follow |
| B FastAPI + Jinja2 | Modern typing, fast | We would assemble and own CSRF, sessions, auth, i18n and form handling: more code and more review risk |
| C Flask | Small core | Same assembly cost as B, with more extensions to pin and audit |
| D API + SPA | Rich client interactivity | No rich interactivity is needed. Needs a build step (PM excluded it). Hurts no-JS use (REQ-155) and 2-codebase coordination |

## Decision

We will build **one Django 5.2 LTS project on Python 3.12**, organised as a **modular monolith** of about 13 Django apps under `src/incident_reporting/` (overview section 4). Apps call each other only through the service, selector and signal interfaces in `contracts.md` section 9.

Runtime dependencies (all pinned exactly in `uv.lock` by WP-001):

| Package | Version line | Licence | Why |
|---|---|---|---|
| Django | `~=5.2` | BSD-3-Clause | Framework |
| Pillow | current major | MIT-CMU (HPND) | Photo re-encoding (ADR-007) |
| argon2-cffi | current | MIT | Argon2id password hashing (ADR-005) |
| gunicorn | 23.x | MIT | WSGI server (ADR-004) |
| whitenoise | 6.x | MIT | Static files with hashed names (ADR-004) |

The Django admin site (`django.contrib.admin`) is **not** installed: staff screens are purpose-built and accessible (ui-spec), and the admin site would add an unreviewed staff surface.

## Consequences

- Positive: smallest dependency set; built-in CSRF, sessions, i18n and migrations; one language for server, tests and tooling; one container image.
- Positive: Django apps map cleanly onto work packages with separate files (`work-packages.md` section 1).
- Negative: the schema is defined through the Django ORM. Mitigation: no SQLite-only SQL in migrations, so ADR-003's exit to PostgreSQL stays cheap.
- Negative: about 13 apps means some boilerplate. WP-001 generates it once.
- Follow-up: Python 3.12 pinned in `.python-version` and `requires-python`. Django 5.2 supports Python 3.10 to 3.13; an upgrade to Django 6.x is a later, separate decision.
