---
id: ARCH-001
title: Architecture overview - community incident reporting prototype (Miami-Dade area)
status: IN_REVIEW
owner: software-architect
updated: 2026-12-08
links: [PRD-001, NFR-001, PROC-001, UX-001, WIRE-001, UISPEC-001, RES-001, DATA-001, CONTRACTS-001, WP-PLAN-001, TM-001, SECREQ-001, DBREV-001, DEVOPS-001, APPROVAL-SUMMARY-001, ADR-001, ADR-002, ADR-003, ADR-004, ADR-005, ADR-006, ADR-007, ADR-008, ADR-009, ADR-010, ADR-011, ADR-012, ADR-013, ADR-014, ADR-015]
---
# Architecture overview

Companion files:

| File | What it holds |
|---|---|
| `project/architecture/data-model.md` | Entities, ER diagram, columns, constraints, indexes, PII classes, retention matrix (outline, database-engineer refines) |
| `project/architecture/contracts.md` | Every route and endpoint, form fields, status codes, error format, JSON shapes, and the internal Python interfaces between modules |
| `project/architecture/adr/ADR-001` to `ADR-015` | Decisions with options and consequences. All are `PROPOSED` until the CEO approves the design (APR, type M1) |
| `project/architecture/work-packages.md` | Work packages WP-001 to WP-020 (15 MUST, 5 optional SHOULD/COULD) with stories, dependencies, file ownership, stubs, waves and the SR-to-package matrix |
| `project/architecture/approval-summary.md` | One-page design summary for the CEO approval request (M1 with M3, M4, M6 items) |

## 0. Summary (one paragraph)

A **modular monolith in Python 3.12 + Django 5.2 LTS**, rendering HTML on the server (Django templates) with **small progressive-enhancement JavaScript** and a **vendored Leaflet** map (no build step, no CDN). Data lives in **SQLite (WAL mode)** on a Docker volume; photos live on the same volume, re-encoded with **Pillow** so no metadata survives, and are served only through permission-checked views. Staff use Django's auth with **Argon2id** hashes, a sign-in lock per email and network (same behaviour for known and unknown emails), idle and absolute session timeouts, CSRF on every form and two roles. Request bodies are capped before they are read, and uploads never touch the disk before re-encoding. A second container from the same image runs the **hourly housekeeping loop** (retention, purge of rate-limit counters, expired drafts, WAL checkpoint). **Mailpit** is the local test mailbox for the SHOULD email stories. `docker compose up --build` starts everything on a fresh clone with no `.env`: secrets and demo passwords are generated on first start inside the data volume and shown only by a credentials command. The only outbound traffic is the browser loading OpenStreetMap tiles.

Revision 2026-12-08: the database, security and ops reviews are applied; section 13 maps every finding to its resolution. A one-page summary for the CEO is in `approval-summary.md`.

## 1. Architecturally significant requirements

| # | Requirement (source) | Architectural consequence |
|---|---|---|
| ASR-1 | Works without JavaScript and without map tiles; WCAG 2.2 AA; keyboard map use (REQ-101 to REQ-106, REQ-155, DP2) | Server-rendered HTML forms with PRG; JS only enhances (ADR-002) |
| ASR-2 | Never lose input: back, language switch, errors, failed submit, photos (DP6, STORY-010 AC4, STORY-017 AC3) | Server-side draft bound to an opaque session cookie; photos processed and staged at step 3 (ADR-006) |
| ASR-3 | Nothing public until moderated; photos individually; no personal data in any public response (BR-01, BR-02, REQ-121) | Public views read only through `reports.selectors.public_*` functions that select whitelisted fields; photos served by a view that checks decision and status (ADR-007, contracts.md section 7) |
| ASR-4 | Location rounding about 100 m, deterministic, within 150 m (REQ-123) | Rounded point computed once and stored (`public_lat`, `public_lng`), so retention can delete the exact point and keep the public one (ADR-009) |
| ASR-5 | EXIF/GPS/XMP/IPTC never stored or served (REQ-114, REQ-124) | Decode and re-encode every upload before it touches the disk; original bytes never written (ADR-007) |
| ASR-6 | Anonymous abuse protection without CAPTCHA; no IP stored with reports; IP at most 24 h (REQ-010, REQ-105, REQ-122) | HMAC-hashed network address in a counter table purged hourly; honeypot; minimum elapsed time (ADR-008) |
| ASR-7 | Staff auth: lockout 5/15 min, idle 30 min, absolute 12 h, roles, audit (REQ-110 to REQ-113, REQ-118) | Django auth + custom user + middleware; lock per (email, network) in the throttle table, no enumeration; append-only event tables with triggers (ADR-005, ADR-008, ADR-012) |
| ASR-8 | Status lifecycle and audit trail exactly as process.md; concurrent moderation safe (BR-06, STORY-020 AC4) | Pure-Python state machine; conditional `UPDATE ... WHERE status = expected` (ADR-012) |
| ASR-9 | Retention: anonymise or delete at N months, automatic daily, manual, idempotent (STORY-034, REQ-125) | Housekeeping worker container + management command; SQLite `secure_delete` (ADR-013) |
| ASR-10 | EN/ES complete, new language by files and config only (REQ-140 to REQ-144) | gettext catalogs per app; per-language rows for categories and configurable texts (ADR-011) |
| ASR-11 | One command, $0, OSS only, offline-capable except tiles (REQ-150, REQ-151, REQ-153) | Docker Compose; vendored front-end assets; no API keys (ADR-004) |
| ASR-12 | Logs without personal data (REQ-156) | JSON logs with a scrubbing filter; no access log with IPs or query strings (section 6) |

## 2. Context

```mermaid
flowchart LR
  rep([Reporter / viewer<br/>phone or desktop browser]) -->|"HTTPS or local HTTP: HTML forms"| sys[Community incident reporting app]
  staff([Moderator / administrator]) -->|"HTML forms, staff session"| sys
  rep -->|"map tile requests, from the browser only"| osm[["OpenStreetMap tile server<br/>(configurable URL)"]]
  staff -->|"map tile requests"| osm
  sys -->|"SMTP, local only"| mail[["Local test mailbox (Mailpit)"]]
  tester([Tester / demo viewer]) -->|"web UI :8025"| mail
  rep -.->|"never: no integration"| county[["Miami-Dade 311 / 911<br/>(text pointers only)"]]
```

Caption: the system, its users and the only external systems. The server itself makes no outbound internet calls. 911 and 311 are text pointers only (D2).

## 3. Containers (deployable units)

```mermaid
flowchart TB
  subgraph host["Docker host (laptop), docker compose"]
    web["web<br/>gunicorn + Django<br/>port 127.0.0.1:8000"]
    worker["worker<br/>same image, run_worker loop<br/>(hourly housekeeping)"]
    mailpit["mailpit<br/>SMTP 1025, UI 127.0.0.1:8025"]
    vol[("volume appdata: /data<br/>db.sqlite3 (WAL), media/photos, media/staging")]
  end
  browser([Browser]) -->|"HTTP :8000"| web
  web -->|"SQLite file I/O"| vol
  worker -->|"SQLite file I/O, file deletes"| vol
  web -->|"SMTP (SHOULD stories)"| mailpit
  browser -->|"tiles"| osm[["tile.openstreetmap.org"]]
```

Caption: three containers and one volume. `web` and `worker` run the same image with different commands. Mailpit is needed only when the email stories (STORY-009 + STORY-013) ship.

