# Technical notes

Audience: developers. Sources: `project/architecture/overview.md`, the hand-offs in `project/handoffs/`, `.env.example`, `compose.yaml`, `scripts/devctl.py`.

## Architecture

A single Django 5.2 application with SQLite (WAL mode), server-rendered pages, small amounts of vanilla JavaScript and vendored Leaflet (1.9.3, not 1.9.4: ISS-007). Photos are re-encoded without metadata. A second process (the worker) runs housekeeping.

```mermaid
flowchart TB
  browser([Browser]) -->|HTTP :8000| web["web: gunicorn + Django"]
  browser -->|tiles| osm[["tile.openstreetmap.org"]]
  web -->|SQLite file I/O| vol[("data dir: db.sqlite3, media/")]
  worker["worker: run_worker loop"] -->|SQLite file I/O, file deletes| vol
```

Caption: with Docker, `web` and `worker` are two containers from one image sharing one volume. Without Docker only the dev server runs (no worker, so no automatic retention).

### Layout (`src/incident_reporting/`)

| App | Responsibility |
|---|---|
| `config` | Settings from validated environment variables, URLs, WSGI, database options |
| `core` | Page shells, 911 banner, middleware, security headers, rate-limit counters, health endpoints, logging |
| `geo` | Service-area check, coordinate rounding |
| `catalog` | Categories and site texts |
| `reports` | Report models, lifecycle, services (submission, moderation, retention), selectors |
| `photos` | Upload validation, re-encoding, storage, permission-checked serving |
| `wizard` | Emergency check and the 4-step report form |
| `pages` | Home, About, Privacy, Lookup |
| `browse` | Public list, map, map-points API, report page |
| `staff` | Staff user, sign-in, lockout, sessions, accounts |
| `moderation` | Queue, report detail, approve or reject, photo decisions |
| `retention` | Retention job, worker, settings page |
| `demo` | `seed_demo` command |
| `notifications` | Present, email updates not built |

Rule: apps call each other only through services and selectors, never another app's models.

Other paths: `tests/` (unit, integration, e2e), `scripts/devctl.py`, `Dockerfile`, `compose.yaml`, `docker/`, `requirements.lock`, `requirements-dev.lock`.

## Configuration

Variables come from the environment (Docker: `.env`, optional). `devctl local` ignores `.env`. The authoritative, checked list is `.env.example`; `devctl ci` fails if the app reads a variable missing there. Defaults below are the `.env.example` values.

