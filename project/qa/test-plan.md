---
id: QA-PLAN-1
title: Test plan, round 1 (prototype)
status: IN_PROGRESS
owner: qa-tester
updated: 2026-12-09
links: [ISS-008]
---
## Scope

Built MUST stories: 001-008, 010-012, 014, 016-022, 025, 031, 034, 035 (parts). Not built, not tested (ISS-008): STORY-023, 024, 013, 009 and all SHOULD/COULD stories (015, 026-030, 032, 033, 036-039). Routes of those stories answer 501 "Not built yet".

## Approach

- Automated: full existing suite (`python3 -m pytest -q`) plus `tests/e2e/test_acceptance_round1.py` (plain Django test client, names `STORY-### ACn`). Playwright is not installed, so there is no real-browser, JS, map or visual testing (see limits).
- Black-box: the app started with `python3 scripts/devctl.py local --port 8791` (fresh `DATA_DIR`, seeded) and driven over HTTP with `requests` scripts kept in `/tmp/qa/` (outside the repo).
- Exploratory charters: boundaries (description 9/10/2000/2001, photos 3/4, 10 MB, 32 MiB total), invalid input and injection, state (double submit, stale approve), permissions (anonymous, moderator vs admin), throttles and lockout, privacy of public data, security headers.

## Risk-ranked mapping (L x I, 1-3)

| Area | Stories | Score | Tests |
|---|---|---|---|
| Public data privacy (exact location, email, unapproved photos, EXIF) | 008 AC4-5, 014, 016, 022 | 9 | live HTTP checks, e2e privacy test |
| Staff access control and sign-in lockout | 019, 031, 020-022 | 9 | anonymous and moderator denial, lockout, CSRF, open redirect |
| Emergency safety content (911, independence, demo label) | 001, 002, 003, 035 | 9 | EN and ES on 7 pages, e2e parametrised |
| Submission end to end, validation, abuse limits | 004-008, 010, 011 | 6 | live flow with and without photo, boundaries, honeypot not probed |
| Lookup by reference | 012 | 6 | states, unknown, throttle, empty, injection |
| Moderation approve, reject, photo decisions, audit | 020, 021, 022, 025 | 6 | live flow, stale double approve |
| Language switch | 017 | 3 | EN and ES pages, categories, map data |
| Privacy and About pages | 018 | 2 | 200 and ES text only |
| Retention | 034 | 6 | existing integration tests only (not exercised live) |

## Environment limits

No Docker, no Playwright, no browser: visual checks (sticky banner at 320 px, focus order, contrast, map rendering, JS location picker, zoom) are NOT verified. Python 3.13 host (project targets 3.12). Dev server over HTTP, so HSTS and Secure cookies are not assessed.