| Container | Image | Command | Responsibility |
|---|---|---|---|
| `web` | app image (python:3.12-slim based, non-root uid 10001, read-only root filesystem) | `python -m incident_reporting.bootstrap` (generate missing secrets and demo passwords into `/data`, 0600), `migrate`, `check_translations` (warning mode), `seed_demo --if-empty` **only when `DEMO_MODE=true`**, then `gunicorn incident_reporting.config.wsgi -w 3 --threads 4 --timeout 120 --worker-tmp-dir /dev/shm --log-level warning` (no access log) | All HTTP traffic: public site, staff area, JSON map endpoint, static files (WhiteNoise), photos (permission-checked views) |
| `worker` | same app image | `python -m incident_reporting run_worker` | Once at start, then every `HOUSEKEEPING_INTERVAL_SECONDS` (default 3600): retention run, purge throttle counters older than 24 h, clear expired sessions, delete staged draft photos older than 24 h, clear submission tokens older than 24 h, orphan photo sweep, WAL checkpoint; touches a heartbeat file for its healthcheck (ADR-013) |
| `mailpit` | `axllent/mailpit` (pinned tag, version check off) | default; compose profile `email` | Captures all outgoing email, shows it in a web UI on `127.0.0.1:8025`. No email leaves the machine. Started only when WP-016 (email stories) is built |

Details of images, healthchecks, ports and the reset command are the devops-engineer's (section 9 and WP-004).

## 4. Components (inside the Django application)

Code root: `src/incident_reporting/`: one Python package with 13 Django apps and one plain package (`geo`). Each app owns its models, templates, static files, translation catalogue and URLs. Rule: **apps call each other only through the Python interfaces in `contracts.md` section 9** (services, selectors, errors, signals). Views never import another app's models. All reads and writes of report rows go through modules inside `reports`, each owned by one work package (`work-packages.md` section 1).

```mermaid
flowchart TB
  subgraph public_side["Public apps (no login)"]
    pages["pages<br/>home, about, privacy, lookup"]
    wizard["wizard<br/>draft, steps 1-4, submit, done"]
    browse["browse<br/>list, map, map-points API, report page"]
  end
  subgraph staff_side["Staff apps (login, English)"]
    staff["staff<br/>user, sign-in, sessions, accounts"]
    moderation["moderation<br/>queue, detail, decisions, edits, status"]
    retention["retention<br/>job, worker, settings page"]
  end
  subgraph domain["Domain and shared"]
    reports["reports<br/>models, lifecycle, services, selectors, signals"]
    photos["photos<br/>pipeline, storage, serving"]
    catalog["catalog<br/>categories, site texts, settings"]
    geo["geo<br/>service area, rounding"]
  end
  notif["notifications (SHOULD)"]
  wizard --> reports
  wizard --> photos
  pages --> reports
  browse --> reports
  browse --> photos
  moderation --> reports
  moderation --> photos
  retention --> reports
  retention --> photos
  reports --> geo
  reports --> catalog
  reports -. "signals on commit" .-> notif
```

Caption: the apps and their allowed call directions (arrows point from caller to callee). `core` (shell, middleware, throttle) and the `staff` decorators are used by every app and are not drawn. `demo` (seed command) calls the public services of `staff`, `reports` and `photos`.

| App / package | Responsibility | Key stories | Work packages |
|---|---|---|---|
| `config` | Settings from validated environment variables (the app factory), root URL map, WSGI, database options | REQ-117, REQ-150 | WP-001, WP-002 (`database.py`) |
| `core` | Public, staff and error shells (911 banner, independence notice, language switch, footer with the demo label), shared components and CSS tokens, `enhance.js`, `map-base.js`, vendored Leaflet, body-size, security and CSP middleware, URL converters, request id, JSON logging with PII scrubbing, health endpoints, error pages, stub views, throttle counters and sign-in locks, `check_translations`, `show_demo_credentials` (plus the package-level `bootstrap.py` for secrets) | STORY-001, 002, 017, 035 AC7-8; REQ-029, REQ-115, REQ-156 | WP-001; WP-002 (model); WP-003 (throttle); WP-006 (`location-picker.js`) |
| `geo` | `is_in_service_area`, `round_public`, vendored Census county polygon and its build script | STORY-005 AC5, REQ-123 | WP-003 |
| `catalog` | Categories and translations, site texts per language with last-verified date, app settings; selectors with English fallback; admin screens (SHOULD) | STORY-004, 032, 033 | WP-002, WP-003, WP-019 |
| `reports` | Report, events, internal notes; lifecycle table; references and public ids; services (submission, moderation, editing, status, retention, teamwork, contact); public and staff selectors; signals | STORY-010, 012, 014, 016, 020-025, 030, 034 | WP-002, WP-003, WP-007, WP-012, WP-013, WP-014; WP-016 to WP-018, WP-020 |
| `photos` | Upload validation, re-encoding without metadata, staging and final storage, decisions, permission-checked serving, deletion | STORY-008, 016, 022 | WP-002, WP-005 |
| `wizard` | Draft in session, emergency check and gate, 911 guidance, what and where, details, review, submit, confirmation, cancel, draft thumbnails | STORY-003 to 011, 017 AC3, 018 AC3 | WP-006, WP-007 |
| `pages` | Home, About, Privacy, Lookup | STORY-002, 012, 018 | WP-008 |
| `browse` | Published list, map, `GET /api/v1/public/map-points`, public report page; filters (SHOULD) | STORY-014, 015, 016 | WP-009, WP-017 |
| `staff` | `StaffUser`, decorators, sign-in, lockout, session middleware, extend endpoint, session warning; accounts and password change | STORY-019, 031 | WP-001, WP-010, WP-011 |
| `moderation` | Queue, staff report detail and history, approve/reject, photo decisions, redaction and corrections, status changes; search, teamwork, export, counts (SHOULD/COULD) | STORY-020 to 030, 038, 039 | WP-012, WP-013, WP-017, WP-018, WP-020 |
| `retention` | Retention orchestration, housekeeping, `run_retention` and `run_worker`, settings page with "Run retention now" | STORY-034 | WP-002 (model), WP-014 |
| `notifications` (SHOULD) | Emails (EN/ES) sent on commit, with the disclaimer and the demo line; signed unsubscribe | STORY-009, 013 | WP-016 |
| `demo` | `seed_demo`: staff from env, 40+ reports through the real services, generated photos, `--perf N` | STORY-035 | WP-015 |

## 5. Key flows

### 5.1 Submission (happy path and abuse paths)

```mermaid
sequenceDiagram
  actor R as Reporter
  participant W as wizard
  participant P as photos
  participant T as core.throttle
  participant S as reports.services
  participant DB as SQLite
  R->>W: POST /report/check (answer=no)
  W-->>R: 303 /report/where (draft.check_passed = true)
  R->>W: POST /report/where (category, lat/lng or text)
  W->>W: geo.is_in_service_area
  W-->>R: 303 /report/details
  R->>W: POST /report/details (multipart: text, date, 0-3 files)
  W->>P: process_upload(file) for each file
  P-->>W: staged photo tokens (metadata already stripped)
  W-->>R: 303 /report/review
  R->>W: POST /report/submit (honeypot, submission token)
  W->>W: honeypot empty? at least MIN_SUBMIT_SECONDS since draft start?
  W->>T: hit(SUBMIT) (HMAC of network, 5 per hour)
  alt honeypot filled or too fast
    W-->>R: 303 /report/done (fake reference, nothing stored)
  else over the limit
    W-->>R: 429 review page, data kept
  else allowed
    W->>S: submit_report(draft fields, staged photos, submission_token)
    S->>DB: INSERT report + photos + SUBMITTED event (one transaction)
    S-->>W: reference (existing one if the token was already used)
    W-->>R: 303 /report/done (draft cleared, reference kept for the visit)
  end
```

