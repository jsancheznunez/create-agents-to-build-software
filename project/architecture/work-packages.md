---
id: WP-PLAN-001
title: Work packages for the incident reporting prototype
status: IN_REVIEW
owner: software-architect
updated: 2026-12-08
links: [ARCH-001, DATA-001, CONTRACTS-001, STORIES-001, PRD-001, NFR-001, SECREQ-001, TM-001, DBREV-001, DEVOPS-001, ADR-001, ADR-004, ADR-015]
---
# Work packages

Input for the PM's task plan in step 4. **15 MUST packages** (WP-001 to WP-015) cover all 25 MUST stories and REQ-029. **5 optional packages** (WP-016 to WP-020) cover the SHOULD and COULD stories. STORY-036 is not built (PM decision, ISS-004).

Each package is sized for **one agent run** (one owner, one concern, testable alone). Three are marked L: they are the largest that still fit one run, and each has a pre-defined split line if the PM prefers smaller tasks.

`pkg/` means `src/incident_reporting/`. "Contract" means `project/architecture/contracts.md`.

## 0. Rules for every package

| Rule | Detail |
|---|---|
| File ownership | A package writes **only** the files listed under "Files owned". Two packages that can run in parallel never share a file. Files that pass from one package to a later one are listed in section 6 (stubs, slots and sequential files) |
| Contract first | Routes, form fields, JSON, interfaces, env vars and commands are fixed in the contract. A package that needs a change stops and asks the software-architect (NEEDS_DECISION) |
| No new dependencies | All runtime and dev dependencies are added once by WP-001 (ADR-001, ADR-015). Any other package is an M3 decision |
| i18n | Public strings use `{% translate ... context "<ui-spec key>" %}` / `pgettext`. Every new public string gets its Spanish entry in the package's own app catalogue in the same package (ADR-011) |
| Privacy | Public views read only through `reports.selectors.public` and `photos.selectors`. Every public-facing package adds a `tests/integration/privacy/test_<area>.py` that uses `assert_no_private_data` |
| Standing tests | Every package keeps these green: `test_routes_contract.py`, `test_staff_routes_deny_by_default.py` (URL list from the resolver, marker attribute), `test_i18n_coverage.py`, all privacy tests, the grep tests for `csrf_exempt`, `|safe`/`mark_safe`, raw SQL and `innerHTML` |
| Security requirements | Each package lists the `SR-###` ids from `project/security/security-requirements.md` (SECREQ-001) that it must satisfy and test. **Baseline for every package:** SR-020 (no fixed password), SR-040 (CSRF on every POST, no `csrf_exempt`), SR-044 (no state change on GET), SR-070 (deny by default stays green), SR-112 (privacy markers, public packages), SR-130 (ORM only), SR-131 (autoescape), SR-134 (no shell, eval, pickle), SR-155 (`ruff --select S`). Full matrix in section 9 |
| Definition of done (all) | `ruff check . && ruff format --check .`, `mypy src`, `pytest tests/unit tests/integration` all pass; ACs **and listed SR ids** have tests; hand-off note `project/handoffs/<TASK-id>.md`; code-reviewer APPROVE. Run tests with the pinned Python 3.12 (`uv run`), never the host's 3.13 (ops review issue 14) |

## 1. Code layout and owners

```
pyproject.toml uv.lock .python-version manage.py .gitattributes  WP-001
Dockerfile compose.yaml .dockerignore .env.example Makefile   WP-001 stub -> WP-004
docker/  .github/workflows/ci.yml  scripts/ (devctl.py, CI checks)  WP-004
src/incident_reporting/
  __init__.py __main__.py bootstrap.py                         WP-001
  config/ env.py settings.py urls.py wsgi.py                   WP-001   (database.py: stub -> WP-002)
  core/   shell, components, middleware (incl. body size),     WP-001   (models.py+migrations: WP-002;
          limits.py, converters, logging, views,                          throttle.py: stub -> WP-003;
          formats, locale, static (css, enhance.js,                       static/core/js/location-picker.js: WP-006)
          map-base.js, vendor/leaflet-1.9.4),
          management/commands/show_demo_credentials.py
  geo/    rounding, service area, data/, tools/                WP-003
  staff/  models.py, migrations/0001, decorators.py            WP-001   (migrations/0002_append_only_trigger.py: WP-002)
          middleware.py, views_auth.py, forms_auth.py,         WP-010
          services/auth.py, sign_in.html, session warning
          views_accounts.py, forms_accounts.py,                WP-011
          services/accounts.py, errors.py, account templates
  catalog/ models.py, migrations/                              WP-002
          selectors.py                                         WP-003
          views_admin.py, views_settings.py, forms.py,         WP-019 (SHOULD)
          services.py, templates
  reports/ models.py, migrations/, domain/enums.py             WP-002
          domain/{rules,lifecycle,references}.py, errors.py,   WP-003
          signals.py, services/events.py, selectors/public.py,
          locale/
          services/submission.py                               WP-007
          services/moderation.py, selectors/staff.py           WP-012
          services/{editing,status}.py                         WP-013
          services/retention.py                                WP-014
          services/contact.py                                  WP-016 (SHOULD)
          selectors/staff_search.py                            WP-017 (SHOULD)
          services/teamwork.py                                 WP-018 (SHOULD)
          selectors/{nearby,export,counts}.py                  WP-020 (COULD)
  photos/ models.py, migrations/                               WP-002
          processing.py storage.py services.py selectors.py    WP-005
          errors.py views.py, upload.py (stub from WP-001)
  wizard/ draft.py views_start.py views_where.py forms_where   WP-006
          views_details.py views_review.py forms_details       WP-007
  pages/  home, about, privacy, lookup                         WP-008
  browse/ list, report page, map-points API, maps JS           WP-009
  moderation/ views_queue/detail/review, forms_review          WP-012
          views_edit/status, forms_edit/status                 WP-013
          views_search                                         WP-017 (SHOULD)
          views_teamwork, forms_teamwork                       WP-018 (SHOULD)
          views_export, templatetags/counts                    WP-020 (COULD)
  retention/ models.py, migrations/                            WP-002
          services.py housekeeping.py views.py commands        WP-014
  notifications/ apps.py (stub), urls.py                       WP-001 -> WP-016 (SHOULD)
  demo/   seed_demo, dataset.py, images.py                     WP-001 stub -> WP-015
tests/conftest.py, tests/integration/test_*_contract|deny|i18n WP-001
tests/factories.py                                             WP-002
tests/support/privacy.py                                       WP-003
tests/support/images.py                                        WP-005
tests/{unit,integration}/<app>/...                             the package that owns the code
tests/e2e/ tests/perf/                                         qa-tester (step 6)
```

Every app's `urls.py` and `apps.py` is created by WP-001 from contract section 2 and is **not** edited later (`notifications/apps.py` is the one exception, section 6).

## 2. Summary

| WP | Title | Priority | Owner | Depends on | Stories (MUST in bold) | Size |
|---|---|---|---|---|---|---|
| WP-001 | Project skeleton, shell layout, i18n and test harness | MUST | software-developer | - | **001, 002, 017, 035 (AC7-8)**, REQ-029 | L |
| WP-002 | Data model, migrations and reference data | MUST | database-engineer | WP-001 | foundation; **004** (seed), **025** (storage) | M |
| WP-003 | Domain core: lifecycle, references, geo, events, selectors, throttle | MUST | software-developer | WP-002 | foundation; **005 AC5, 011, 012, 014, 016, 024 AC6, 025** | L |
| WP-004 | Packaging, Compose and CI | MUST | devops-engineer | WP-001 | **035 (AC4)**, REQ-150, REQ-151 | M |
| WP-005 | Photo pipeline and serving | MUST | software-developer | WP-003 | **008, 022** (pipeline and serving) | M |
| WP-006 | Report flow 1: draft, emergency check, 911 guidance, what and where | MUST | software-developer | WP-003 | **003, 004, 005, 006, 017 (AC3)** | M |
| WP-007 | Report flow 2: details, photos, review, submit, confirmation | MUST | software-developer | WP-005, WP-006 | **007, 008, 010, 011, 002 (AC3), 018 (AC3)**; 009 field behind flag | L |
| WP-008 | Home, About, Privacy and Lookup | MUST | software-developer | WP-003 | **002 (AC3), 012, 018, 011 (AC4)** | M |
| WP-009 | Browse: list, map, map-points API, public report page | MUST | software-developer | WP-003, WP-005 | **014, 016** | M |
| WP-010 | Staff sign-in, sessions and timeouts | MUST | software-developer | WP-003 | **019** | M |
| WP-011 | Staff accounts and password change | MUST | software-developer | WP-010 | **031** | M |
| WP-012 | Moderation 1: queue, report detail, history, approve/reject, photo decisions | MUST | software-developer | WP-005, WP-010 | **020, 021, 022, 025** | L |
| WP-013 | Moderation 2: redact and correct, status changes | MUST | software-developer | WP-006, WP-012 | **023, 024** | M |
| WP-014 | Retention and housekeeping worker | MUST | software-developer | WP-005 | **034** | M |
| WP-015 | Demo data seeding and the no-stubs check | MUST | software-developer | WP-007, WP-011, WP-013 | **035 (AC1-3, AC5-6)** | M |
| WP-016 | Email updates (local mailbox) | SHOULD, optional | software-developer | WP-007, WP-013 | 009 + 013 (coupled) | M |
| WP-017 | Public filters and staff search | SHOULD, optional | software-developer | WP-009, WP-012 | 015, 029 | M |
| WP-018 | Teamwork and lifecycle extras | SHOULD, optional | software-developer | WP-013 | 026, 027, 028, 030 | M |
| WP-019 | Admin: categories, texts, retention period | SHOULD, optional | software-developer | WP-011, WP-014 | 032, 033 | M |
| WP-020 | Could-haves: nearby reports, CSV export, dashboard counts | COULD, optional | software-developer | WP-007, WP-012 | 037, 038, 039 | M |

