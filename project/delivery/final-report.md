---
id: FINAL-001
title: Final delivery report - public incident reporting prototype
status: PRESENTED (waiting for the CEO: APPROVE or REQUEST CHANGES)
owner: project-manager
date: 2026-12-09
branch: incident-app-work (local only, never pushed, not merged to main, no tag)
---
# Final report to the CEO

## 1. Outcome
A working **local prototype** exists: a public web app where anyone can report a non-emergency incident in Miami-Dade County (no account, optional photos), look up a report by reference number, and browse moderated reports on a list and map. Staff moderators sign in, then approve or reject reports and photos. It is an **independent community tool, not an official county service**, with a permanent 911 banner, English and Spanish, and fictional demo data. It is **not** a finished product: part of the planned scope was deferred (section 4).

Verified by me: the full test suite passes (**1603 passed, 1 skipped**, run by me at the end). The last QA round, the code review and the security review found **no S1/S2 bugs and no High security findings**.

## 2. What is delivered
| Area | Location |
|---|---|
| Source and tests | `src/incident_reporting/`, `tests/` (Django 5.2, SQLite, server-rendered; Python backend, no non-Python UI, so no TypeScript ADR) |
| Run guide (Docker and no Docker) | `docs/incident-app/run-guide.md` |
| README, user guide, technical notes, changelog | `docs/incident-app/`, `CHANGELOG.md` (0.1.0-prototype, unreleased) |
| Specs, design, architecture, 15 ADRs, security, QA, reviews | `project/specs/`, `project/design/`, `project/architecture/`, `project/security/`, `project/qa/`, `project/reviews/` |
| Approvals, issues, progress reports | `project/approvals/`, `project/issues.md`, `project/reports/progress/` |

## 3. How to run it (exact commands)
**Without Docker** (verified on Python 3.13 by the developer and QA):
```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.lock
python3 scripts/devctl.py local
```
Then open http://127.0.0.1:8000. Staff sign-in is at http://127.0.0.1:8000/staff/sign-in. The demo logins (`admin@example.org`, `moderator1@example.org`, `moderator2@example.org`) have **generated passwords**. They are printed when `local` starts and saved in `data/demo-credentials.txt`. Options: `--port 8100`, `--reset`.

**With Docker Compose** (**NOT verified**: no Docker daemon was available to the team):
```bash
python3 scripts/devctl.py up          # or: make up, or: docker compose up --build
python3 scripts/devctl.py credentials # show the demo logins
python3 scripts/devctl.py down        # stop, keep data
python3 scripts/devctl.py reset       # wipe data and re-seed (asks first)
```
This needs Docker Compose 2.24 or later. If it fails, tell me and I will route a fix.

Quick test path: report an incident (answer "not an emergency", **click the map to place a pin**, fill in the details, review, submit) and note the reference. Then sign in as a moderator and approve the report. It then shows on /reports and on the map.

## 4. SCOPE REDUCTION: please read (ISS-008, M2 under your delegation)
Because of the limited usage budget and an interruption, I **deferred**:
- **TASK-013**: moderators cannot redact or correct a report, and cannot move an approved report to in progress, resolved or closed in the UI. Stories 023 and 024 (both MUST) are **not built**. The lifecycle code exists in the domain layer, and the demo data shows all statuses.
- **All SHOULD and COULD tasks (016-020):** email updates, public filters and staff search, teamwork extras, admin screens for categories, texts and retention, nearby reports, CSV export. STORY-036 (address search) is not built, by decision.
- Consequences: **a report with only a typed location (no map pin) cannot be published** (BUG-001, ISS-009). **A published report cannot be redacted or unpublished in the UI**; only its photos can be hidden. That is a privacy limitation (CR-08).
- Built: 23 of the 25 MUST stories, per the backlog and the QA report.

## 5. Decisions taken under your delegation (you review them now)
Your sentence of 2026-12-06: "Please proceed with a solution wiotut asking me any question". It was applied as the recommended option for Q1-Q8 (mapping in `project/brief.md` section 9).