Caption: the four steps, the photo staging at step 3, and the three outcomes of the final submit. Double submits return the same reference through the unique submission token (STORY-010 AC5).

### 5.2 Moderation decision with a concurrent second moderator

```mermaid
sequenceDiagram
  actor A as Moderator A
  actor B as Moderator B
  participant V as moderation.views_review
  participant S as reports.services
  participant DB as SQLite
  A->>V: POST /staff/reports/42/approve (expected_status=SUBMITTED)
  V->>S: approve_report(42, actor=A)
  S->>DB: UPDATE reports SET status='APPROVED' WHERE id=42 AND status='SUBMITTED'
  DB-->>S: 1 row
  S->>DB: INSERT report_events (STATUS_CHANGED)
  V-->>A: 303 /staff/queue ("Report published.")
  B->>V: POST /staff/reports/42/reject (expected_status=SUBMITTED)
  V->>S: reject_report(42, actor=B, reason)
  S->>DB: UPDATE ... WHERE id=42 AND status='SUBMITTED'
  DB-->>S: 0 rows
  S-->>V: ConcurrentChange(decided_by="A", at=...)
  V-->>B: 409 detail page "This report was already reviewed by A at ..."
```

Caption: optimistic concurrency with a conditional update; the first decision stands (STORY-020 AC4).

### 5.3 Retention run

`retention.services.run_retention(now, trigger, actor_id)` inserts a `RUNNING` row (overlap guard backed by a partial unique index), computes `cutoff = now - retention_months` (calendar months), then calls `reports.services.retention.process_retention_batch` until nothing is left. Each batch of 100 is **one IMMEDIATE transaction that selects and acts**: candidates `submitted_at < cutoff AND anonymised_at IS NULL`; delete SUBMITTED and REJECTED ones (re-checking the status, so a report approved meanwhile is not deleted); anonymise published ones (email, exact `lat`/`lng` **and `location_text`** NULL, photo rows and internal notes deleted, `anonymised_at` set, `ANONYMISED_BY_RETENTION` event with actor System; `public_id`, description, public point and duplicate links kept); photo files removed after commit. Afterwards `PRAGMA wal_checkpoint(TRUNCATE)` with a result check. A second run finds nothing to do (STORY-034 AC5). Details in ADR-013.

## 6. Cross-cutting concerns

| Concern | Design |
|---|---|
| Configuration | All environment-specific values from environment variables, parsed and validated once in `config/env.py` at start-up (fail fast with a clear message that never echoes a secret). Secrets not supplied by the environment are generated on first start into `/data/.secrets.env` (0600) by `bootstrap.py`, so no `.env` is needed. Full list in `contracts.md` section 11; `.env.example` holds placeholders only and no password lines (REQ-117). Flags: `DEMO_MODE` (default true), `FEATURE_PHOTOS` (default true), `FEATURE_EMAIL_UPDATES` (default false until WP-016 ships), `STAFF_AREA_ENABLED` (default true) |
| Demo credentials | Generated per install into `/data/demo-credentials.txt` (0600), shown only by `show_demo_credentials` through `docker compose exec`; never in the repo, docs, env or logs; rotated by a volume reset (ADR-004, SEC-008) |
| Demo mode (REQ-029) | `DEMO_MODE` drives both seeding on start and the `footer.demo` label. A `core` context processor exposes it to every template; the public, staff and error shells render the label as plain text with no dismiss control; the custom 500 handler renders it too; email templates append it (ADR-004, ADR-014) |
| Authentication | Staff only. Django auth, custom `StaffUser` (email login), Argon2id hashes (bounded to 2 concurrent), password validators (12+ chars, common-password list, similarity), lock after 5 failures per (email, network) for every submitted email, cross-network alert without lock, session rotation on login (ADR-005). Django admin site is **not** installed |
| Authorisation | Deny by default: every staff view carries `@staff_required` or `@admin_required`, which set a marker attribute; a test builds the URL list **from the resolver**, asserts the marker, and asserts 302 (no session, GET and POST) and 403 (moderator on admin routes) (REQ-110, REQ-111, SR-070, SR-071). Object checks return 404 for foreign ids |
| Sessions | One Django session (DB-backed, cookie `sid`, HttpOnly, SameSite=Lax, Secure when `COOKIE_SECURE=true`). Public: holds the report draft, 24 h max. Staff: middleware enforces 30 min idle and 12 h absolute (ADR-005, ADR-006) |
| CSRF | Django CSRF middleware on every POST, public and staff. Custom CSRF failure page in the shell (translated, 403) that tells the person to go back and try again; draft data stays server-side so nothing is lost |
| Input validation | Django forms on every POST; limits from AS-03 are constants in `reports/domain/rules.py`; `maxlength` in HTML mirrors them. Strict URL converters for tokens and ids |
| Request size and uploads | `BodySizeLimitMiddleware` first in the stack: `Content-Length` over 32 MiB on `/report/details` or 1 MiB elsewhere gets 413 before the body is read; no `Content-Length` gets 411. `CappedUploadHandler` + memory handler only: nothing spooled to disk; per-file 10 MiB skip. Max 10 files and 200 fields per request. `UPLOAD` throttle, decode semaphore, pixel check before decode, staging quota (ADR-007, SEC-001, SEC-002) |
| Output encoding | Django template autoescape on; `|safe` and `mark_safe` banned by a Ruff rule (`S308`) except in the reviewed `core` template tags. JS builds popups with `textContent`, never `innerHTML` or `bindPopup(string)` |
| Security headers | `core.security` middleware, full set in `contracts.md` section 14: strict CSP (adds `object-src 'none'`), `X-Content-Type-Options: nosniff` on every response, `X-Frame-Options: DENY`, `Referrer-Policy` per route group, `Permissions-Policy` (geolocation self only), `Cross-Origin-Opener-Policy: same-origin`, CORP on photos, HSTS only when `COOKIE_SECURE=true`, no CORS. No inline scripts or styles anywhere |
| Network identity | `core.throttle.network_of`: `REMOTE_ADDR`, or `X-Forwarded-For` only when `TRUSTED_PROXY_HOPS > 0`. Inside Docker every client shares one address, so per-network limits are global on the laptop (SEC-005, documented) |
| Error handling | Services raise typed errors (`reports.errors.*`, `photos.errors.*`); views map them to the status codes in `contracts.md` section 3. Custom 400/403/404/413/429/500 templates inside the shell (911 banner present), no stack traces (`DEBUG=false` outside tests) |
| Logging | JSON lines to stdout. Formatter and `PiiScrubFilter` attached to the **handler**, so Django's, gunicorn's and warnings' loggers are scrubbed too. Extended key list and regex masks for emails, references, coordinates and IP addresses (`contracts.md` section 14). Fields: time, level, logger, message, request_id, **route name** (never the raw path; no query string), status, duration_ms, report_id where relevant. Exceptions: type and location, scrubbed message, no locals. **No client IP, no gunicorn access log.** Security events at `info`/`warning` with the staff id only (REQ-156, SEC-009) |
| Observability | `/healthz` (process up) and `/readyz` (DB query + media dir writable) for compose healthchecks; the worker's heartbeat file for its healthcheck. Retention runs recorded in `retention_runs` |
| Transactions | `ATOMIC_REQUESTS=False`; reads outside `atomic()`; each service opens one short IMMEDIATE transaction (ADR-003) |
| i18n | gettext, English source strings as msgids, one catalog per app (no shared catalog file), `LocaleMiddleware` with cookie then `Accept-Language`, no URL prefix. Categories and configurable texts are per-language rows with English fallback. Dates in America/New_York with formats from ui-spec 5 (ADR-011) |
| Time | Stored in UTC (`USE_TZ=True`), displayed in `America/New_York` with "ET" |
| Accessibility | ui-spec components implemented once as template partials in `core`; every form uses the shared ErrorSummary and field partials; axe scan in e2e (ADR-015) |
| Front-end assets | Plain CSS (tokens + components) and ES2020 modules, no bundler. Leaflet 1.9.4 vendored under `core/static/vendor/leaflet-1.9.4/` with its licence. Served by WhiteNoise with hashed file names |