| Variable | Default | Purpose |
|---|---|---|
| `SECRET_KEY`, `THROTTLE_HMAC_KEY` | generated | Secrets, generated on first start into the data dir. Weak or equal values are refused |
| `DEBUG` | `false` | Django debug |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | Allowed Host headers |
| `SITE_BASE_URL` | `http://localhost:8000` | Public base URL |
| `COOKIE_SECURE` | `false` | Secure cookie flag (set true behind TLS) |
| `DATA_DIR` | `/data` (Docker); `./data` for `local` | Database, media, generated secrets and demo logins |
| `LOG_LEVEL` | `INFO` | Log level |
| `APP_LANGUAGES` | `en:English,es:Español` | Offered languages |
| `DEMO_MODE` | `true` | Demo label, seed data and demo accounts |
| `STAFF_AREA_ENABLED` | `true` | Turn the staff area on or off |
| `TRUSTED_PROXY_HOPS` | `0` | Proxies trusted for the client IP |
| `FEATURE_PHOTOS`, `FEATURE_EMAIL_UPDATES` | `true`, `false` | Feature switches |
| `MAP_TILE_URL`, `MAP_TILE_ATTRIBUTION`, `MAP_MARKER_CAP`, `MAP_DEFAULT_CENTER`, `MAP_DEFAULT_ZOOM` | OSM tiles, 200, `25.76,-80.19`, 10 | Map settings |
| `SUBMIT_LIMIT_PER_HOUR` | 5 | Report submissions per client |
| `LOOKUP_LIMIT_PER_10_MIN` | 20 | Lookup attempts |
| `DRAFT_LIMIT_PER_HOUR`, `UPLOAD_LIMIT_PER_HOUR` | 60, 30 | Draft starts, photo uploads |
| `SIGNIN_LIMIT_PER_15_MIN`, `LOCKOUT_THRESHOLD`, `LOCKOUT_MINUTES`, `SIGNIN_ALERT_PER_DAY` | 20, 5, 15, 50 | Sign-in protection |
| `MIN_SUBMIT_SECONDS` | 5 | Minimum time before submit is accepted |
| `PHOTO_MAX_PIXELS`, `PHOTO_CONCURRENCY`, `PASSWORD_HASH_CONCURRENCY`, `STAGING_MAX_BYTES` | 50000000, 2, 2, 1 GiB | Resource limits |
| `STAFF_IDLE_MINUTES`, `STAFF_ABSOLUTE_HOURS` | 30, 12 | Staff session limits |
| `RETENTION_MONTHS_DEFAULT` | 12 | Retention period |
| `HOUSEKEEPING_INTERVAL_SECONDS` | 3600 | Worker cycle |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_FROM` | `mailpit`, 1025, `noreply@example.org` | Email (unused: not built) |
| `DEMO_ADMIN_EMAIL`, `DEMO_MODERATOR1_EMAIL`, `DEMO_MODERATOR2_EMAIL` | `*@example.org` | Demo account emails |
| `WEB_BIND`, `WEB_PORT`, `COMPOSE_PROFILES` | `127.0.0.1`, 8000, empty | Read by `compose.yaml` only |

## Tests and checks

Run each command on its own, from the repository root. Install dev tools first: `python3 -m pip install -r requirements-dev.lock`.

| Purpose | Command |
|---|---|
| Everything below in order | `python3 scripts/devctl.py ci` (also `make ci`) |
| Tests | `python3 -m pytest -q` |
| Lint | `python3 -m ruff check .` |
| Format check | `python3 -m ruff format --check .` |
| Types | `python3 -m mypy src` |
| Dependency audit | `python3 -m pip_audit -r requirements.lock` |

Last recorded results (hand-offs and QA round 1, Python 3.13): 1600 passed, 1 skipped (notifications Spanish catalogue); ruff, format and mypy clean; 21 e2e tests (test client, no browser) pass; pip-audit found no known vulnerabilities. These were not re-run for this documentation task. No hosted CI exists.

## Data retention

- Default 12 months (`RETENTION_MONTHS_DEFAULT`), applied by the worker each cycle or on demand (`python3 -m incident_reporting run_retention`, or admin **Run retention now** at `/staff/settings`).
- Unpublished reports (submitted or rejected) older than the cutoff are deleted. Published reports are anonymised: location text, photos and internal notes are removed, an event is recorded.
- Only the worker runs retention automatically. Without Docker nothing runs it unless you do. Retention was not exercised in a live run (QA story 034 not verified live; covered by automated tests).
- Throttle counters, expired sessions, staged photos and submission tokens are purged after 24 hours.

## Security notes

- Server-side validation, CSRF on all forms, strict Content-Security-Policy and other security headers (checked by QA on the dev server).
- Photos are decoded and re-encoded, so EXIF and GPS are removed; photo URLs are not guessable and unapproved photos are not served.
- Public pages show rounded coordinates only. Reference numbers never appear in URLs.
- Rate limits (submit, lookup, upload, sign-in) and account lockout. Staff passwords are hashed with Argon2, minimum 12 characters.
- Demo passwords are generated per install, written to the data dir (mode 0600), and never logged.
- Security review: `project/security/code-review-1.md`. Open items include SEC-017 (untracked run logs in the repo root), SEC-018 (no hashes, no CI), SEC-019 (sign-in window edge) and SEC-021 (photo memory use under load).

## Known limitations

| Limitation | Reference |
|---|---|
| Deferred build: STORY-023 and 024 (redact, correct, status changes) and all optional features (email updates, filters, admin screens, export, address search); their routes answer 501 | ISS-008 |
| Published reports cannot be redacted in the UI | ISS-008 |
| Typed-only location cannot be published | ISS-009, BUG-001 |
| `/staff` without a trailing slash returns 404 | BUG-002 |
| Rate limits are global inside Docker (all clients share one key); `compose.lan.yaml` widens this to the LAN | SEC-005 |
| No TLS, no multi-factor sign-in, no backups, no encryption at rest | design scope |
| Spanish is a draft, needs native review; staff UI English only | UQ-03 |
| 311 and 911 facts partly verified | ISS-005 |
| Legal and records review pending | ISS-003 |
| Dependency lock has no hashes; no hosted CI | ISS-010 |
| Docker never built or run; Python 3.12 untested (tests on 3.13) | ISS-006, ISS-010 |
| Leaflet 1.9.3 instead of 1.9.4 | ISS-007 |
| No browser testing (map, geolocation, layout, accessibility) | QA round 1 |

Not for real use. Any real deployment needs its own approval, legal review and the items above resolved.