| Item | Decision | Where |
|---|---|---|
| APR-001 M1 (+M3) | Django modular monolith, SQLite, server-rendered UI, local Compose. New dependencies: Django, Pillow, argon2-cffi, gunicorn, WhiteNoise, Leaflet, OSM tiles, optional Mailpit | `project/approvals/APR-001-solution-design.md` |
| APR-002 M4 | Personal data: anonymous reports, optional email (not enabled), 3 photos with metadata stripped, 12-month retention, location text deleted at anonymisation, moderated description stays public | `APR-002-personal-data.md` |
| APR-003 M6 | $0 budget, free and open-source only | `APR-003-zero-budget.md` |
| PM decisions | Sign-in lockout per account and network, generated demo passwords, marker cap 200, no geocoder, no cluster plugin, neutral closure wording ("please use the official County channel (311)"), demo footer on every page | decisions log in `project/status.md` |

All three APR files are marked "APPROVED (CEO delegation)" and quote only your sentence. If you disagree with any of them, say REQUEST CHANGES.

## 6. Known problems and accepted risks (all in `project/issues.md`, each with options)
| ISS | Summary | State |
|---|---|---|
| ISS-003 | **Legal review not done** (Florida public-records law, privacy notice, retention). You answered "Later". Prototype only; counsel is needed before any real use | OPEN, accepted risk |
| ISS-005 | The county 311 phone, hours and app wording is only **partly verified** (the official page blocked the research tool). A person should check miamidade.gov before any demo outside the team | OPEN |
| ISS-006 | `uv` was unavailable: tests ran on **Python 3.13, not 3.12**; there is a `requirements.lock` instead of `uv.lock` | Mitigated |
| ISS-007 | Leaflet **1.9.3** is vendored (copied from a PyPI wheel) instead of 1.9.4 | Mitigated |
| ISS-009 | Typed-only locations cannot be published | Accepted |
| ISS-010 | No hash-pinned dependencies, no hosted CI, Docker never built. `python3 scripts/devctl.py ci` runs lint, types, tests and audit locally; the security reviewer's pip-audit on `requirements.lock` found nothing | Accepted deviation |

Also: the service-area boundary is a hand-traced approximate polygon (1-3 km off at the edges). Inside Docker all visitors share one rate-limit key. The Spanish text is a draft that needs native-speaker review. There is no TLS, MFA, backup or encryption at rest (prototype).
**Not verified by anyone:** browser behaviour (map, geolocation, sticky banner at 320 px, focus, contrast, axe scans), Docker, Python 3.12, and a live retention failure.

## 7. Test and review evidence
- Final gate, run by me: `python3 -m pytest -q` gave 1603 passed, 1 skipped. QA round 2 also ran ruff check, ruff format --check and mypy (all clean) in its own task.
- Code review: APPROVE, 0 S1, 0 S2, 8 S3 (`project/reviews/REVIEW-batch-1.md`). It was one batched pass instead of one per task, to save budget.
- Security: 0 High. Medium items: SEC-018 (hashes and CI, accepted), SEC-021 (fixed: photo concurrency 1 and a 20 MP cap), SEC-005 (shared rate-limit key in Docker, documented). See `project/security/code-review-1.md`.
- QA: `project/qa/qa-report-2.md` says PASS_WITH_OPEN_S3 (BUG-001 accepted, BUG-002 closed).

## 8. Release status
Nothing was pushed, merged to main, tagged, published or deployed. All work is on the local branch `incident-app-work`. A publish or deploy would need its own M7 approval request, which has **not** been made.

## 9. Decision requested
**APPROVE** the prototype as delivered (with the scope reduction in section 4 and the accepted risks in section 6), **or REQUEST CHANGES**. Suggested routes if you want more:
1. Build the deferred moderation features (TASK-013, then the optional tasks): step 4/5.
2. Verify Docker and the browser and accessibility items: step 6.
3. Counsel review before any real use (outside the team).