## 7. Non-functional requirements and how the design meets them

| NFR | Target | How | Verified by |
|---|---|---|---|
| REQ-101 to 106 Accessibility | WCAG 2.2 AA, 0 axe failures | Server-rendered semantic HTML, shared components, map optional, no CAPTCHA, PE only | axe via Playwright (QA, step 6), manual script ui-spec 8.3 |
| REQ-110, 111 Authz | Every staff action denied without session or role | Decorators + URL enumeration test | standing test from WP-001; admin-only tests in WP-010, WP-011 |
| REQ-112, 113 Passwords, lockout, sessions | 12 chars, common list, slow hash; 5 fails/15 min lock 15 min; idle 30 min; absolute 12 h | ADR-005 (lock per email and network, R6 option B; REQ-113 allows "lockout or throttling") | unit + integration tests, incl. identical behaviour for unknown emails |
| REQ-114, 124 Uploads | JPEG/PNG/WebP by content, 10 MiB, 3 per report, no metadata | Pillow decode + re-encode, size check before decode, pixel cap | tests with generated GPS-EXIF images |
| REQ-115 OWASP basics | No injection, XSS, CSRF; headers; no traces | ORM only, autoescape, CSRF, headers middleware | XSS tests on description and notes; header tests |
| REQ-116 Guessability | <= 1e-9 per guess at 100,000 reports | 12 symbols from a 32-symbol alphabet = 2^60 space; 1e5 / 1.15e18 = 8.7e-14 per guess, plus 20 lookups / 10 min | unit test (non-sequential, alphabet) |
| REQ-121 No personal data in public output | 0 occurrences | Whitelisted selectors; a privacy test seeds a report with a marker email, exact coordinates, internal note and hidden photo, then fetches every public URL and the map-points API and asserts none appears | integration test per public WP |
| REQ-122 IP handling | Not stored with reports; <= 24 h | HMAC hash in `throttle_counters`, purged hourly; no IP in logs | data inspection test |
| REQ-123 Rounding | Within 150 m, stable | 0.001 degree grid (max error about 75 m at 25.8 N: 55.6 m north-south, 50.1 m east-west) | unit test with known points |
| REQ-125 Retention | Back-dated data removed | ADR-013 | integration test with back-dated reports |
| REQ-130 LCP | <= 2.5 s Fast 4G mid-range phone | No web fonts, ~20 KB CSS, JS deferred, Leaflet only on map pages, list server-rendered | Lighthouse in step 6 |
| REQ-131 Latency | p95 <= 500 ms at 20 concurrent users, 1,000 reports | SQLite WAL, indexes in data-model.md, pagination, 3 workers x 4 threads | stdlib load script in `tests/perf/` (QA, ADR-015) |
| REQ-132 Uploads | Never hangs; progress shown | XHR upload progress (PE); gunicorn timeout 120 s; size checked per file before decode | manual throttled test |
| REQ-133 Map with 1,000 reports | Usable | No cluster plugin (PM decision). Plain circle markers on the canvas renderer, one per report, at most `MAP_MARKER_CAP` (default 200) newest matching reports, `browse.map.capped` notice; the paginated list is the complete view (ADR-009) | contract test of the cap in WP-009; manual test with `seed_demo --perf 1000` |
| REQ-140 to 144 i18n | 0 missing ES keys on public pages | Per-app catalogues, English msgids with ui-spec keys as context, English fallback, start-up warning for gaps (ADR-011) | standing coverage test from WP-001 |
| REQ-150 One command | Usable within 5 min | `docker compose up --build` on a fresh clone with no `.env`; secrets generated in the volume; migrations and seed on start | fresh-clone smoke test (`devctl smoke`) on a machine with Docker |
| REQ-151 $0 OSS | No keys | Licence table section 8 | review |
| REQ-153 OSM policy | Attribution, configurable tile URL, no prefetch | Leaflet attribution control always on, `MAP_TILE_URL` env, no tile caching or seeding | review |
| REQ-156 Logs | No personal data | Scrub filter, no access log | log inspection |

## 8. Technology stack and licences

All versions are pinned exactly in `uv.lock` by WP-001. Licences are from my knowledge of these projects and must be confirmed by the security-engineer's dependency review (licence check) before step 5.

| Component | Version line | Licence | Use | ADR |
|---|---|---|---|---|
| Python | 3.12 | PSF | Runtime | ADR-001 |
| Django | 5.2 LTS (`~=5.2`) | BSD-3-Clause | Web framework, ORM, migrations, auth, sessions, CSRF, i18n, templates | ADR-001 |
| Pillow | current major (11.x or 12.x) | MIT-CMU (HPND family) | Image decode, re-encode, thumbnails, generated demo photos | ADR-007 |
| argon2-cffi | current | MIT | Argon2id password hashing for Django | ADR-005 |
| gunicorn | 23.x | MIT | WSGI server | ADR-004 |
| WhiteNoise | 6.x | MIT | Static files with hashed names | ADR-004 |
| Leaflet | 1.9.4 (vendored) | BSD-2-Clause | Maps | ADR-009 |
| OpenStreetMap tiles | n/a | ODbL data, tile usage policy | Map background (already allowed by D7) | ADR-009 |
| US Census cartographic boundary (county) | latest vintage | Public domain (US Government work) | Service-area polygon | ADR-010 |
| Mailpit | pinned image tag | MIT | Local test mailbox (SHOULD) | ADR-014 |
| SQLite | bundled with Python | Public domain | Database | ADR-003 |
| Dev only: pytest, pytest-django, ruff, mypy, django-stubs, pip-audit, uv | current | MIT / BSD / Apache-2.0 | Tests and quality | ADR-015 |
| CI tool only: gitleaks (binary, used when installed; stdlib regex scan otherwise) | current | MIT (the `gitleaks-action` wrapper is **not** used: separate licence terms) | Secret scan (SR-154) | ADR-015 |
| Test only: Playwright for Python, axe-core (vendored JS in `tests/e2e/vendor/`) | current | Apache-2.0, MPL-2.0 | e2e and accessibility scan | ADR-015 |

No GPL or AGPL component (confirmed by TM-001 section 10 from package knowledge; WP-004 verifies from installed metadata, SR-153). No paid service. No API key. Minimum versions at build time: Django latest 5.2.x (at least 5.2.14), Pillow latest release, gunicorn >= 23.0.0, argon2-cffi latest; `pip-audit` must be clean (SR-151, SR-152).

## 9. Deployment view (high level; devops-engineer details it)