Size: M is about 400-800 changed lines including tests. L is about 800-1,200 lines, mostly mechanical (templates, stubs, CSS).

## 3. Dependency graph and waves

```mermaid
flowchart LR
  WP001[WP-001 skeleton] --> WP002[WP-002 data model]
  WP001 --> WP004[WP-004 packaging]
  WP002 --> WP003[WP-003 domain core]
  WP003 --> WP005[WP-005 photos]
  WP003 --> WP006[WP-006 flow 1]
  WP003 --> WP008[WP-008 pages + lookup]
  WP003 --> WP010[WP-010 sign-in]
  WP005 --> WP007[WP-007 flow 2]
  WP006 --> WP007
  WP005 --> WP009[WP-009 browse]
  WP010 --> WP011[WP-011 accounts]
  WP005 --> WP012[WP-012 moderation 1]
  WP010 --> WP012
  WP005 --> WP014[WP-014 retention]
  WP012 --> WP013[WP-013 moderation 2]
  WP006 --> WP013
  WP007 --> WP015[WP-015 demo seed]
  WP011 --> WP015
  WP013 --> WP015
```

Caption: the MUST packages and their dependencies. Arrows point from a prerequisite to the package that needs it.

| Wave | Packages that can run in parallel (no shared files) | Notes |
|---|---|---|
| 0 | WP-001 | Everything depends on it |
| 1 | WP-002, WP-004 | Database-engineer and devops-engineer in parallel |
| 2 | WP-003 | |
| 3 | WP-005, WP-006, WP-008, WP-010 | 4 developers in parallel |
| 4 | WP-007, WP-009, WP-011, WP-012, WP-014 | 5 in parallel |
| 5 | WP-013 | |
| 6 | WP-015 | Final MUST package |
| after deps | WP-016 (after 007, 013), WP-017 (after 009, 012), WP-018 (after 013), WP-019 (after 011, 014), WP-020 (after 007, 012) | Optional. WP-017 and WP-018 both touch moderation templates only through their own files, so they may run in parallel |

Critical path: WP-001, WP-002, WP-003, WP-010 (or WP-005), WP-012, WP-013, WP-015 = 7 sequential runs.

## 4. Package details

### WP-001 - Project skeleton, shell layout, i18n and test harness (MUST, L)

- **Owner:** software-developer. Reviews: devops-engineer (Docker stub), database-engineer (`staff` migration).
- **Depends on:** none.
- **Covers:** STORY-001 AC1-AC4 (banner in every shell, `tel:911`, sticky, no dismiss); STORY-002 AC1, AC2, AC4 (independence notice, wordmark only, shell texts); STORY-017 AC1, AC2, AC5 (detection, switch, English fallback with logged gaps); **REQ-029 / STORY-035 AC7-AC8** (`footer.demo` in the public, staff and error shells, driven by `DEMO_MODE`); REQ-104 (320 px shell); REQ-110 (deny by default from day one); REQ-115 (CSRF, headers, no traces); REQ-117 (env validation, placeholder refusal); REQ-142, REQ-143; REQ-156 (JSON logs with scrubbing).
- **Builds:** Django project (settings built from `config/env.py`, which acts as the app factory); every app package with `apps.py`, `urls.py` (full route table, contract section 2) and stub view modules; `StaffUser` and `StaffAccountEvent` models with migration `0001` (required by `AUTH_USER_MODEL`); `staff_required` / `admin_required`; `core` middleware (security headers and CSP, request id, per-route `no-store` and `Referrer-Policy`, English on `/staff/*`); JSON logging with `PiiScrubFilter`; health views; error handlers (400/403/404/500, CSRF failure) with a context-aware 500; `core.stubs` (`stub_view`, `is_stub`) and the 501 page; context processors (`demo_mode`, site texts through `catalog.selectors`, map config, staff nav that hides stub links); shell templates and the shared components (EmergencyBanner, SkipLink, SiteHeader, LanguageSwitch, IndependenceNotice, SiteFooter with DemoLabel, Button, form fields, RadioGroup, HintBlock, ErrorSummary, Alert, StatusChip, Disclaimer, OfficialChannelBox, HistoryList, Pagination, DataTable, ConfirmPage); tokens and component CSS (ui-spec sections 2-3); `enhance.js` (counters, copy button, disable on submit) and `map-base.js`; vendored Leaflet 1.9.4 with licence and SHA-256; `en`/`es` format modules; `check_translations` command; Docker, compose, Makefile and `.env.example` stubs; the test harness.
- **Files owned:** `pyproject.toml`, `uv.lock`, `.python-version`, `manage.py`, `.gitignore` (append `.env`, `data/`, `*.sqlite3`); `pkg/__init__.py`, `pkg/__main__.py`; `pkg/config/{__init__,env,settings,urls,wsgi}.py`; `pkg/core/**` except `core/models.py`, `core/migrations/**`, `core/throttle.py` (after the stub) and `core/static/core/js/location-picker.js`; for each app in {staff, catalog, reports, photos, wizard, pages, browse, moderation, retention, notifications, demo}: `__init__.py`, `apps.py`, `urls.py`; `pkg/staff/{models.py, migrations/0001_initial.py, decorators.py}`; all stubs in section 6.1; `tests/__init__.py`, `tests/conftest.py`, `tests/unit/core/**`, `tests/integration/core/**`, `tests/integration/test_routes_contract.py`, `tests/integration/test_staff_routes_deny_by_default.py`, `tests/integration/test_i18n_coverage.py`.
- **Tests expected:** env parsing (missing secret, placeholder secret, bad ints fail fast); the shell on a public page, a staff page, 404 and 500: the 911 region is the first element, `tel:911` link, no dismiss control, independence notice, `footer.demo` present with `DEMO_MODE=true` and absent with `false`, Spanish text with `lang="es"`; language detection from `Accept-Language`, the cookie, and `set_language` with an unsafe `next` refused; security headers and CSP on a sample page; `/healthz`, `/readyz`; log scrubbing removes emails and listed keys; the route contract test; deny-by-default for every `/staff/` route; i18n coverage; `check_translations --strict`.
- **Review additions (2026-12-08):** `.gitattributes` with `* text=auto` and `*.sh text eol=lf` (ops issue 3); `bootstrap.py` (secret and demo-password generation into `DATA_DIR`, 0600, no Django import) and the env fallback to `DATA_DIR/.secrets.env` in `config/env.py`; start-up guards (placeholder, short or equal secrets without echoing them; `DEBUG` outside tests; `DEMO_MODE=false` without `COOKIE_SECURE`; active `seed_demo` accounts with `DEMO_MODE=false`; `ALLOWED_HOSTS='*'`); `show_demo_credentials` command; `core/limits.py` and `BodySizeLimitMiddleware` **first** in `MIDDLEWARE` (413 before reading, 411 without `Content-Length`); upload settings (`FILE_UPLOAD_HANDLERS` pointing at the `photos/upload.py` stub, memory sizes, file and field counts); URL converters (contract section 1); `STAFF_AREA_ENABLED` (404 on `/staff/*`); full header set (contract section 14); handler-level logging with the extended scrub list, URL names instead of paths, scrubbed exceptions; `StaffUser` **without** the lockout columns, with `CHECK (email = lower(email))` and plain `UNIQUE (email)` in `0001`; decorator marker attribute; resolver-based deny-by-default test; `ATOMIC_REQUESTS=False`; `run_worker` stub that loops and touches the heartbeat; `tel:911` and "911" as template constants.
- **Security requirements:** baseline + SR-010, SR-011, SR-012, SR-013, SR-014, SR-015, SR-021 (bootstrap and env fallback), SR-024 (start-up guard), SR-030 to SR-035, SR-040 to SR-043, SR-050, SR-051, SR-060 (hasher settings), SR-070, SR-071, SR-074, SR-090, SR-092, SR-097, SR-120 to SR-123, SR-132 (`enhance.js`, `map-base.js`), SR-135, SR-137 (constants), SR-144 (flag), SR-145, SR-150, SR-152, SR-153 (vendored Leaflet licence and SHA-256).
- **Additional files owned:** `.gitattributes`; `pkg/bootstrap.py`; `pkg/core/limits.py`; `pkg/core/converters.py`; `pkg/core/management/commands/show_demo_credentials.py`; stub `pkg/photos/upload.py` (passes to WP-005).
- **Split line (recommended now, the review additions make it L+):** A = config and env with secrets fallback, bootstrap, start-up guards, app stubs, staff model, decorators, all middleware (body size, headers, CSP), converters, logging, health, credentials command, harness, Docker stub. B (after A) = shell templates, components, CSS, JS, Leaflet, i18n wiring, formats, shell tests.

### WP-002 - Data model, migrations and reference data (MUST, M)