```mermaid
flowchart LR
  dev(["Developer / CEO laptop"]) -->|"docker compose up --build (or devctl up)"| compose
  subgraph compose["docker compose project incident-reporting"]
    web[web :8000] --- worker[worker]
    web --- mailpit[mailpit :8025]
    web --- vol[(appdata volume)]
    worker --- vol
  end
  dev -->|"devctl reset = compose down -v, then up"| compose
  dev -->|"devctl credentials = compose exec web show_demo_credentials"| web
```

Caption: the only environment in this delivery is `local`. There is no staging or production (D10, M7 not requested).

| Item | Decision | Owner of detail |
|---|---|---|
| Environments | `local` only. `test` = pytest with an in-memory or temp-file SQLite | devops-engineer |
| Ports | `${WEB_BIND:-127.0.0.1}:${WEB_PORT:-8000}` (not exposed to the LAN by default). The documented LAN override (`compose.lan.yaml`) also sets `STAFF_AREA_ENABLED=false`, so staff never sign in over plain LAN HTTP (SEC-007) | devops-engineer |
| TLS | None locally. Consequence: "Use my location" needs a secure context; it works on `http://localhost` but not on a phone over plain LAN HTTP (it then shows the STORY-005 AC3 message). Optional local TLS proxy is out of scope unless the PM asks | devops-engineer |
| Start | `web` entrypoint: `bootstrap` (secrets), `migrate`, `check_translations` (warning mode; `compilemessages` already done at build), `seed_demo --if-empty` when `DEMO_MODE=true`, then gunicorn. `worker` waits for `web` healthy, has its own heartbeat healthcheck, and is never scaled beyond one replica | devops-engineer |
| Reset | `devctl reset` removes the volume (after confirmation) and starts again; this also rotates every generated secret and demo password (STORY-035 AC4) | devops-engineer |
| Secrets | From the environment if supplied (`.env` is optional and gitignored), otherwise generated on first start into the volume (0600). `.env.example` has placeholders and no password lines. Start-up refuses placeholders, short secrets and equal keys | devops-engineer |
| Images | Multi-stage build: builder installs with `uv sync --frozen` and runs `compilemessages` and `collectstatic`; runtime is slim, non-root, read-only root filesystem with tmpfs `/tmp`, `cap_drop: ALL`, `no-new-privileges`, memory and pid limits, log rotation | devops-engineer |
| CI | Local-first: `devctl ci` runs lint, types, tests, translation check, offline-asset and `.env.example` checks, secret scan, image build and non-root check, smoke with log capture, `pip-audit`, licence report. `ci.yml` is a thin wrapper (it runs only after a push, which needs CEO approval) | devops-engineer |
| Prerequisites | Docker Engine or Desktop with Compose >= 2.24 (`env_file` `required: false`); internet for the first build only; host Python 3.12+ only for the optional `devctl` helper | devops-engineer |

## 10. Security, data and ops hooks (for the specialist reviews in parallel)

**Status 2026-12-08:** all three reviews are done (TM-001 and SECREQ-001, DBREV-001, DEVOPS-001). Their answers to the questions below are applied; the resolutions are in section 13. The tables below are kept as the review record.

### 10.1 For the security-engineer (threat model, `project/security/threat-model.md`)

Initial threat sketch to deepen with STRIDE; each row names the design control and what to check. Answers: TM-001 section 9.

| # | Element / flow | STRIDE | Threat | Design control | Please review |
|---|---|---|---|---|---|
| T1 | `POST /staff/sign-in` | S | Credential stuffing, password guessing | Per-account lockout 5/15 min (REQ-113) + per-IP throttle 20/15 min, generic error | Lockout enables account-DoS by anyone who knows a staff email: accept or change? (needs CEO risk acceptance if kept) |
| T2 | Staff session | S, E | Session theft, fixation | HttpOnly, SameSite=Lax, rotation on login, idle/absolute timeouts, `Secure` only when TLS | Acceptable without TLS for a local demo? MFA deferred (OQ-07) |
| T3 | Every staff route | E | Missing decorator, IDOR | Deny-by-default decorators + URL enumeration test | Is the enumeration test sufficient? |
| T4 | Photo upload | T, D, E | Polyglot files, decompression bombs, path traversal, huge bodies | Content decode with Pillow, pixel cap 50 MP, re-encode to JPEG, random names, body caps, never served from static | Pillow attack surface; should uploads be processed in the `worker` instead of `web`? |
| T5 | Photo serving | I | Unapproved or hidden photo fetched by URL | Public view checks decision = APPROVED and report published and not anonymised on every request; random 22-char public photo ids; `Cache-Control: no-cache` public, `no-store` staff and draft (contracts.md 7.2) | Confirm `no-cache` is enough for "disappears at once" (STORY-022 AC3) |
| T6 | Public pages, map-points API | I | Leak of email, exact location, notes, staff names | Whitelisted selectors + privacy regression test per WP | Add other markers to the test? |
| T7 | Lookup | I | Reference enumeration | 2^60 space + 20 per 10 min per network; POST form, no reference in URLs or logs | IP rotation bypass is accepted for a prototype? |
| T8 | Submit | D | Spam floods | 5/h per network, honeypot, min elapsed time, body caps | Is a global (all-IP) ceiling needed? |
| T9 | Description, notes, category texts | T, I | Stored XSS | Autoescape, Ruff `S308`, `textContent` in JS, strict CSP without `unsafe-inline` | Confirm CSP works with Leaflet (it sets styles via CSSOM, which CSP allows) |
| T10 | History and accounts audit | R | Staff deny actions | Append-only event tables, no edit/delete paths; optional SQLite triggers blocking UPDATE | Decide on triggers (with database-engineer) |
| T11 | Logs | I | PII in logs | Scrub filter, no IP, no query strings | Review filter key list |
| T12 | Unsubscribe link (SHOULD) | S, T | Forged or guessed links | Django `signing` (HMAC with `SECRET_KEY`, salt per purpose), GET shows a confirm page, POST acts | Confirm |
| T13 | Configurable 911 text (SHOULD) | T | Malicious or careless admin edit removes 911 instruction | Required field, hint, history of text edits in `site_texts.updated_by` | Should the 911 line be non-editable? |
| T14 | Open redirect on `next` (language switch, sign-in) | S | Phishing redirect | `url_has_allowed_host_and_scheme` on every `next`; sign-in `next` must start with `/staff/` | Confirm |
| T15 | Draft in `django_session` | I | Description, optional email and exact point of unsubmitted drafts readable in the DB file | 24 h expiry, hourly `clearsessions`, deleted at submit/cancel, `secure_delete` (ADR-006) | Accept for the prototype? Privacy notice mentions the functional cookie |
| T16 | Staff report page | I | Moderators see exact location and photos without MFA | Email masked (UQ-13), staff-only views, audit of actions | Confirm masking is enough; full email display would be an M4 decision |
| T17 | Demo credentials | S | Default or committed demo passwords | Env only, placeholders refused at start, ports bound to `127.0.0.1` (REQ-117) | Confirm |
| T18 | CSV export (COULD) | T | Formula injection in spreadsheets | Prefix `'` on cells starting with `=`, `+`, `-`, `@`, tab or CR (STORY-038 AC3) | Confirm |

Also requested: dependency licence and CVE review of section 8, the decision on MFA (OQ-07), and whether field-level encryption of `reporter_email` at rest is required for the prototype (my recommendation: not for the local prototype; required before any real use). Security requirements found in the review should come back as CHANGE REQUESTs against `contracts.md` or as ACs for the BA, so they land in a named work package.

### 10.2 For the database-engineer (refine `data-model.md`, own WP-002)

- Confirm SQLite settings: WAL, `synchronous=NORMAL`, `busy_timeout`, `transaction_mode=IMMEDIATE`, `foreign_keys=ON`, **`secure_delete=ON`** (redaction and retention must not leave old text in free pages), WAL checkpoint after retention.
- Finalise column types, `CHECK` constraints (status-dependent reasons, coordinate pairs, lengths), FK `ON DELETE` behaviour and indexes against the queries in `data-model.md` section 6.
- Decide whether append-only is enforced by SQLite triggers on `report_events` and `staff_account_events` (UPDATE blocked; DELETE allowed only through the report cascade).
- Write the data migration that seeds the 12 categories (EN/ES), the default site texts and the default settings row.
- Check that the schema stays portable to PostgreSQL (no SQLite-only SQL in migrations), so ADR-003's exit path is real.
- Review the throttle counter table for write contention under 20 concurrent users.
- Review the `staff_users` and `staff_account_events` models and migration `0001`, which WP-001 creates (Django needs the custom user model in the first migration). Suggested changes go to WP-001 before it merges.
- Confirm the decision in data-model 4.6: internal notes are deleted at anonymisation (ADR-013).

### 10.3 For the devops-engineer (detail section 9, own WP-004)

- Dockerfile (multi-stage, non-root, read-only rootfs, `HEALTHCHECK`), `compose.yaml` (web, worker, mailpit under profile `email`, named volume, healthchecks, `127.0.0.1` binds), `.env.example` (every variable in `contracts.md` section 11), `.dockerignore`, Makefile targets (`up`, `down`, `reset`, `logs`, `lint`, `format`, `typecheck`, `test`, `test-e2e`, `audit`, `retention`, `seed-perf`, `smoke`).
- Web entrypoint order and the `DEMO_MODE` condition from section 9; worker waits for web healthy.
- Make sure `gettext` is present in the builder stage only, for `compilemessages`.
- No gunicorn access log; app logs to stdout as JSON; document how to read them.
- Named volume, never a bind mount, for `/data` (SQLite WAL locking on macOS/Windows shared folders, ADR-003).
- GitHub Actions CI with least-privilege permissions and pinned actions; optional PostgreSQL portability job if the database-engineer asks for it.
- Runbook entries: start, reset, run retention by hand, open the mailbox, change the tile URL, where data lives, never set `DEMO_MODE=false` without a reset.

### 10.4 Ops hooks built into the application (for devops-engineer and QA)

| Hook | Where | Contract |
|---|---|---|
| Liveness / readiness | `/healthz` (no DB), `/readyz` (DB query + media writable) | contracts.md 2.3 |
| Demo switch | `DEMO_MODE` env: seeding + label everywhere | ADR-004 |
| Feature flags | `FEATURE_PHOTOS`, `FEATURE_EMAIL_UPDATES` | contracts.md 11, work-packages.md 7 |
| Structured log events | JSON lines with fixed event names, no personal data | contracts.md 14 |
| Commands | `seed_demo`, `run_retention`, `run_worker --once`, `check_translations --strict` | contracts.md 13 |
| Retention record | `retention_runs` table, last runs shown on `/staff/settings` | ADR-013 |
| Stub detection | `core.stubs.is_stub`; `test_no_stubs_left` gates the MUST release | work-packages.md WP-015 |

### 10.5 For QA (step 6)

- Standing automated guards exist from WP-001/WP-003 on: route contract, deny-by-default, i18n coverage, privacy markers. QA adds e2e (Playwright + axe), the REQ-131 load script and the manual ui-spec 8.3 script.
- Demo data from WP-015 covers every status, both languages, old reports for retention, a duplicate pair and photos; `seed_demo --perf 1000` for REQ-131 and REQ-133.

## 11. Decisions resolved in this design (designer and BA questions)

| Question | Decision | Where |
|---|---|---|
| UQ-01 Home counts toward 5 screens? | No (PM decision). Flow is check, what and where, details, review, confirmation | PM |
| UQ-04 Closure reason wording | "Closed: please use the official County channel (311)" (PM decision); enum code `USE_OFFICIAL_CHANNEL` | contracts.md 8 |
| UQ-05 Marker clustering | No plugin (PM decision). Plain circle markers on the canvas renderer, one per report, capped at `MAP_MARKER_CAP` = **200** newest matching reports (configurable 50-1,000) with the `browse.map.capped` notice; the list is the complete equivalent | ADR-009 |
| UQ-07 Retention run on the settings screen | `/staff/settings` is built in WP-014 (MUST) with only the retention part; the texts and period panels are slots filled by WP-019 (SHOULD) | work-packages.md 6.2 |
| UQ-09 Demo label | `footer.demo` rendered by the shared public, staff and error shells when `DEMO_MODE=true`; appended to emails | ADR-004 |
| UQ-13 Email visible to staff | Masked only ("m•••@example.org"); full display would be an M4 decision | contracts.md 9.5 |
| Status disclaimer in emails | Every status-update email carries `report.disclaimer` (PM decision) | ADR-014, contracts.md 12 |
| UQ-06 Category order | `sort_order` integer plus `is_fallback` flag; ordering is `(is_fallback, sort_order, id)`, so "Other" is always last | data-model.md 4.2 |
| UQ-10 Reference and public id | Reference: 12 symbols from `23456789ABCDEFGHJKLMNPQRSTUVWXYZ`, shown `XXXX-XXXX-XXXX`. Public page id: separate 10-symbol id from the same alphabet. The reference is never shown on public pages | ADR-006 |
| UQ-12 Draft storage | Server-side draft in the Django session (DB), opaque cookie, 24 h expiry, deleted on submit; staged photos on disk, purged after 24 h | ADR-006 |
| OQ-02 Service-area boundary | US Census cartographic boundary polygon for Miami-Dade (FIPS 12086), simplified, vendored as GeoJSON, pure-Python point-in-polygon; fallback hand-traced approximate polygon if the file cannot be obtained | ADR-010 |
| OQ-03 / STORY-036 | No geocoding at all; STORY-036 not built (PM decision, ISS-004) | ADR-009 |
| Email coupling (009 + 013) | One optional work package (WP-016) and one flag `FEATURE_EMAIL_UPDATES` (default false); WP-007's field plumbing is not rendered or accepted while the flag is false | work-packages.md 7 |
| Photo coupling (008 + 022) | Photo input rendered only when `FEATURE_PHOTOS=true`; WP-005, WP-007 and WP-012 ship in the same release; the flag is set false in any demo build where WP-012 is not DONE | work-packages.md 7 |

## 12. Risks and technical debt