- **Owner:** database-engineer.
- **Depends on:** WP-001.
- **Covers:** every table in data-model.md except `staff_users` and `staff_account_events`; STORY-004 AC1/AC4 data (12 seeded categories, EN/ES, "Other" last, no emergency category); default site texts EN/ES (ui-spec 6.1) and `app_settings` (retention 12); REQ-118 (append-only enforcement decision); REQ-144 (per-language rows); ADR-003 PRAGMAs.
- **Files owned:** `pkg/config/database.py` (after the stub); `pkg/core/models.py`, `pkg/core/migrations/**` (throttle counters); `pkg/catalog/models.py`, `pkg/catalog/migrations/**` (including the data migration); `pkg/reports/models.py`, `pkg/reports/domain/__init__.py`, `pkg/reports/domain/enums.py`, `pkg/reports/migrations/**`; `pkg/photos/models.py`, `pkg/photos/migrations/**`; `pkg/retention/models.py`, `pkg/retention/migrations/**`; **`pkg/staff/migrations/0002_append_only_trigger.py`** (DBREV correction 1; WP-002 only reviews `0001`); `tests/factories.py` (incl. `ensure_reference_data()`); `tests/integration/db/**`.
- **Builds (revised 2026-12-08):** data-model.md revision 2 exactly: every constraint C1-C9, `Length` CHECKs, global coordinate ranges, `JSONField` details, `trigger_kind` rename, explicit `db_index` per FK, `idx_` names, the partial indexes (`idx_reports__submitted_at_unanonymised`, `idx_retention_runs__one_running`, the `is_fallback` unique), the three append-only triggers, all inside each app's `0001` except the triggers; `config/database.py` with `init_command`, `timeout`, `transaction_mode`, `ATOMIC_REQUESTS=False`; the reference-data migration with historical models, `get_or_create` by natural key, a reverse function and the constant 12; enums including the new `ThrottleScope` and `AccountEventType` codes.
- **Tests expected:** each CHECK and UNIQUE constraint (status-dependent reasons, duplicate link only with a DUPLICATE reason, coordinate pairs, published needs a public point and `published_at`, **anonymised means no `lat`/`lng`/email/`location_text`**, lengths incl. exact ones, `position` 1-3, singleton settings, one fallback category, one RUNNING retention run); FK `ON DELETE` behaviour; **PRAGMAs on a fresh web, worker and management-command connection**; the SQLite version is at least 3.35; seed data counts, ordering and idempotence (a re-run keeps an admin's edit); triggers block UPDATE on all three tables and allow the cascade DELETE; `migrate` to zero and back; **redaction residue test** (write a marker, redact, checkpoint with a second reader open, byte-search `db.sqlite3` and `-wal`: absent) (DBREV correction 3).
- **Removed from scope:** the PostgreSQL CI job (COULD after WP-004, devops-owned `ci.yml`; DBREV correction 2).
- **Security requirements:** baseline + SR-140 (`secure_delete` everywhere, residue test), SR-142 (triggers).
- **Size:** M+ (DBREV section 6). Keep as one package: splitting would put two writers on the same migrations.

### WP-003 - Domain core (MUST, L)

- **Owner:** software-developer.
- **Depends on:** WP-002.
- **Covers:** REQ-116 (references), REQ-123 (rounding), STORY-005 AC5 and STORY-023 AC4 (service area), STORY-024 AC6 (transition table), STORY-011 AC1/AC4/AC5 (throttle mechanism, no IP stored), STORY-025 (event recording), REQ-121 (public selectors are the privacy firewall), STORY-004 AC1/AC5 (active categories), STORY-001/002 configurable texts with fallback, STORY-016 AC3/AC7 and STORY-012 AC2-AC3, AC6 read side, public labels EN/ES (contract 8.2).
- **Files owned:** `pkg/reports/domain/{rules,lifecycle,references}.py`; `pkg/reports/{errors,signals}.py`; `pkg/reports/services/{__init__,events}.py`; `pkg/reports/selectors/public.py`; `pkg/reports/locale/**`; `pkg/geo/**` (including `data/miami_dade.geojson`, `data/SOURCE.md`, `tools/build_boundary.py`); `pkg/catalog/selectors.py` (after the stub); `pkg/core/throttle.py` (after the stub); `tests/support/{__init__,privacy}.py`; `tests/unit/reports/**`, `tests/unit/geo/**`; `tests/integration/reports/test_events.py`, `tests/integration/reports/test_public_selectors.py`, `tests/integration/catalog/**`, `tests/integration/core/test_throttle.py`, `tests/integration/privacy/test_public_selectors_privacy.py`.
- **Tests expected:** every allowed and a sample of disallowed transitions; `allowed_next`; labels including the official-channel closure wording and no "referred/forwarded/sent"; reference alphabet, length, non-sequential, normalisation (lower case, spaces, dashes, invalid symbols); rounding of known points within 75 m and stable; service area: Downtown Miami and Homestead inside, Fort Lauderdale, Key Largo and Naples outside; throttle limits per scope and window, the HMAC key used, no raw IP in the table; `site_text` fallback chain never empty for safety keys; public selectors with `make_private_report()` never return the email, exact point, notes, staff data, hidden photos or the reference; lookup states (awaiting, rejected with reason, published with history, deleted = None).
- **Review additions (2026-12-08):** `core.throttle` with all eight scopes and key compositions of ADR-008 (`subject` for the sign-in scopes, `amount` for uploads), `network_of()` with `TRUSTED_PROXY_HOPS`, `is_locked`/`lock`/`reset`, ORM-only counting (`F()` update, create, one retry); `Expected` dataclass; `record_event` key allow-list; `REDACTED_PLACEHOLDER` and `DRAFT_MAX_AGE` in `rules.py`; `catalog.selectors.retention_months()` effective-value rule; the privacy harness seeds the SR-112 markers (reference in both formats, staff name and email, submission token, hidden photo `public_id` and storage hex, integer report id, masked email, distinctive SUBMITTED and REJECTED descriptions).
- **Tests added:** spoofed `X-Forwarded-For` ignored at 0 hops, correct pick at 1; IPv6 grouped by /64; `SIGNIN_ACCT` key differs per email and per network, `SIGNIN_ACCT_ALL` ignores the network; lock active for exactly `LOCKOUT_MINUTES`; concurrent first hits produce one row with the right count; no raw IP or email in the table; `record_event` refuses an unknown `details` key.
- **Security requirements:** baseline + SR-016, SR-062 (scope and key), SR-080 (mechanism), SR-081, SR-112 (harness).
- **Split line if needed:** A = `reports` domain, errors, signals, events, public selectors, privacy harness. B = `geo`, throttle, catalog selectors.

### WP-004 - Packaging, Compose and CI (MUST, M)

- **Owner:** devops-engineer.
- **Depends on:** WP-001 (runs in parallel with WP-002).
- **Covers:** REQ-150 (one command, within 5 minutes), STORY-035 AC4 (`make reset`), REQ-117 (`.env.example` placeholders only), REQ-156 (no access log), REQ-151 (licence list in the image labels or `THIRD_PARTY.md`), ADR-004.
- **Files owned:** `Dockerfile`, `compose.yaml`, `.dockerignore`, `.env.example`, `Makefile` (all after the stubs); `docker/entrypoint-web.sh`, `docker/entrypoint-worker.sh`; `.github/workflows/ci.yml`; `THIRD_PARTY.md`.
- **Must provide:** multi-stage image (builder: `uv sync --frozen`, `compilemessages` with gettext, `collectstatic`; runtime: `python:3.12-slim`, non-root, read-only root filesystem except `/data` and `/tmp`, `HEALTHCHECK /healthz`); services `web`, `worker` (waits for web healthy), `mailpit` under profile `email`; volume `appdata`; ports on `127.0.0.1`; web entrypoint `migrate`, `check_translations`, `seed_demo --if-empty` when `DEMO_MODE=true`, gunicorn 3x4, timeout 120, no access log; Makefile `up`, `down`, `reset`, `logs`, `lint`, `format`, `typecheck`, `test`, `test-e2e`, `audit`, `retention`, `seed-perf`, `smoke`; CI with least-privilege permissions, pinned actions, lint, typecheck, tests, image build, `pip-audit`, a secret scan.
- **Tests expected:** CI workflow valid; `make smoke` (bring the stack up, wait for `/readyz`, fetch `/` and check it contains the 911 banner and the demo label, bring it down); image runs as non-root; `.env.example` has every contract section 11 variable and no real secret.
- **Review additions (2026-12-08; DEVOPS-001 issues 1-14 and SEC-008/015):**
  - **One command without `.env`:** `docker compose up --build` works on a fresh clone (`env_file` with `required: false`, Compose >= 2.24); the web entrypoint runs `python -m incident_reporting.bootstrap` first. `devctl init` only copies `.env.example`; it never generates secrets on the host (PM decision b). `devctl credentials` / `make credentials` = `docker compose exec web python -m incident_reporting show_demo_credentials`.
  - `scripts/devctl.py` (stdlib) with `init up down reset logs credentials retention seed-perf smoke ci`; Makefile is a thin wrapper; docs list the raw `docker compose` commands for Windows (issue 2).
  - Runtime: uid 10001 for web and worker, `/data/media` created and owned by 10001 in the image (issue 5), `read_only: true`, tmpfs `/tmp` 64 MiB, `--worker-tmp-dir /dev/shm`, `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUNBUFFERED=1` (issue 4); `cap_drop: [ALL]`, `no-new-privileges`, `mem_limit` web 2 GiB / worker 512 MiB, `pids_limit`, `init: true` (SR-143).
  - Healthchecks with Python `urllib`: image on `/healthz`, compose web on `/readyz` (`interval 10s, timeout 5s, retries 5, start_period 60s`); **worker healthcheck on `/tmp/worker.heartbeat` age < 2 x `HOUSEKEEPING_INTERVAL_SECONDS`** (issues 7, 8); worker `depends_on: web: service_healthy`, `stop_grace_period: 30s`, no web entrypoint (issue 9); one worker replica, named volume read-write in both, only web migrates (issue 6).
  - Mailpit: pinned tag, `MP_DISABLE_VERSION_CHECK=1` (verify the name for the pinned version), `MP_MAX_MESSAGES=500`, UI on `127.0.0.1:8025`, SMTP not published, no volume, no `depends_on` from web (issue 10).
  - Ports `${WEB_BIND:-127.0.0.1}:${WEB_PORT:-8000}:8000`; LAN override file sets `WEB_BIND=0.0.0.0`, `STAFF_AREA_ENABLED=false`, `ALLOWED_HOSTS`, `SITE_BASE_URL`, with the runbook warning (issue 11, SEC-007).
  - Fixed project name `incident-reporting`; `smoke` uses `-p incident-smoke` and a free port and removes only its own project; `reset` asks for confirmation unless `--yes` (issue 12). Log rotation `10m` x 3 (issue 13). Gunicorn `--log-level warning`, error log through the app's JSON handler, no access log, header limits (SR-124).
  - Local CI script (`devctl ci`, DEVOPS-001 section 5): Python version check against `.python-version` (issue 14), lint, types, tests, `check_translations --strict`, offline-asset check, `.env.example` check (no password lines, every variable present), secret scan (`gitleaks` binary when present, stdlib regex scan otherwise), image build and non-root check, smoke with log capture (no generated password in `docker compose logs`, SR-022), `docker inspect` hardening check, `pip-audit`, licence list into `THIRD_PARTY.md` failing on GPL/AGPL. Missing Docker gives a loud `SKIPPED (no docker)` and a non-zero exit, never a silent pass. `ci.yml` is a thin wrapper, `permissions: contents: read`, actions pinned by SHA.
  - The smoke test records how the client address appears inside Docker (SEC-005); the QA perf and e2e configuration raise the throttle limits through env (SR-083).
- **Additional files owned:** `scripts/devctl.py`, `scripts/check_offline_assets.py`, `scripts/check_env_example.py`, `scripts/scan_secrets.py`, `scripts/licence_report.py`; `compose.lan.yaml` (LAN override).
- **Security requirements:** baseline + SR-014, SR-020 (scan and grep), SR-021 (entrypoint order, volume file modes), SR-022, SR-083, SR-120 (gunicorn logger), SR-124, SR-143, SR-144, SR-150, SR-151, SR-153, SR-154, SR-156.

### WP-005 - Photo pipeline and serving (MUST, M)

- **Owner:** software-developer.
- **Depends on:** WP-003.
- **Covers:** STORY-008 AC3 (type by content, size), AC4 (no metadata), AC5 (not served before approval); STORY-022 AC2, AC3 (hidden never served, immediate), AC5 (served photo without metadata); STORY-016 AC1 (approved photo URLs); REQ-114, REQ-124; ADR-007.
- **Files owned:** `pkg/photos/{processing,storage,services,selectors,errors}.py`; `pkg/photos/views.py` (after the stub); `tests/support/images.py`; `tests/unit/photos/**`; `tests/integration/photos/**`; `tests/integration/privacy/test_photo_privacy.py`.
- **Tests expected:** GPS/EXIF/XMP sample in, no metadata out (full and thumbnail); renamed PDF refused; 10 MiB + 1 byte refused; decompression bomb refused; PNG with alpha and an animated WebP handled; staged files move to final storage only on commit; public URL returns 404 for PENDING, HIDDEN, unpublished report, anonymised report, and 200 for APPROVED on a published report; staff URL needs a session; `delete_for_report` removes rows and files; `purge_staging` and `sweep_orphans`.
- **Review additions (2026-12-08; SEC-001, SEC-002, SEC-006):** `photos/upload.py` `CappedUploadHandler` (StopUpload past 32 MiB, `SkipFile` per file over 10 MiB with the name reported; nothing written to disk); `BoundedSemaphore(PHOTO_CONCURRENCY)` around decode and encode; pixel check after `open()` and before `load()` plus `Image.MAX_IMAGE_PIXELS`; JPEG `draft()`; frame 0 of multi-frame images; output without `exif`, `icc_profile`, `xmp`, `comment`, `pnginfo`; staging quota (`StagingFull`, 503); `is_valid_token` and path-containment assert in `photos.storage`; files mode 0640; permission check before conditional-GET handling; identical 404; `Cross-Origin-Resource-Policy: same-origin`.
- **Tests added:** 11 MiB file skipped with its name while other fields and files are kept; no file in `/tmp` or `FILE_UPLOAD_TEMP_DIR` during a request; the third concurrent decode waits; decompression-bomb PNG refused quickly with low memory; truncated JPEG refused; animated WebP and MPO give one still JPEG; polyglot, SVG, GIF, HEIC, TIFF, BMP refused; byte search for `Exif\0\0`, XMP, Photoshop, `ICC_PROFILE` and sample markers in full and thumbnail (samples with GPS EXIF, IPTC, XMP, ICC, COM; PNG eXIf, iTXt, tEXt; WebP EXIF and XMP chunks); `../x`, `..%2Fx`, absolute and upper-case tokens touch no file; hide-after-publish gives 404 also with `If-None-Match`/`If-Modified-Since`; staging quota 503 with a small quota.
- **Security requirements:** baseline + SR-033 (photo cache headers), SR-036, SR-091, SR-094 (photo semaphore), SR-095, SR-096 (storage side), SR-100 to SR-104, SR-106, SR-110, SR-111.

### WP-006 - Report flow 1: draft, emergency check, 911 guidance, what and where (MUST, M)

- **Owner:** software-developer.
- **Depends on:** WP-003.
- **Covers:** STORY-003 AC1-AC5; STORY-004 AC1-AC5; STORY-005 AC1-AC6; STORY-006 AC1-AC5; STORY-017 AC3 (switch mid-flow keeps input) and AC4 for these pages; STORY-001 on PUB-03 (`g911.button`); REQ-102, REQ-103, REQ-155.
- **Files owned:** `pkg/wizard/{draft,views_start,views_where,forms_where}.py` (view modules after the stubs); `pkg/wizard/templates/wizard/{check,call_911,where,cancel,_progress}.html`; `pkg/wizard/static/wizard/wizard.css`; `pkg/core/static/core/js/location-picker.js`; `pkg/wizard/locale/**` (first edit, section 6.3); `tests/unit/wizard/**`; `tests/integration/wizard/{test_check,test_where,test_language_switch_in_flow,test_cancel}.py`.
- **Tests expected:** deep link to `/report/where` without the check redirects with `check.redirect`; Yes and Not sure show 911 guidance and never open the form; the check is asked again after `/report/check`; category required, inactive category refused, hint shown for the selected category without JS; point outside the county refused with `where.outside`; text-only location 5-300; Back and language switch keep entered values without validating; cancel with content asks first. The map is checked manually and in e2e (QA).
- **Review additions (2026-12-08):** `wizard.draft.load()` discards drafts older than 24 h from `created_at` (frozen-clock test: 23h59 kept, 24h01 discarded, despite session saves in between); draft creation counts against `DRAFT` (61st new draft in an hour from one network gets 429 `review.limit`, nothing created); `wizard.draft.owned_token()` (format and membership) for WP-007's callers; a CSRF failure on a wizard step keeps the draft.
- **Security requirements:** baseline + SR-043, SR-056, SR-080 (`DRAFT`), SR-096 (`owned_token`), SR-132 (`location-picker.js`).

### WP-007 - Report flow 2: details, photos, review, submit, confirmation (MUST, L)

- **Owner:** software-developer.
- **Depends on:** WP-005, WP-006.
- **Covers:** STORY-007 AC1-AC6; STORY-008 AC1, AC2, AC6 (input, thumbnails, limit, hint) with the AC3 messages; STORY-010 AC1-AC6; STORY-011 AC1-AC3, AC5; STORY-002 AC3 (confirmation official-channel text); STORY-018 AC3 (privacy link opens in a new tab, labelled "(opens in a new tab)", so input is never lost); REQ-132 (XHR progress); STORY-009 AC1-AC3 plumbing **behind `FEATURE_EMAIL_UPDATES` (default false)**, which is activated only by WP-016.
- **Files owned:** `pkg/reports/services/submission.py`; `pkg/wizard/{views_details,views_review}.py` (after the stubs), `pkg/wizard/forms_details.py`; `pkg/wizard/templates/wizard/{details,review,done}.html`; slot `pkg/wizard/templates/wizard/_nearby.html` (empty, passes to WP-020); `pkg/wizard/static/wizard/{photo-input,submit-guard}.js`; `pkg/wizard/locale/**` (second edit, section 6.3); `tests/integration/reports/test_submission_service.py`; `tests/integration/wizard/{test_details,test_review_submit,test_abuse,test_draft_thumbnail}.py`; `tests/integration/privacy/test_report_record_no_ip.py`.
- **Tests expected:** description limits and future date; photos staged, removed, 4th refused, invalid file named in the error while other files and fields are kept; review shows every field with Change links; submit creates exactly one SUBMITTED report with a SUBMITTED event, a public point when a map point exists, and photos moved; double submit returns the same reference; references of two reports differ; the 6th submit within an hour gets 429 and the draft is kept; honeypot and too-fast submits create nothing and show a confirmation; simulated DB failure gives 503 `review.fail` with the draft kept; confirmation refresh does not resubmit; the stored report has no IP or user agent; with the email flag off, no email field is rendered or stored; the five-screen happy path (check, where, details, review, done).
- **Review additions (2026-12-08):** step 3 order of checks per contract 4.3 (skipped files reported, `UPLOAD` throttle with `amount` = files before any decode, 3-photo cap, staging quota 503); `remove_photo` and the draft thumbnail use `owned_token()` only; `photo-input.js` reads the CSRF token from the DOM.
- **Tests added:** the 31st photo file in an hour gets 429 `details.photos.limit` with the draft and staged photos kept and no decode called; a declared 33 MiB body gets 413 and the view is not called (with WP-001's middleware); 11 files get 400; a token from another session, `../x` and upper-case hex give 404 or are ignored with no file touched.
- **Security requirements:** baseline + SR-041 (JS token from the DOM), SR-080 (`SUBMIT`, `UPLOAD`), SR-082, SR-093, SR-095, SR-096 (membership), SR-115.
- **Split line if needed:** A = details step + photo input + draft thumbnail. B = submission service + review + submit + confirmation.

### WP-008 - Home, About, Privacy and Lookup (MUST, M)

- **Owner:** software-developer.
- **Depends on:** WP-003.
- **Covers:** STORY-002 AC3 (home official-channel box), STORY-003 entry point ("Report an issue"); STORY-018 AC1, AC2, AC4 (privacy content with the retention value from settings, the session cookie note; About with independence, official channel, hours and the last-verified date or "Not yet verified", UQ-08 contact text); STORY-012 AC1-AC7; STORY-011 AC4; STORY-017 AC4 for these pages.
- **Files owned:** `pkg/pages/{views,views_lookup}.py` (after the stubs), `pkg/pages/forms.py`; `pkg/pages/templates/pages/{home,about,privacy,lookup}.html`; `pkg/pages/locale/**`; `tests/integration/pages/**`; `tests/integration/privacy/test_lookup_privacy.py`.
- **Tests expected:** home shows the official-channel text; About shows the site texts and the verification date; privacy shows the current retention months; lookup states (awaiting without photos or location, rejected with the reason label and the 911 line for EMERGENCY, published with history and the disclaimer for Open and Being followed up, not found, malformed, lower case and dashes accepted); the 21st lookup in 10 minutes gets 429; no reference in any URL; `no-referrer` and `no-store` headers.
- **Review additions (2026-12-08):** the privacy page names OpenStreetMap as receiving the visitor's network address and the map area viewed (SEC-012; wording via the BA's STORY-018 change); the retention value comes from `catalog.selectors.retention_months()`.
- **Security requirements:** baseline + SR-080 (`LOOKUP`), SR-112 (lookup privacy test).

### WP-009 - Browse: list, map, map-points API, public report page (MUST, M)

- **Owner:** software-developer.
- **Depends on:** WP-003, WP-005.
- **Covers:** STORY-014 AC1-AC6; STORY-016 AC1-AC7; REQ-121, REQ-123, REQ-133 (cap `MAP_MARKER_CAP`, `browse.map.capped`), REQ-153 (attribution, tile URL from config).
- **Files owned:** `pkg/browse/{views,api}.py` (after the stubs); `pkg/browse/templates/browse/{list,report}.html`; slot `pkg/browse/templates/browse/_filters.html` (empty, passes to WP-017); `pkg/browse/static/browse/{browse-map,report-map}.js`, `pkg/browse/static/browse/browse.css`; `pkg/browse/locale/**`; `tests/integration/browse/**`; `tests/integration/privacy/test_browse_privacy.py`.
- **Tests expected:** list shows only published reports, newest first, 20 per page, 140-character excerpt; the empty state; disclaimer shown once when an Open or Being-followed-up item is listed (and on the empty page); the map-points JSON matches contract section 6 exactly (no extra keys), uses rounded coordinates, caps at the setting and reports `total` and `capped`; the report page shows approved photos with alt text, never hidden ones; duplicate link to the original with its current label; anonymised page shows `report.photos.removed`; SUBMITTED, REJECTED and unknown ids give 404 `report.na`; the official-channel closure label is shown and the page contains none of "referred", "forwarded", "sent to the County".
- **Review additions (2026-12-08):** map-points JSON validated with `additionalProperties: false`; anonymised report pages show no location text; Leaflet popups built from DOM nodes with `textContent` (no `bindPopup(string)`); the attribution comes from env only.
- **Tests added:** stored-XSS payloads (`<img src=x onerror=alert(1)>`, `"><svg onload=alert(1)>`) in description, location text and category names render escaped in the list, report page and map JSON.
- **Security requirements:** baseline + SR-033 (map-points `no-cache`), SR-112, SR-113, SR-132, SR-133.

### WP-010 - Staff sign-in, sessions and timeouts (MUST, M)

- **Owner:** software-developer.
- **Depends on:** WP-003 (throttle).
- **Covers:** STORY-019 AC1-AC7; REQ-112 (generic errors), REQ-113 (lockout, idle, absolute), REQ-105 (session warning with a way to extend); ADR-005.
- **Files owned:** `pkg/staff/views_auth.py` (after the stub), `pkg/staff/forms_auth.py`, `pkg/staff/services/{__init__,auth}.py`, `pkg/staff/middleware.py` (after the stub); `pkg/staff/templates/staff/sign_in.html`, `pkg/staff/templates/staff/_session_warning.html` (after the stub); `pkg/staff/static/staff/session-warning.js`; `tests/integration/staff/{test_sign_in,test_lockout,test_session_timeouts,test_extend}.py`.
- **Lockout design (revised 2026-12-08, R6 option B, ADR-005):** no lockout columns; failures counted in `throttle_counters` per (email, network) for every submitted email; `SIGNIN_LOCK` for 15 min; success resets; cross-network `SIGNIN_ACCT_ALL` alert at 50/24 h with `signin_attack_suspected` and a `SIGNIN_ATTACK_SUSPECTED` account event (no lock). View order: `SIGNIN_IP`, lock check, then the hash inside `BoundedSemaphore(PASSWORD_HASH_CONCURRENCY)`.
- **Tests expected:** sign-in shows name and role; the same message and status for unknown email, wrong password and deactivated account, with the dummy hash (median timing of 20 tries within 25 %); **6 tries each with a real and an unknown email give the same sequence of statuses and messages**; the right password is refused while locked; another (injected) network key can sign in while one network is locked; the hasher is not called when throttled or locked; the cross-network alert writes the event and does not lock; the session key rotates and the old key is invalid; idle 30 min and absolute 12 h (29/31 min, 11h59/12h01; extend at 11h59 does not pass 12 h; extend past 12 h gives 401); deactivation ends the session at the next request; sign-out flushes and deletes the cookie; `next` payloads `//evil.example`, `/\evil.example`, `https://evil.example`, `javascript:alert(1)`, `/staffx` all go to the queue; log capture shows only `staff_id`.
- **Security requirements:** baseline + SR-041 (extend uses the DOM token), SR-052 to SR-055, SR-061 to SR-066, SR-080 (`SIGNIN_IP`), SR-094 (hash semaphore).
- **Story change:** STORY-019 AC3 rewording and new AC8, AC9 (SECREQ-001 section 16) are a CHANGE REQUEST for the business-analyst; build to the ADR-005 behaviour.

### WP-011 - Staff accounts and password change (MUST, M)

- **Owner:** software-developer.
- **Depends on:** WP-010.
- **Covers:** STORY-031 AC1-AC6; REQ-111 (admin only), REQ-112 (validators), REQ-118 (account events).
- **Files owned:** `pkg/staff/views_accounts.py` (after the stub), `pkg/staff/forms_accounts.py`, `pkg/staff/services/accounts.py`, `pkg/staff/errors.py`; `pkg/staff/templates/staff/accounts/{list,form,deactivate_confirm}.html`, `pkg/staff/templates/staff/password.html`; `tests/integration/staff/{test_accounts,test_last_admin,test_password_change,test_admin_only}.py`.
- **Tests expected:** create (the person can sign in; event recorded with the actor); duplicate email (case-insensitive) and weak password refused; deactivate (cannot sign in; open session ends; history keeps the name); last administrator cannot be deactivated or demoted; a moderator gets 403 on every account route; password change with the current password; the old password stops working.
- **Review additions (2026-12-08):** a password change keeps the current session and ends the others (two-client test); unknown account ids give 404; extra POST fields (`role` on the password form, `is_active`) are ignored; emails stored lower-case.
- **Security requirements:** baseline + SR-055, SR-060 (validators, hash prefix `argon2$argon2id$`), SR-072, SR-073.

### WP-012 - Moderation 1: queue, detail, history, approve/reject, photo decisions (MUST, L)

- **Owner:** software-developer.
- **Depends on:** WP-005, WP-010.
- **Covers:** STORY-020 AC1-AC4 (assignee column added by WP-018); STORY-021 AC1-AC6; STORY-022 AC1-AC5 (with WP-005); STORY-025 AC1-AC4; STORY-009 AC4 (masked email on the staff page, when present).
- **Files owned:** `pkg/reports/services/moderation.py`; `pkg/reports/selectors/staff.py` (after the stub; passes on for a sequential edit, section 6.3); `pkg/moderation/{views_queue,views_detail,views_review}.py` (after the stubs), `pkg/moderation/forms_review.py`; `pkg/moderation/templates/moderation/{queue,report_detail,_history,_photos,_decision_panel}.html`; slots (empty) `pkg/moderation/templates/moderation/{_panel_edit,_panel_status,_panel_teamwork,_queue_counts}.html`; `pkg/moderation/static/moderation/moderation.css`; `tests/integration/moderation/{test_queue,test_detail_history,test_approve_reject,test_photo_decisions,test_concurrency}.py`; `tests/integration/reports/test_moderation_service.py`.
- **Tests expected:** queue oldest first with reference, category, date-time, age, photo count; empty state; approve needs a map point and every photo decided; approve publishes with the public point and an event; reject needs a reason; duplicate rejection needs an existing other reference; photo approve and hide, including hiding on a published report (gone from the public URL at once) with an event; concurrent approve and reject: the second gets 409 with the first actor's name and time, and the status is unchanged; history lists every event type in order with actor names (also for a deactivated actor), "Submitted by reporter", and no edit or delete controls; email shown masked; `report_status_changed` sent on commit.
- **Review additions (2026-12-08):** forms carry `expected_status` **and** `expected_changed_at`; services take `Expected` and update `WHERE status AND status_changed_at`; the CHECK `IntegrityError` maps to the "Set a map point" 400.
- **Tests added:** ABA case (status left and came back with a new `status_changed_at`) gets 409; a `photo_id` from another report gives 404 and changes nothing; extra fields (`status`, `actor`) ignored; stored-XSS payloads render escaped on the queue and detail pages.
- **Security requirements:** baseline + SR-072, SR-073, SR-114, SR-133.

### WP-013 - Moderation 2: redact and correct, status changes (MUST, M)

- **Owner:** software-developer.
- **Depends on:** WP-006 (`location-picker.js`), WP-012.
- **Covers:** STORY-023 AC1-AC5; STORY-024 AC1-AC7; STORY-016 AC7 (closure wording end to end).
- **Files owned:** `pkg/reports/services/{editing,status}.py`; `pkg/moderation/{views_edit,views_status}.py` (after the stubs), `pkg/moderation/{forms_edit,forms_status}.py`; `pkg/moderation/templates/moderation/{_panel_edit,_panel_status}.html` (after the slots); `pkg/moderation/static/moderation/staff-location.js`; `tests/integration/moderation/{test_edit,test_status}.py`; `tests/integration/reports/{test_editing_service,test_status_service,test_no_old_text_kept}.py`.
- **Tests expected:** redaction replaces the text, the event says "Description redacted by <name>" with no old text, and after a WAL checkpoint the old text no longer appears in the database file bytes (`secure_delete`); REJECTED reports cannot be edited; category change recorded with old and new codes; set location inside the area updates the public point, outside is refused; status changes APPROVED to IN_PROGRESS, RESOLVED, CLOSED and IN_PROGRESS to RESOLVED, CLOSED; CLOSED without a reason refused; the reasons are exactly BR-05; a duplicate closure needs another published report; public note up to 500 shown in the public history; SUBMITTED to RESOLVED by direct POST gets 409 "This status change is not allowed."
- **Review additions (2026-12-08):** status form with `expected_changed_at`; clearing location text on a report without a map point stores `REDACTED_PLACEHOLDER`; location and location-text edits on an anonymised report give 409 (`ReportLocked`); the residue test redacts, checkpoints and byte-searches with a second reader open; `staff-location.js` uses no `innerHTML`.
- **Security requirements:** baseline + SR-072, SR-073, SR-132, SR-133, SR-140.

### WP-014 - Retention and housekeeping worker (MUST, M)

- **Owner:** software-developer. Review: database-engineer (batching, checkpoint).
- **Depends on:** WP-005.
- **Covers:** STORY-034 AC1-AC6; REQ-125; REQ-122 (counter purge); the ADR-006 expiries (sessions, staging, submission tokens); ADR-013.
- **Files owned:** `pkg/reports/services/retention.py`; `pkg/retention/{services,housekeeping}.py`, `pkg/retention/views.py` (after the stub); `pkg/retention/management/commands/{run_retention,run_worker}.py` (after the stubs); `pkg/retention/templates/retention/{settings,run_confirm}.html`; slots (empty) `pkg/catalog/templates/catalog/{_settings_texts,_settings_period}.html`; `tests/unit/retention/**`; `tests/integration/retention/**`.
- **Tests expected:** with a frozen clock: a published report older than the cutoff loses email, exact point, photos (rows and files) and notes, keeps the public point, text, category, dates and history, and gets the event; old SUBMITTED and REJECTED reports are deleted with events and files; a report 1 day younger than the cutoff is untouched; calendar-month edge cases (31st, leap day); a second run changes nothing; an overlapping run is skipped; a duplicate linked to an anonymised original still links; manual run by an admin shows the counts, and a moderator gets 403; `run_worker --once` runs every housekeeping task and one failing task does not stop the others.
- **Review additions (2026-12-08; DBREV D-05, D-09, C-6, R-1, R-3, R-6; ops issue 8):** each batch selects and acts in **one** IMMEDIATE transaction with the re-checks (delete only `status IN (SUBMITTED, REJECTED) AND submitted_at < cutoff`; anonymise only `anonymised_at IS NULL`); candidate predicate `submitted_at < cutoff AND anonymised_at IS NULL`; **`location_text` set to NULL at anonymisation**; overlap guard with the partial unique index (stale RUNNING > 1 h marked FAILED); hourly `wal_checkpoint(TRUNCATE)` with result check; `count_candidates()` and `preview()`; the run-now confirm page shows the counts; **`run_worker` touches `/tmp/worker.heartbeat`** after each cycle and every 60 s while sleeping (replaces the WP-001 stub).
- **Tests added:** a report approved between select and delete is not deleted (simulated interleave); anonymised rows have no `location_text`; two concurrent `run_retention` calls: one runs, one is skipped; a stale RUNNING row older than 1 h does not block; a busy checkpoint is logged and retried; heartbeat mtime advances; events of anonymised reports contain no personal data (R-2).
- **Security requirements:** baseline + SR-081 (purge), SR-140, SR-141.

### WP-015 - Demo data seeding and the no-stubs check (MUST, M)

- **Owner:** software-developer.
- **Depends on:** WP-007, WP-011, WP-013 (and through them WP-012).
- **Covers:** STORY-035 AC1, AC2, AC3, AC5, AC6; REQ-025, REQ-117. Release gate: no MUST route still returns 501.
- **Files owned:** `pkg/demo/management/commands/seed_demo.py` (after the stub), `pkg/demo/{dataset,images}.py`; `tests/integration/demo/**`; `tests/integration/test_no_stubs_left.py`.
- **Builds (revised 2026-12-08; DBREV S-1, S-4; SEC-008, SEC-013):** 1 administrator and 2 moderators (through `staff.services.accounts`) with emails from env (`example.org`) and **passwords read from `DATA_DIR/demo-credentials.txt`** (generated by `bootstrap.py`; never from env, never printed or logged; the seed logs `staff_id` only); each CREATED event has `details.source = "seed_demo"`. At least 40 fictional reports through the real services (submit, approve or reject, edit, status changes) with an injected clock for every timestamp (no `auto_now`): every category, every status (at least 5 SUBMITTED, 2 REJECTED), EN and ES descriptions, random points inside the polygon or public landmarks (never real addresses), **at least 2 reports dated `cutoff + 10 days`** (about 11 months 20 days, inside the cutoff, so they survive the start-up retention run), a duplicate pair, an official-channel closure; `--include-expired` adds reports older than the cutoff; generated abstract photos (shapes and text "Demo photo", no people, no plates) through `process_image_bytes`; `example.org` reporter emails only when `FEATURE_EMAIL_UPDATES` is on; `--perf N` adds N more published reports inside one outer `atomic()`; deterministic random seed for content only (references and public ids from `secrets`); refuses to run unless `DEMO_MODE=true`.
- **Tests expected:** counts and coverage per AC1; no real-looking names or phone numbers (pattern check) and emails only on reserved example domains; staff accounts created with the generated passwords, which pass REQ-112; no password in captured stdout or logs; seeded photos have no metadata; `--if-empty` is a no-op the second time; **a retention run right after a fresh seed changes nothing**, and after `--include-expired` it anonymises or deletes the expired ones; `--perf 1000` finishes in seconds; `test_no_stubs_left` asserts that no route of a MUST package resolves to a stub view.
- **Also owns the end-to-end log check harness** (SR-125; file `tests/integration/privacy/test_logs_end_to_end.py`): run the privacy fixture through every public and staff flow, including a forced 500, a CSRF failure, a bad `Host`, a 413 and a sign-in failure, capture all logs, assert no SR-112 marker and no test IP appears.
- **Security requirements:** baseline + SR-022 (no password in logs), SR-023, SR-024, SR-105, SR-125.

### WP-016 - Email updates to the local mailbox (SHOULD, optional, M)

- **Owner:** software-developer.
- **Depends on:** WP-007, WP-013. **Coupling:** delivers STORY-009 and STORY-013 together; if it is not built, `FEATURE_EMAIL_UPDATES` stays false and no email is collected.
- **Covers:** STORY-009 AC1-AC4 (activation), STORY-013 AC1-AC6, REQ-127, REQ-152; emails carry `report.disclaimer` and the demo line (ADR-014).
- **Files owned:** `pkg/notifications/**` except `urls.py` (including `apps.py`, receivers, email rendering, `views.py` after the stub, templates, `locale/**`); `pkg/reports/services/contact.py`; sequential edit of `.env.example`: `FEATURE_EMAIL_UPDATES=true`, `COMPOSE_PROFILES=email` (section 6.3); `tests/integration/notifications/**`; `tests/integration/privacy/test_email_privacy.py`.
- **Tests expected (locmem backend):** one confirmation on submit with an email, in the submit language; one email per status change with the label, note and disclaimer; demo line present with `DEMO_MODE`; no internal note, staff name or exact location; unsubscribe GET confirm, POST deletes the email and writes `EMAIL_REMOVED`, no later emails; bad token 404; an SMTP failure logs `notification_failed` without the address and the status change succeeds.
- **Review additions (2026-12-08):** links built only from `SITE_BASE_URL`; the unsubscribe route is logged by URL name, never the token; `.env.example` edit sets `COMPOSE_PROFILES=email` and `FEATURE_EMAIL_UPDATES=true` together; Mailpit's tag is pinned here (DEVOPS-001 issue 10); unsubscribe for an anonymised report shows the normal done page (the email is already NULL).
- **Security requirements:** baseline + SR-013 (absolute URLs), SR-112 (email privacy test).

### WP-017 - Public filters and staff search (SHOULD, optional, M)

- **Owner:** software-developer.
- **Depends on:** WP-009, WP-012.
- **Covers:** STORY-015 AC1-AC4 (including the pre-approved default `status=open`); STORY-029 AC1-AC3.
- **Files owned:** `pkg/browse/templates/browse/_filters.html` (after the slot); sequential edits of `pkg/browse/{views,api}.py` (default status) and `pkg/browse/locale/**` (section 6.3); `pkg/reports/selectors/staff_search.py`; `pkg/moderation/views_search.py` (after the stub); `pkg/moderation/templates/moderation/all_reports.html`; `tests/integration/browse/test_filters.py`; `tests/integration/moderation/test_search.py`.

### WP-018 - Teamwork and lifecycle extras (SHOULD, optional, M)

- **Owner:** software-developer.
- **Depends on:** WP-013.
- **Covers:** STORY-026 AC1-AC4, STORY-027 AC1-AC4, STORY-028 AC1-AC3 (duplicate closure is already in WP-013; this package adds the queue and detail cues and the AC tests), STORY-030 AC1-AC4.
- **Review additions (2026-12-08):** reopen and reverse-rejection take `Expected` and clear `duplicate_of_id` (reverse-rejection also clears `rejection_reason`); internal notes cannot be updated (trigger).
- **Security requirements:** baseline + SR-072, SR-073, SR-112 (notes privacy).
- **Files owned:** `pkg/reports/services/teamwork.py`; `pkg/moderation/views_teamwork.py` (after the stub), `pkg/moderation/forms_teamwork.py`; `pkg/moderation/templates/moderation/_panel_teamwork.html` (after the slot); sequential edits of `pkg/moderation/templates/moderation/queue.html` (assignee column, "Assigned to me") and `pkg/reports/selectors/staff.py` (assignee, notes) (section 6.3); `tests/integration/moderation/test_teamwork.py`; `tests/integration/reports/test_teamwork_service.py`; `tests/integration/privacy/test_notes_privacy.py`.

### WP-019 - Admin: categories, texts, retention period (SHOULD, optional, M)

- **Owner:** software-developer.
- **Depends on:** WP-011, WP-014.
- **Covers:** STORY-032 AC1-AC5; STORY-033 AC1-AC5. If it slips, texts and the period stay changeable without code (data migration values; the period through `RETENTION_MONTHS_DEFAULT`, which is the effective value until an administrator saves one), as STORY-033's note allows.
- **Review additions (2026-12-08):** the retention-period form shows a confirm page with `retention.services.preview(months)` counts before saving (DBREV R-6); `save_texts` refuses an `emergency_line1_<lang>` without "911" (SEC-011); saving sets `updated_by_id`, which makes the stored period effective.
- **Security requirements:** baseline + SR-137 (validator).
- **Files owned:** `pkg/catalog/{views_admin,views_settings}.py` (after the stubs), `pkg/catalog/{forms,services}.py`; `pkg/catalog/templates/catalog/categories/*.html`; `pkg/catalog/templates/catalog/{_settings_texts,_settings_period}.html` (after the slots); `tests/integration/catalog/test_admin_*.py`.

### WP-020 - Could-haves: nearby reports, CSV export, dashboard counts (COULD, optional, M)

- **Owner:** software-developer.
- **Depends on:** WP-007, WP-012.
- **Covers:** STORY-037 (nearby open reports of the same category within 200 m, shown at the top of step 3, public data only); STORY-038 (CSV of published reports, UTF-8 with BOM, formula-injection escaping of cells starting with `=`, `+`, `-`, `@`, tab or CR, every field quoted, **`public_id` exported instead of the reference** (SEC-016, SR-136; BA changes STORY-038 AC1), no personal data); STORY-039 (counts by status and the oldest SUBMITTED age on the queue page).
- **Files owned:** `pkg/reports/selectors/{nearby,export,counts}.py`; `pkg/wizard/templatetags/nearby.py`, `pkg/wizard/templates/wizard/_nearby.html` (after the slot); `pkg/moderation/views_export.py` (after the stub); `pkg/moderation/templatetags/counts.py`, `pkg/moderation/templates/moderation/_queue_counts.html` (after the slot); `tests/integration/could/**`.

## 5. Coverage

### 5.1 MUST stories and REQ-029

| Story | Packages | Story | Packages |
|---|---|---|---|
| STORY-001 | WP-001 (shell), WP-006 (PUB-03) | STORY-016 | WP-009, WP-005 (photos), WP-003 (selectors) |
| STORY-002 | WP-001 (AC1, AC2), WP-008 and WP-007 (AC3), all public WPs (AC4 wording) | STORY-017 | WP-001 (AC1, AC2, AC5), WP-006 (AC3), every public WP (AC4) |
| STORY-003 | WP-006 (+ WP-008 entry) | STORY-018 | WP-008 (AC1, AC2, AC4), WP-007 (AC3) |
| STORY-004 | WP-006, WP-002 (seed), WP-003 (selector) | STORY-019 | WP-010, WP-001 (decorators) |
| STORY-005 | WP-006, WP-003 (geo) | STORY-020 | WP-012 |
| STORY-006 | WP-006 | STORY-021 | WP-012 |
| STORY-007 | WP-007 | STORY-022 | WP-012, WP-005 |
| STORY-008 | WP-005, WP-007 | STORY-023 | WP-013 |
| STORY-010 | WP-007 | STORY-024 | WP-013, WP-003 (lifecycle) |
| STORY-011 | WP-003 (throttle), WP-007 (AC1-3, AC5), WP-008 (AC4) | STORY-025 | WP-012, WP-003 (events) |
| STORY-012 | WP-008, WP-003 (lookup selector) | STORY-031 | WP-011 |
| STORY-014 | WP-009 | STORY-034 | WP-014 |
| | | STORY-035 | WP-015 (AC1-3, 5, 6), WP-004 (AC4), WP-001 (AC7, AC8) |
| **REQ-029** | **WP-001** (public, staff and error shells, `DEMO_MODE`); WP-016 adds the line to emails | | |

All 25 MUST stories map to at least one MUST package. No MUST story depends on an optional package.

### 5.2 SHOULD and COULD stories (optional packages)

| Story | Package | Story | Package |
|---|---|---|---|
| STORY-009 + STORY-013 | WP-016 (field plumbing in WP-007 behind the flag) | STORY-029 | WP-017 |
| STORY-015 | WP-017 | STORY-030 | WP-018 |
| STORY-026, 027, 028 | WP-018 | STORY-032, 033 | WP-019 |
| STORY-037, 038, 039 | WP-020 | STORY-036 | **Not built** (no geocoder, PM decision) |

### 5.3 NFR verification owners

| NFR | Where it is built | Where it is tested |
|---|---|---|
| REQ-101 to REQ-106 | WP-001 components; every UI package | Per-package integration tests; axe and manual script in step 6 (QA) |
| REQ-110, REQ-111 | WP-001, WP-010, WP-011 | Standing deny-by-default test, admin-only tests |
| REQ-112, REQ-113 | WP-010, WP-011 | WP-010, WP-011 |
| REQ-114, REQ-124 | WP-005 | WP-005 |
| REQ-115 | WP-001 (headers, CSRF, autoescape rule) | WP-001; XSS tests in WP-009, WP-012 |
| REQ-116 | WP-003 | WP-003 |
| REQ-117 | WP-001, WP-004, WP-015 | WP-001, WP-004, WP-015 |
| REQ-118 | WP-002, WP-003, WP-011 | WP-002, WP-012, WP-011 |
| REQ-120 to REQ-123 | WP-003, WP-007, WP-009 | Privacy tests in every public package |
| REQ-125 | WP-014 | WP-014 |
| REQ-130, REQ-131, REQ-133 | WP-001, WP-009 | Step 6 (Lighthouse, `tests/perf/`, 1,000-report seed) |
| REQ-132 | WP-007 | WP-007 + manual throttled test |
| REQ-140 to REQ-144 | WP-001, each public package, WP-002 | Standing i18n coverage test |
| REQ-150, REQ-151, REQ-153 | WP-004, WP-001, WP-009 | `make smoke`, licence review, attribution check |
| REQ-156 | WP-001 | WP-001 log tests; log inspection in step 6 |

## 6. Stubs, slots and sequential files

### 6.1 Stubs created by WP-001 (ownership passes to the named package)

| File | Stub behaviour | Passes to |
|---|---|---|
| `pkg/config/database.py` | Plain SQLite config at `DATA_DIR/db.sqlite3` | WP-002 |
| `pkg/core/throttle.py` | `hit()` always allows | WP-003 |
| `pkg/catalog/selectors.py` | Built-in gettext defaults for site texts; empty category list | WP-003 |
| `pkg/reports/selectors/{__init__,staff}.py` | `queue_count()` returns 0 | WP-012 (`staff.py`) |
| `pkg/staff/middleware.py` | Pass-through | WP-010 |
| `pkg/staff/templates/staff/_session_warning.html` | Empty | WP-010 |
| View modules: `pages/{views,views_lookup}.py` | `@stub_view` functions named as in contract section 2 | WP-008 |
| `wizard/{views_start,views_where}.py` | same | WP-006 |
| `wizard/{views_details,views_review}.py` | same | WP-007 |
| `browse/{views,api}.py` | same | WP-009 |
| `photos/views.py` | same | WP-005 |
| `staff/views_auth.py` / `staff/views_accounts.py` | same | WP-010 / WP-011 |
| `moderation/{views_queue,views_detail,views_review}.py` | same | WP-012 |
| `moderation/{views_edit,views_status}.py` | same | WP-013 |
| `retention/views.py`, `retention/management/commands/{run_retention,run_worker}.py` | same; `run_retention` prints "not built yet", exit 0; `run_worker` sleeps in a loop and touches `/tmp/worker.heartbeat` every 60 s (so the WP-004 worker healthcheck works from day one) | WP-014 |
| `photos/upload.py` | `CappedUploadHandler` as a plain pass-through (the WP-001 body-size middleware already caps requests) | WP-005 |
| `demo/management/commands/seed_demo.py` | Prints "not built yet", exit 0 | WP-015 |
| `notifications/apps.py`, `notifications/views.py` | Plain `AppConfig`; stub view | WP-016 |
| `moderation/views_search.py` | stub | WP-017 |
| `moderation/views_teamwork.py` | stub | WP-018 |
| `catalog/{views_admin,views_settings}.py` | stub | WP-019 |
| `moderation/views_export.py` | stub | WP-020 |
| `Dockerfile`, `compose.yaml`, `.dockerignore`, `.env.example`, `Makefile` | Minimal runnable versions | WP-004 |

### 6.2 Template slots created by later packages

| Slot (empty when created) | Created by | Filled by |
|---|---|---|
| `wizard/templates/wizard/_nearby.html` | WP-007 | WP-020 |
| `browse/templates/browse/_filters.html` | WP-009 | WP-017 |
| `moderation/templates/moderation/{_panel_edit,_panel_status}.html` | WP-012 | WP-013 |
| `moderation/templates/moderation/_panel_teamwork.html` | WP-012 | WP-018 |
| `moderation/templates/moderation/_queue_counts.html` | WP-012 | WP-020 |
| `catalog/templates/catalog/{_settings_texts,_settings_period}.html` | WP-014 | WP-019 |

### 6.3 Files edited by more than one package (always one after the other, never in parallel)

| File | Order | Why |
|---|---|---|
| `pkg/wizard/locale/es/LC_MESSAGES/django.po` | WP-006, then WP-007 | One catalogue per app (ADR-011); WP-007 depends on WP-006 anyway |
| `pkg/browse/locale/es/...`, `pkg/browse/{views,api}.py` | WP-009, then WP-017 | Filter strings; default status change (contract section 15) |
| `pkg/moderation/templates/moderation/queue.html`, `pkg/reports/selectors/staff.py` | WP-012, then WP-018 | Assignee column and filter |
| `.env.example` | WP-004, then WP-016 (two values) | Turning email on |
| `pyproject.toml`, `uv.lock`, `config/settings.py`, every `urls.py` | WP-001 only | Any change is a CHANGE REQUEST to the software-architect |
| `pkg/staff/migrations/` | WP-001 (`0001`), then WP-002 (`0002_append_only_trigger.py`) | DBREV correction 1 |

## 7. Coupling and flags

| Rule | How it is enforced |
|---|---|
| STORY-008 must not ship without STORY-022 | WP-005, WP-007 and WP-012 are all MUST and in the same release. For any demo build where WP-012 is not DONE, set `FEATURE_PHOTOS=false`: the photo input is not rendered and uploads are refused |
| STORY-009 ships only with STORY-013 | One package (WP-016) and one flag (`FEATURE_EMAIL_UPDATES`, default false). WP-007's field plumbing is invisible and inert while the flag is false |
| Demo label (REQ-029) | `DEMO_MODE` drives seeding and the label in one place (ADR-004). WP-001 builds the label, WP-015 the data, WP-004 the start-up wiring |
| Status disclaimer (REQ-028) | The shared `Disclaimer` component (WP-001), plus `shows_disclaimer()` (WP-003), used by WP-008, WP-009 and WP-016 |

## 8. Suggested sprint cut (for the PM)

| Sprint | Packages | Outcome |
|---|---|---|
| 1 | WP-001, then WP-002 + WP-004, then WP-003 | Runnable shell with banners, demo label, language switch, data model and domain core; `make up` works |
| 2 | WP-005, WP-006, WP-008, WP-010, then WP-007, WP-009, WP-011, WP-012, WP-014 | Public report flow, lookup, browse, staff sign-in, accounts, moderation 1, retention |
| 3 | WP-013, then WP-015; then optional in this order: WP-016, WP-019, WP-018, WP-017, WP-020 | All MUST stories done with demo data; SHOULD packages as capacity allows |

Order of optional packages: WP-016 first (it completes goal G4's email measure), then WP-019 (keeps the safety texts current without code), WP-018, WP-017, and WP-020 only if time remains.

Size after the specialist reviews: WP-001 is L+ (split A/B recommended), WP-002 and WP-004 are M+ (kept whole). The critical path is unchanged.

## 9. Security requirements per package (SECREQ-001)

Every SR id is owned by at least one package or by QA. "Baseline" (section 0) applies to every package in addition to the ids below.

| Package | SR ids (in addition to the baseline) |
|---|---|
| WP-001 | SR-010, 011, 012, 013, 014, 015, 021, 024, 030, 031, 032, 033, 034, 035, 040, 041, 042, 043, 050, 051, 060, 070, 071, 074, 090, 092, 097, 120, 121, 122, 123, 132, 135, 137, 144, 145, 150, 152, 153 |
| WP-002 | SR-140, 142 |
| WP-003 | SR-016, 062, 080, 081, 112 |
| WP-004 | SR-014, 020, 021, 022, 083, 120, 124, 143, 144, 150, 151, 153, 154, 156 |
| WP-005 | SR-033, 036, 091, 094, 095, 096, 100, 101, 102, 103, 104, 106, 110, 111 |
| WP-006 | SR-043, 056, 080, 096, 132 |
| WP-007 | SR-041, 080, 082, 093, 095, 096, 115 |
| WP-008 | SR-080, 112 |
| WP-009 | SR-033, 112, 113, 132, 133 |
| WP-010 | SR-041, 052, 053, 054, 055, 061, 062, 063, 064, 065, 066, 080, 094 |
| WP-011 | SR-055, 060, 072, 073 |
| WP-012 | SR-072, 073, 114, 133 |
| WP-013 | SR-072, 073, 132, 133, 140 |
| WP-014 | SR-081, 140, 141 |
| WP-015 | SR-022, 023, 024, 105, 125 |
| WP-016 (SHOULD) | SR-013, 112 |
| WP-018 (SHOULD) | SR-072, 073, 112 |
| WP-019 (SHOULD) | SR-137 |
| WP-020 (COULD) | SR-136 |
| QA (step 6) | SR-083 (test plan), SR-125 (e2e run), SR-133 (e2e), the SECREQ-001 section 17 checklist |

Check: SR-010 to SR-016, SR-020 to SR-024, SR-030 to SR-036, SR-040 to SR-044, SR-050 to SR-056, SR-060 to SR-066, SR-070 to SR-074, SR-080 to SR-083, SR-090 to SR-097, SR-100 to SR-106, SR-110 to SR-115, SR-120 to SR-125, SR-130 to SR-137, SR-140 to SR-145, SR-150 to SR-156 all appear above or in the baseline (SR-044, SR-130, SR-131, SR-134, SR-155).