| # | Risk / debt | Impact | Mitigation | Owner |
|---|---|---|---|---|
| R1 | SQLite write contention (`database is locked`) under concurrent staff actions + worker | Errors under load | IMMEDIATE transactions, `busy_timeout` 20 s, short transactions, batched retention; ADR-003 exit to PostgreSQL | database-engineer |
| R2 | Census boundary file cannot be downloaded from the build environment | Service-area check less exact | ADR-010 fallback polygon + moderators reject out-of-area (BR-04) | software-developer (WP-003) |
| R3 | OSM tile server blocks or throttles demo traffic | Map blank | Text location path always works; `MAP_TILE_URL` can point elsewhere (needs M3 if it is a new service) | devops-engineer |
| R4 | Geolocation unavailable on phones over plain HTTP | "Use my location" fails on LAN demos | Documented; graceful error path; optional TLS later | devops-engineer |
| R5 | Pillow CVEs in image decoders | Security | Pin and audit; limit formats to JPEG/PNG/WebP via `formats=` argument; pixel cap | security-engineer |
| R6 | ~~Per-account lockout can be abused to lock staff out~~ **Resolved** by option B (lock per email and network, cross-network alert only; PM decision 2026-12-08, ADR-005). Residual: Low | - | - | - |
| R7 | Django 5.2 LTS needs Python 3.10 to 3.13; Python 3.14 not supported | None now | Pin 3.12 | devops-engineer |
| R8 | Spanish strings are drafts | Quality | AS-13 native review before outside demos | PM |
| R9 | 13 Django apps, stub views and template slots for file ownership | Some boilerplate and a hand-over discipline | Generated once in WP-001; stubs and slots listed in work-packages.md 6; `test_no_stubs_left` in WP-015 | software-architect |
| R11 | 15 MUST packages, 7 on the critical path | Schedule | Waves allow up to 5 packages in parallel; WP-001, WP-003, WP-007 and WP-012 have pre-defined split lines | PM |
| R10 | Debt: no MFA, no field encryption, no backups, no TLS, references stored in plain text (DBREV R-4), secrets in the data volume, Pillow in the web process | Not production-ready | Listed in final report; required before any real use | PM |
| R12 | Docker daemon not verified in the build sandbox (DEVOPS-001 section 7) | Image, compose and smoke steps may only be checked statically during the build | `devctl ci` reports `SKIPPED (no docker)` loudly; smoke and image checks run on a machine with Docker before the CEO sees the prototype; the final report states whether they ran | devops-engineer, PM |
| R13 | Inside Docker every client shares one network address (SEC-005) | Per-network limits are global locally; a load test or several testers can trip them | Documented; QA and perf runs raise limits through env (SR-083); `TRUSTED_PROXY_HOPS` before any exposure | QA, devops-engineer |
| R14 | Review additions grow WP-001 (L+), WP-002 and WP-004 (M+) | Schedule | WP-001 split A/B recommended; critical path unchanged | PM |
| R15 | Compose `env_file` `required: false` needs Compose >= 2.24 | Older Docker installs fail without `.env` | Prerequisite documented; fallback: `devctl init` creates an empty `.env` | devops-engineer |

## 13. Review resolutions (2026-12-08)

PM decisions applied without reopening: (a) R6 option B; (b) demo credentials generated on first start into the volume, shown only by a credentials command; (c) `location_text` nulled at anonymisation; (d) everything else applied, trade-offs resolved to the lowest-risk local option (marked **TO**).

### 13.1 Security (TM-001, SECREQ-001)

| Finding | Resolution | Where |
|---|---|---|
| SEC-001 (High) upload body not capped | Three layers: `BodySizeLimitMiddleware` first (413 before reading, 411 without length), `CappedUploadHandler` + memory handler only (nothing on disk, 10 MiB per-file skip), Django file/field count limits; tmpfs `/tmp` 64 MiB. **Closed in design** | ADR-007; contracts 1, 3.1, 4.3, 9.2, 9.4, 11; WP-001, WP-005, WP-004 |
| SEC-002 decode and staging exhaustion | `UPLOAD` scope 30 files/h, decode semaphore 2, hash semaphore 2, pixel check before `load()`, JPEG `draft()`, frame 0, staging quota 1 GiB (503), `mem_limit` | ADR-007, ADR-008; contracts 4.3, 11; WP-003, WP-005, WP-007, WP-010, WP-004 |
| SEC-003 enumeration through lockout | Failure counters per (email, network) for every submitted email; lockout columns dropped; identical sequences tested | ADR-005, ADR-008; data-model 4.1, 4.8; contracts 5, 9.3; WP-003, WP-010 |
| SEC-004 targeted lockout (R6) | Option B (PM decision a): lock per email and network; cross-network counter alerts only | ADR-005; WP-010 |
| SEC-005 one address inside Docker | `TRUSTED_PROXY_HOPS` (default 0); documented global-limit behaviour; QA raises limits; smoke test records it | ADR-008; contracts 11; WP-003, WP-004; risk R13 |
| SEC-006 staged-token traversal | Format `^[0-9a-f]{32}$` and draft membership before any file-system call; path containment assert; strict URL converters | ADR-006, ADR-007; contracts 1, 4.3, 9.4, 10; WP-005, WP-006, WP-007 |
| SEC-007 LAN clear text | LAN override sets `STAFF_AREA_ENABLED=false` (staff 404); runbook warning | ADR-004, ADR-005; contracts 1, 11; WP-001, WP-004 |
| SEC-008 demo credentials | PM decision b: `bootstrap.py` generates secrets and demo passwords into `/data` (0600); `show_demo_credentials` via `compose exec`; no password variables at all (**TO**: stricter than SR-021, which allowed env-supplied passwords); fresh clone runs without `.env`; `devctl init` never generates secrets on the host | ADR-004; contracts 11, 13; data-model 7; WP-001, WP-004, WP-015 |
| SEC-009 PII in logs | Handler-level filter, extended keys, regex masks, URL names, scrubbed exceptions, gunicorn through the same handler | contracts 14; WP-001, WP-004 |
| SEC-010 drafts outlive 24 h, unthrottled | 24 h from `created_at` enforced by the wizard; **TO**: a light `DRAFT` scope (60/h) rather than counting drafts against `UPLOAD` | ADR-006, ADR-008; contracts 4.1; WP-006 |
| SEC-011 911 text | `tel:911` and "911" are template constants; `save_texts` requires "911" | data-model 4.3; contracts 5; WP-001, WP-019 |
| SEC-012 OSM sees IP and area | Accepted with a privacy-notice statement (CHANGE REQUEST to the BA, STORY-018) | WP-008 |
| SEC-013 real-use drift | Start-up refuses `DEMO_MODE=false` without `COOKIE_SECURE=true` or with active `seed_demo` accounts | ADR-004, ADR-005; WP-001, WP-015 |
| SEC-014 append-only by code only | SQLite `BEFORE UPDATE` triggers on all three tables | ADR-012; data-model 4.12; WP-002 |
| SEC-015 container hardening | `cap_drop`, `no-new-privileges`, `mem_limit`, `pids_limit`, tmpfs, pinned tags, CI least privilege | ADR-004; WP-004 |
| SEC-016 CSV exports the reference | Export `public_id` (CHANGE REQUEST to the BA, STORY-038 AC1) | WP-020 |
| TM-001 T1-T18 answers | Applied: resolver-based deny test with marker (T3), processing stays in web (T4), `no-cache` + check before 304 (T5), extra privacy markers (T6), IP rotation accepted (T7), no global ceiling (T8), CSP additions (T9), triggers (T10), scrub list (T11), MFA deferred to real use (T2, R10) | ADR-005, ADR-007, ADR-008; contracts 7, 14; WP-001, WP-003 |
| SECREQ-001 SR-010 to SR-156 | Every SR id assigned to a work package or QA | work-packages.md sections 0, 4 and 9 |
| SECREQ-001 section 16 proposed ACs | CHANGE REQUESTs for the business-analyst (STORY-019 AC3/AC8/AC9, STORY-008 AC7/AC8, STORY-018, STORY-033, STORY-035, STORY-038) | PM routes |

### 13.2 Database (DBREV-001)

| Finding / change | Resolution | Where |
|---|---|---|
| 1 (D-01) location CHECK vs redaction | CHECK C2 kept; empty location text on a report without a pin stores `REDACTED_PLACEHOLDER` (**TO**: placeholder instead of refusing, so a privacy redaction is never blocked) | data-model 4.4; contracts 5, 9.5 |
| 2 (D-02) placeholder length | `REDACTED_PLACEHOLDER` = "[removed by a moderator]" (24 chars) | contracts 9.2 |
| 3 (D-03) duplicate link | CHECK C6; no "DUPLICATE implies link" CHECK; reverse-rejection and reopen clear `duplicate_of_id` | data-model 4.4; ADR-012; contracts 5, 9.5 |
| 4 (D-04) anonymised invariant | CHECK C8 (also covers `location_text`); `ReportLocked` 409 on location/email edits | data-model 4.4; ADR-012; contracts 3.1, 5 |
| 5 (D-06) lengths | `Length` CHECKs everywhere, exact lengths, no empty strings | data-model 0, 4 |
| 6 (D-07) JSON | `JSONField`; key allow-list in `record_event` | data-model 4.5; contracts 9.3 |
| 7 (D-08) county box | Global coordinate ranges; polygon in code | data-model 4.4 |
| 8 (D-08b) event and status checks | Actor coupling, `to_status` required for `STATUS_CHANGED`, published needs `published_at`, `email = lower(email)` + plain UNIQUE | data-model 4.1, 4.4, 4.5 |
| 9 (D-08e) singletons | Partial unique on `is_fallback`; last-admin and last-category checks inside the write's `atomic()`; PostgreSQL lock note | data-model 0, 4.2; ADR-003 |
| 10 (D-08d) reserved word, run checks | `trigger_kind`; RUNNING iff no `finished_at`; partial unique RUNNING index | data-model 4.9 |
| 11 (D-08f) env in migrations | Migration inserts 12; effective value = admin-saved value, else `RETENTION_MONTHS_DEFAULT` (**TO**: read at run time, never written to the table, so no start-up write and no new command) | data-model 4.3; contracts 9.3, 11 |
| 12 (D-08c) FK indexes | Explicit `db_index` per FK, `idx_` names | data-model 6 |
| 13 (D-09) retention scan | Predicate `submitted_at < cutoff AND anonymised_at IS NULL`; partial index | data-model 6; ADR-013 |
| 14 (D-10) map index | Point index and "group by" dropped; map = browse query with cap | data-model 6 |
| 15 (C-1) ABA | `expected_changed_at` hidden field; `Expected` dataclass | ADR-012; contracts 1, 5, 9.5 |
| 16 (C-2) | `ATOMIC_REQUESTS=False`; PRAGMAs via `init_command` | ADR-003 |
| 17 (C-4) throttle upsert | `F()` update, create, one retry; no raw SQL | data-model 4.8; ADR-008 |
| 18 (C-5, C-6) | C-5 obsolete (lockout columns dropped by R6 B; lock counters use the C-4 pattern); C-6 overlap guard applied | data-model 4.8, 4.9; ADR-013 |
| 19 (D-05) select and act in one transaction | Applied with status and `anonymised_at` re-checks | ADR-013; contracts 9.6; WP-014 |
| 20 (R-1, M4) `location_text` at anonymisation | PM decision c: set NULL. Listed as an M4 item in `approval-summary.md` | ADR-013; data-model 4.4, 5 |
| 21 (R-3) checkpoint and `secure_delete` | `init_command` on every process; hourly checkpoint with result check; residue test in WP-002 | ADR-003, ADR-013; WP-002, WP-014 |
| 22 (R-5, R-6, R-8) | Mailbox and orphan files listed as prototype debt; confirm pages with counts (run now and period change); drafts "about 25 h" | data-model 5; contracts 2.2, 5; WP-014, WP-019 |
| 23 (S-1) seed vs start-up retention | Old seed reports at `cutoff + 10 days`; `--include-expired`; retention tested with factories | data-model 7; contracts 13; WP-015 |
| 24 (S-2 to S-4) | Historical models, idempotent by natural key, reverse function, `ensure_reference_data()`, injected clock (no `auto_now`), synthetic data, outer `atomic()` for `--perf`. **TO** for S-4: references and public ids always from `secrets`, never seeded (not guessable even in demo mode) | data-model 0, 7; ADR-006; WP-002, WP-015 |
| 25 constraints in `0001`, migration order | Applied | data-model 0 |
| C-3 check-then-act | CHECK backs the map-point precondition; `IntegrityError` mapped to the 400 | ADR-012; contracts 9.5 |
| C-7 two containers on one WAL | Same named volume read-write, one worker, only web migrates | ADR-003; WP-004 |
| C-8 session saves | `SESSION_SAVE_EVERY_REQUEST` off | ADR-005 |
| R-2 events of anonymised reports | Test scans them (WP-014) | WP-014 |
| R-4 plain-text reference | Accepted locally; HMAC before real use | ADR-006; risk R10 |
| R-7 UTC compare | Stated (`USE_TZ=True`, UTC text sorts) | data-model 0 |
| Q1-Q7 | All answered and applied (PRAGMAs, CHECKs, triggers yes, indexes, PostgreSQL job as COULD, notes deleted at anonymisation, `staff.0001` review) | data-model 8 |
| WP-002 corrections 1-3 | `staff/migrations/0002_append_only_trigger.py` added to WP-002; PostgreSQL CI job removed (COULD after WP-004); residue, PRAGMA, run-guard, invariant, `ensure_reference_data()` tests added | WP-002 |

### 13.3 Ops (DEVOPS-001)

| Issue | Resolution | Where |
|---|---|---|
| 1 secrets break one command | Superseded by PM decision b: generation inside the volume by the web entrypoint; no `.env` needed; `devctl init` only copies `.env.example` (no host-side secrets). CHANGE REQUEST answered: a host-side init is not needed | ADR-004; contracts 11; WP-001, WP-004 |
| 2 no `make` on Windows | `scripts/devctl.py`, Makefile as wrapper, raw commands documented | ADR-004; WP-004 |
| 3 CRLF entrypoints | `.gitattributes` in WP-001 (CHANGE REQUEST accepted) | WP-001 |
| 4 read-only rootfs | tmpfs `/tmp`, `--worker-tmp-dir /dev/shm`, `PYTHONDONTWRITEBYTECODE` | ADR-004; WP-004 |
| 5 volume ownership | `/data` owned by uid 10001 in the image | WP-004 |
| 6 WAL across containers | Named volume only, never `:ro`, one worker, only web migrates | ADR-003; WP-004 |
| 7 healthchecks | Python `urllib`; image `/healthz`, compose `/readyz` with start period | ADR-004; WP-004 |
| 8 worker health | `run_worker` heartbeat file (CHANGE REQUEST accepted for WP-014); WP-001 stub also touches it, so WP-004 adds the healthcheck from the start | ADR-013; contracts 13; WP-001, WP-004, WP-014 |
| 9 start order | `depends_on` healthy, `stop_grace_period`, `init: true` | WP-004 |
| 10 Mailpit | Pinned tag, version check off, `MP_MAX_MESSAGES`, no volume, no `depends_on` | ADR-004; WP-004, WP-016 |
| 11 ports and LAN | `WEB_BIND`/`WEB_PORT` listed as compose-only variables (CHANGE REQUEST accepted); LAN override with `STAFF_AREA_ENABLED=false` | contracts 11; WP-004 |
| 12 destructive commands | Fixed project name; smoke in its own project; reset confirmation | ADR-004; WP-004 |
| 13 log growth | json-file rotation 10m x 3 | ADR-004; WP-004 |
| 14 host Python 3.13 | Tests always through `uv run` on 3.12; CI version check | WP rules (section 0); WP-004 |
| Section 5 CI outline | Adopted as `devctl ci`; `ci.yml` thin wrapper | WP-004 |
