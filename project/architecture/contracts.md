---
id: CONTRACTS-001
title: Contracts - routes, forms, JSON API, privacy whitelist, enums, internal interfaces, configuration
status: IN_REVIEW
owner: software-architect
updated: 2026-12-08
links: [ARCH-001, DATA-001, TM-001, SECREQ-001, DBREV-001, DEVOPS-001, PROC-001, UISPEC-001, WIRE-001, ADR-002, ADR-003, ADR-004, ADR-005, ADR-006, ADR-007, ADR-008, ADR-009, ADR-011, ADR-012, ADR-013, ADR-014]
---
# Contracts

This file is the contract between work packages. Developers implement it **exactly**. It is frozen once the CEO approves the design; changes go through the software-architect (section 15).

`pkg` means the Python package `incident_reporting` (`src/incident_reporting/`). Message keys (`where.outside`, ...) are the ui-spec section 6 keys: the English text in ui-spec is the msgid, and the key is the gettext context (ADR-011). Strings marked **NEW** are not yet in ui-spec; the ux-ui-designer confirms their wording (section 15).

## 1. Conventions

| Topic | Rule |
|---|---|
| Style | Server-rendered HTML pages (ADR-002). One small JSON API for the browse map, plus JSON health and session endpoints |
| Forms | `application/x-www-form-urlencoded`, or `multipart/form-data` on `/report/details`. Field names are `snake_case`. Every POST carries the Django CSRF token |
| Post-redirect-get | A successful POST answers **303** to a GET page. A failed POST re-renders the same page with the error status in section 3 and keeps every entered value |
| JSON | `application/json`, `camelCase` fields, UTC ISO-8601 timestamps, dates as `YYYY-MM-DD`. Errors use RFC 9457 problem details (section 3.2) |
| Language | From the language cookie, then `Accept-Language` (ADR-011). Never in the URL. `/staff/*` is always English |
| Ids in URLs | Public report: `public_id` (10 symbols). Public photo: `photo.public_id` (22 chars). Staff: integer `id`. **The reference number never appears in a URL, a log line or a public page** |
| URL converters (SR-097) | Registered in WP-001: `<token>` = `[0-9a-f]{32}`; `<photo_public_id>` = `[A-Za-z0-9_-]{22}`; `<public_id>` = `[2-9A-HJ-NP-Z]{10}`; `<id>`, `<photo_id>` = `int`. Anything else does not match the route (404) |
| Concurrency fields | Every status-changing staff form carries hidden `expected_status` and `expected_changed_at` (the report's `status_changed_at`, UTC ISO-8601 with microseconds) (ADR-012) |
| Request size | `BodySizeLimitMiddleware` is first in `MIDDLEWARE`: POST `Content-Length` over 32 MiB on `/report/details` or over 1 MiB elsewhere gets 413 before the body is read; a POST without `Content-Length` gets 411 (ADR-007, SR-090) |
| Staff area switch | When `STAFF_AREA_ENABLED=false`, every `/staff/*` route returns 404 (LAN override, SEC-007) |
| URL names | `<app>:<name>` from the "Name" column of section 2. Templates use `{% url %}`, never hard-coded paths |
| Clock | Every service takes an optional `now: datetime | None` (UTC). Tests and `seed_demo` inject it |

## 2. Route table

Every route below is created in WP-001 in its app's `urls.py`. Routes whose WP is not WP-001 first point to a **stub view** that returns the 501 page. The owning WP replaces only the stub module (`work-packages.md` section 6). Auth: `public`, `staff` (`@staff_required`), `admin` (`@admin_required`).

### 2.1 Public routes

| Method | Path | Name | View | WP | Auth | Stories | Success | Errors |
|---|---|---|---|---|---|---|---|---|
| GET | `/` | `pages:home` | `pages.views.home` | 008 | public | 002 AC3, 003 | 200 | - |
| GET | `/about` | `pages:about` | `pages.views.about` | 008 | public | 002, 018 | 200 | - |
| GET | `/privacy` | `pages:privacy` | `pages.views.privacy` | 008 | public | 018 | 200 | - |
| GET, POST | `/lookup` | `pages:lookup` | `pages.views_lookup.lookup` | 008 | public | 012, 011 AC4 | 200 (form or result) | 400 empty, 404 not found, 429 |
| GET | `/report` | `wizard:start` | `wizard.views_start.start` | 006 | public | 003 | 303 to `/report/check` | - |
| GET, POST | `/report/check` | `wizard:check` | `wizard.views_start.check` | 006 | public | 003 | 200; POST 303 to `/report/where` or `/report/call-911` | 400 no answer; 429 (`DRAFT` throttle on draft creation) |
| GET | `/report/call-911?answer=yes\|unsure` | `wizard:call_911` | `wizard.views_start.call_911` | 006 | public | 001, 003 AC2 | 200 | - |
| GET, POST | `/report/where` | `wizard:where` | `wizard.views_where.where` | 006 | public | 004, 005, 006, 017 AC3 | 200; POST 303 `/report/details` | 303 `/report/check` (gate), 400 |
| GET, POST | `/report/cancel` | `wizard:cancel` | `wizard.views_start.cancel` | 006 | public | ux-flows 4 | 200 confirm; POST 303 `/` | - |
| GET, POST | `/report/details` | `wizard:details` | `wizard.views_details.details` | 007 | public | 007, 008, 009 (flag), 018 AC3 | 200; POST 303 `/report/review` | 303 gate, 400, 411, 413, 429 (`UPLOAD`), 503 (staging quota) |
| GET | `/report/review` | `wizard:review` | `wizard.views_review.review` | 007 | public | 010 AC1 | 200 | 303 to first incomplete step |
| POST | `/report/submit` | `wizard:submit` | `wizard.views_review.submit` | 007 | public | 010, 011 | 303 `/report/done` | 429, 503 (`review.fail`), 303 gate |
| GET | `/report/done` | `wizard:done` | `wizard.views_review.done` | 007 | public | 002 AC3, 010 AC2 | 200 | 303 `/` if no `last_reference` |
| GET | `/report/photos/<token>` | `wizard:draft_thumb` | `wizard.views_details.draft_thumbnail` | 007 | public (token must be in the session's draft, section 10) | 008 AC1 | 200 image | 404 |
| GET | `/reports` | `browse:list` | `browse.views.report_list` | 009 | public | 014 (015 params) | 200 | 404 page out of range |
| GET | `/reports/<public_id>` | `browse:report` | `browse.views.report_detail` | 009 | public | 016 | 200 | 404 `report.na` |
| GET | `/api/v1/public/map-points` | `browse:map_points` | `browse.api.map_points` | 009 | public | 014 | 200 JSON | 400 problem |
| GET | `/photos/<photo_public_id>` | `photos:public` | `photos.views.public_photo` | 005 | public (rules in 7.2) | 016, 022 | 200 image | 404 |
| GET | `/photos/<photo_public_id>/thumb` | `photos:public_thumb` | `photos.views.public_thumb` | 005 | public (rules in 7.2) | 016 | 200 image | 404 |
| POST | `/i18n/setlang` | `set_language` | `django.views.i18n.set_language` | 001 | public | 017 AC2 | 302 to `next` | - |
| GET, POST | `/unsubscribe/<token>` | `notifications:unsubscribe` | `notifications.views.unsubscribe` | 016 (SHOULD) | public | 013 AC3 | 200 confirm; POST 200 done | 404 bad token |

### 2.2 Staff routes (English only)

| Method | Path | Name | View | WP | Auth | Stories | Success | Errors |
|---|---|---|---|---|---|---|---|---|
| GET | `/staff/` | `staff:home` | `staff.views_auth.staff_home` | 010 | staff | 019 | 302 `/staff/queue` | - |
| GET, POST | `/staff/sign-in` | `staff:sign_in` | `staff.views_auth.sign_in` | 010 | public | 019 | 200; POST 303 `next` or queue | 400, 429 |
| POST | `/staff/sign-out` | `staff:sign_out` | `staff.views_auth.sign_out` | 010 | staff | 019 AC4 | 303 sign-in | - |
| POST | `/staff/session/extend` | `staff:extend` | `staff.views_auth.extend_session` | 010 | staff | 019 AC5, REQ-105 | 204 | 401 problem |
| GET, POST | `/staff/password` | `staff:password` | `staff.views_accounts.change_password` | 011 | staff | 031 AC6 | 303 queue | 400 |
| GET | `/staff/accounts` | `staff:accounts` | `staff.views_accounts.account_list` | 011 | admin | 031 | 200 | 403 |
| GET, POST | `/staff/accounts/new` | `staff:account_new` | `staff.views_accounts.account_create` | 011 | admin | 031 AC1-2 | 303 list | 400, 403 |
| GET, POST | `/staff/accounts/<id>` | `staff:account_edit` | `staff.views_accounts.account_edit` | 011 | admin | 031, 031 AC4 | 303 list | 400, 403, 404, 409 last admin |
| GET, POST | `/staff/accounts/<id>/deactivate` | `staff:account_deactivate` | `staff.views_accounts.account_deactivate` | 011 | admin | 031 AC3-4 | 200 confirm; POST 303 list | 403, 404, 409 last admin |
| POST | `/staff/accounts/<id>/reactivate` | `staff:account_reactivate` | `staff.views_accounts.account_reactivate` | 011 | admin | 031 | 303 list | 403, 404 |
| GET | `/staff/queue` | `moderation:queue` | `moderation.views_queue.queue` | 012 | staff | 020 | 200 | - |
| GET | `/staff/reports/<id>` | `moderation:report` | `moderation.views_detail.report_detail` | 012 | staff | 021-025 | 200 | 404 |
| POST | `/staff/reports/<id>/approve` | `moderation:approve` | `moderation.views_review.approve` | 012 | staff | 021 AC1, AC4, AC5 | 303 queue | 400, 404, 409 |
| POST | `/staff/reports/<id>/reject` | `moderation:reject` | `moderation.views_review.reject` | 012 | staff | 021 AC2, AC3, AC6 | 303 queue | 400, 404, 409 |
| POST | `/staff/reports/<id>/photos/<photo_id>/decision` | `moderation:photo_decision` | `moderation.views_review.photo_decision` | 012 | staff | 022 | 303 report | 400, 404 |
| GET | `/staff/photos/<photo_id>` | `photos:staff` | `photos.views.staff_photo` | 005 | staff | 022 AC1 | 200 image | 404 |
| GET | `/staff/photos/<photo_id>/thumb` | `photos:staff_thumb` | `photos.views.staff_thumb` | 005 | staff | 020, 022 | 200 image | 404 |
| POST | `/staff/reports/<id>/description` | `moderation:edit_description` | `moderation.views_edit.edit_description` | 013 | staff | 023 AC1, AC4 | 303 report | 400, 404, 409 rejected |
| POST | `/staff/reports/<id>/location-text` | `moderation:edit_location_text` | `moderation.views_edit.edit_location_text` | 013 | staff | 023 AC1 | 303 report | 400, 404, 409 |
| POST | `/staff/reports/<id>/category` | `moderation:change_category` | `moderation.views_edit.change_category` | 013 | staff | 023 AC2 | 303 report | 400, 404, 409 |
| POST | `/staff/reports/<id>/location` | `moderation:set_location` | `moderation.views_edit.set_location` | 013 | staff | 023 AC3-5 | 303 report | 400, 404, 409 |
| POST | `/staff/reports/<id>/status` | `moderation:change_status` | `moderation.views_status.change_status` | 013 | staff | 024 | 303 report | 400, 404, 409 |
| GET | `/staff/settings` | `retention:settings` | `retention.views.settings_page` | 014 | admin | 034 AC4 (033 panels) | 200 | 403 |
| GET, POST | `/staff/settings/retention/run` | `retention:run` | `retention.views.run_now` | 014 | admin | 034 AC4 | 200 confirm (shows the counts that would be anonymised and deleted); POST 303 settings | 403, 409 already running |
| GET | `/staff/reports` | `moderation:all_reports` | `moderation.views_search.all_reports` | 017 (SHOULD) | staff | 029 | 200 | - |
| POST | `/staff/reports/<id>/assign` | `moderation:assign` | `moderation.views_teamwork.assign` | 018 (SHOULD) | staff | 026 | 303 report | 400, 404, 409 |
| POST | `/staff/reports/<id>/notes` | `moderation:add_note` | `moderation.views_teamwork.add_note` | 018 (SHOULD) | staff | 027 | 303 report | 400, 404 |
| POST | `/staff/reports/<id>/reopen` | `moderation:reopen` | `moderation.views_teamwork.reopen` | 018 (SHOULD) | staff | 030 AC1-2 | 303 report | 400, 404, 409 |
| POST | `/staff/reports/<id>/reverse-rejection` | `moderation:reverse_rejection` | `moderation.views_teamwork.reverse_rejection` | 018 (SHOULD) | staff | 030 AC3-4 | 303 report | 400, 404, 409 |
| POST | `/staff/settings/texts` | `catalog:save_texts` | `catalog.views_settings.save_texts` | 019 (SHOULD) | admin | 033 AC1-2 | 303 settings | 400, 403 |
| POST | `/staff/settings/retention-period` | `catalog:save_retention_period` | `catalog.views_settings.save_retention_period` | 019 (SHOULD) | admin | 033 AC3-4 | without `confirm=yes`: 200 confirm page with the counts for the new period; with it: 303 settings | 400, 403 |
| GET | `/staff/categories` | `catalog:categories` | `catalog.views_admin.category_list` | 019 (SHOULD) | admin | 032 | 200 | 403 |
| GET, POST | `/staff/categories/new` | `catalog:category_new` | `catalog.views_admin.category_create` | 019 (SHOULD) | admin | 032 AC1, AC3 | 303 list | 400, 403 |
| GET, POST | `/staff/categories/<id>` | `catalog:category_edit` | `catalog.views_admin.category_edit` | 019 (SHOULD) | admin | 032 | 303 list | 400, 403, 404 |
| POST | `/staff/categories/<id>/deactivate` | `catalog:category_deactivate` | `catalog.views_admin.category_deactivate` | 019 (SHOULD) | admin | 032 AC2, AC4 | 303 list | 403, 404, 409 last active |
| POST | `/staff/categories/<id>/activate` | `catalog:category_activate` | `catalog.views_admin.category_activate` | 019 (SHOULD) | admin | 032 | 303 list | 403, 404 |
| GET | `/staff/export.csv` | `moderation:export_csv` | `moderation.views_export.export_csv` | 020 (COULD) | staff | 038 | 200 `text/csv` | - |

Staff navigation hides a link while its view is still a stub (`core.stubs.is_stub(view)`), so unfinished SHOULD screens never appear in the menu. Admin-only links are hidden from moderators (and refused with 403 if opened).

### 2.3 System routes

| Method | Path | View | WP | Response |
|---|---|---|---|---|
| GET | `/healthz` | `core.views.healthz` | 001 | 200 `{"status": "ok"}` (process up, no DB) |
| GET | `/readyz` | `core.views.readyz` | 001 | 200 `{"status": "ok"}`, or 503 `{"status": "unavailable", "checks": {"db": "fail", "media": "ok"}}` |
| GET | `/static/...` | WhiteNoise | 001 | Hashed, `Cache-Control: max-age=31536000, immutable` |

There is **no** `MEDIA_URL` route, **no** Django admin and **no** debug toolbar.

## 3. Responses, status codes and errors

### 3.1 HTML pages

| Status | When | Page |
|---|---|---|
| 200 | GET page; lookup result | Normal page |
| 303 | Successful POST (PRG); step gate redirects | - |
| 302 | No staff session (to `/staff/sign-in?next=<path>`); `set_language` | - |
| 400 | Form validation failed | Same page, ErrorSummary first in `main`, inline errors, `<title>` prefixed "Error:", all input kept |
| 403 | CSRF failure (`core.views.csrf_failure`: "Go back and try again", draft kept server-side); moderator on an admin route ("You do not have access to this page.") | Shell page |
| 404 | Unknown route, unknown or not-public report (`report.na`), unknown lookup reference (`lookup.notfound`), not-allowed photo | Shell page, no other detail |
| 409 | Concurrent decision (STORY-020 AC4, `status` or `status_changed_at` moved on), disallowed transition (STORY-024 AC6), last administrator (STORY-031 AC4), last active category, edit of a REJECTED report, location/location-text edit of an anonymised report, retention already running | Staff detail or list page re-rendered with the message in the ErrorSummary |
| 411 | POST without `Content-Length` (chunked) | Shell page with `err.413` text; nothing read |
| 413 | `Content-Length` over the route cap (32 MiB on `/report/details`, 1 MiB elsewhere), refused **before the body is read**; or the capped upload handler stopped a stream past 32 MiB | Shell page "The upload is too large. Go back and add fewer or smaller photos." (**NEW** `err.413`) with a Back link; draft kept |
| 429 | Throttle or sign-in lock | Same page with `review.limit` (submit, draft creation), `lookup.limit`, `details.photos.limit` (uploads) or "Too many attempts. Try again later." (sign-in) |
| 500 | Unexpected error | `core/base_error.html` with `err.500`, demo label and 911 banner; no stack trace (`DEBUG=false`) |
| 501 | Stub view (during the build only) | "Not built yet" page. A test in WP-015 asserts that no MUST route still returns 501 |
| 503 | Database unavailable at submit; photo staging over `STAGING_MAX_BYTES` | Review page with `review.fail`, draft kept (STORY-010 AC4); step 3 with `details.photos.busy` (**NEW**: "Photos cannot be added right now. Try again later. Your report is kept."), draft kept |

Every error page uses the shell (911 banner, independence notice on public pages, footer with demo label) in the current language.

### 3.2 JSON (problem details, RFC 9457)

```json
{ "type": "/problems/validation", "title": "Validation failed", "status": 400,
  "detail": "status must be one of open, done, all",
  "errors": [ { "field": "status", "message": "must be one of open, done, all" } ] }
```

| Type | Status | Used by |
|---|---|---|
| `/problems/validation` | 400 | map-points parameters |
| `/problems/not-authenticated` | 401 | session extend without a valid staff session |
| `/problems/internal` | 500 | any JSON route |

Content type `application/problem+json`. Never a stack trace.

## 4. Public form contracts

Text limits are the constants in `reports.domain.rules` (section 9.2). HTML `maxlength` mirrors them; the server always re-checks. Trimming: leading and trailing whitespace is removed before length checks.

### 4.1 Step 1, emergency check: `POST /report/check`

| Field | Values | Behaviour |
|---|---|---|
| `answer` | `yes`, `unsure`, `no` (three submit buttons, DEC-05) | `no`: `draft.check_passed = true`, 303 `/report/where`. `yes`/`unsure`: 303 `/report/call-911?answer=<value>`, draft unchanged, `check_passed` stays false. Missing or other value: 400 with `check.redirect` |

`GET /report/check` creates the draft if none exists (or if the existing one is older than 24 h, which is discarded first), and sets `check_passed = false` (STORY-003 AC5). Creating a draft counts against the `DRAFT` throttle; over the limit the page answers 429 with `review.limit` and creates nothing (SEC-010). Every wizard view discards a draft whose `created_at` is more than 24 h old and starts over at `/report/check` (SR-056). Any later step with `check_passed = false` answers 303 `/report/check` and shows `check.redirect` (STORY-003 AC4).

### 4.2 Step 2, what and where: `POST /report/where`

| Field | Type | Required | Rule | Error key |
|---|---|---|---|---|
| `category` | category `code` | yes | An active category | `where.cat.error` |
| `lat`, `lng` | decimal strings, up to 6 decimals | both or neither | Parse; `geo.is_in_service_area` | `where.outside` |
| `location_source` | `map`, `device`, `keyboard` | no | Stored in the draft only (status line text) | - |
| `location_text` | text | if no point | 5-300 when no point; at most 300 always | `where.text.error`; over 300: `common.too_long` (**NEW**: "Use at most {max} characters.") |
| `action` | `continue`, `back` | no | `back`: save without validation, 303 `/report/check` | - |
| `switch_language` | language code | no | Save without validation, set the language cookie, 303 `/report/where` (ADR-006) | - |

### 4.3 Step 3, details: `POST /report/details` (multipart)

| Field | Type | Required | Rule | Error key |
|---|---|---|---|---|
| `description` | text | yes | 10-2000 after trimming | `details.desc.error`; over 2000: `common.too_long` |
| `noticed_on` | `YYYY-MM-DD` | no | A real date, not after today in America/New_York | `details.date.error`; malformed: `details.date.invalid` (**NEW**: "Enter a real date.") |
| `photos` | file, repeatable (3 single inputs without JS, or 1 `multiple` input with JS) | no | Only when `FEATURE_PHOTOS=true`. Order: (1) files over `PHOTO_MAX_BYTES` were already skipped by the upload handler and are reported; (2) `core.throttle.hit(UPLOAD, request, amount=<files received>)`, over the limit: 429, no file decoded; (3) staged + new at most 3; (4) each file through `photos.services.process_upload` (staging quota: 503). More than 10 files in one request: 400 (Django limit) | `details.photos.max`, `details.photos.size`, `details.photos.type` (per file, with the file name); `details.photos.limit` (**NEW**: "You have added too many photos for now. Try again later. Your report is kept."); `details.photos.busy` (503) |
| `remove_photo` | staged photo token | no | Accepted only if it matches `^[0-9a-f]{32}$` **and** is in `session["draft"]["photos"]`; otherwise ignored (no file-system call). Removes that staged photo, re-renders step 3 (200) (SEC-006) | - |
| `email` | email | no | Only accepted when `FEATURE_EMAIL_UPDATES=true` (otherwise ignored and not rendered). At most 254, Django `EmailValidator` | `details.email.error` |
| `action`, `switch_language` | as 4.2 | | `back` goes to `/report/where` | |

Valid files are staged even when another field fails, so accepted photos are never lost. No upload byte is written to disk before processing (in-memory handlers only, ADR-007). With JS, `photo-input.js` sends the same form through `XMLHttpRequest` to show `details.photos.progress`, and follows the 303 or replaces the page with the 400 response.

### 4.4 Step 4, review and submit

`GET /report/review` shows every draft field with "Change" links (`review.change`), and photo thumbnails from `/report/photos/<token>`. A draft missing required data answers 303 to the first incomplete step.

`POST /report/submit`:

| Field | Rule |
|---|---|
| `website` | Honeypot. Must be empty (ADR-008) |
| (time) | `now - draft.created_at >= MIN_SUBMIT_SECONDS` |

| Outcome | Response |
|---|---|
| Honeypot filled or too fast | 303 `/report/done` with a random, **unstored** reference in `session["last_reference"]`; draft deleted |
| `core.throttle.hit(SUBMIT)` not allowed | 429, review page with `review.limit`, draft kept |
| Database unavailable (`OperationalError`) | 503, review page with `review.fail`, draft kept |
| Success | `reports.services.submission.submit_report(...)`, then 303 `/report/done`; draft deleted; `session["last_reference"]` set |
| Same `submission_token` again | Same reference, no second report (STORY-010 AC5) |

With JS, `submit-guard.js` disables the button, shows `review.sending`, and on a network failure shows `review.fail` and re-enables the button.

### 4.5 Lookup: `POST /lookup`

| Field | Rule | Result |
|---|---|---|
| `reference` | Required. Normalised by `references.normalise_reference` | Empty: 400 `lookup.empty`. Throttle (`LOOKUP`, counted for every non-empty POST): 429 `lookup.limit`. Not found, malformed or deleted: 404 `lookup.notfound`. Found: 200 with the result for its state (section 7.1) |

The response never echoes the reference in a URL. The page has `Referrer-Policy: no-referrer` and `Cache-Control: no-store`.

### 4.6 Browse query parameters: `GET /reports` and the map-points API

| Param | Values | Default | Notes |
|---|---|---|---|
| `page` | integer >= 1 | 1 | List only. 20 per page. Past the last page: 404 (when there is at least one report) |
| `status` | `open` (APPROVED, IN_PROGRESS), `done` (RESOLVED, CLOSED), `all` | `all` in WP-009 | **Pre-approved change:** WP-017 sets the default to `open` (STORY-015 AC2). Invalid: list ignores it; API 400 |
| `category` | category `code`, repeatable | all | Unknown codes are ignored (filter UI in WP-017) |

## 5. Staff form contracts

Every status-changing form carries `expected_status` and `expected_changed_at` (ADR-012); "expected fields" below means both. Role, actor, status (other than a validated `to_status`) and dates are never taken from the form; extra POST fields are ignored (SR-073). Errors use the ui-spec 6.13 staff copy.

| Form (route) | Fields | Rules and errors |
|---|---|---|
| Sign in (`/staff/sign-in`) | `email`, `password`, `next` | Order: `SIGNIN_IP` throttle, then the `SIGNIN_LOCK` check for (email, network), then the password hash (inside the hash semaphore). Generic "Email or password is incorrect." (400) for unknown email, wrong password or inactive account, with a dummy hash for unknown emails. Throttled or locked: 429 "Too many attempts. Try again later.", even with the right password. Unknown and known emails produce **the same sequence** of statuses and messages (ADR-005, R6 option B). `next` must pass `url_has_allowed_host_and_scheme` and start with `/staff/`; otherwise the queue |
| Approve (`/approve`) | expected fields (`SUBMITTED`), `public_note` (0-500) | No map point: 400 "Set a map point before publishing." (also when the DB CHECK fires). Undecided photo: 400 "Approve or hide every photo before publishing." Status moved on: 409 "This report was already reviewed by {name} at {time}." |
| Reject (`/reject`) | expected fields, `reason` (`RejectionReason`), `duplicate_reference` (required when `reason=DUPLICATE`), `public_note` (0-500) | No reason: 400 "Choose a reason." Duplicate reference unknown or itself: 400 "Enter the reference of another published report." (any existing other report is accepted for rejection; the lookup links to it only if published) |
| Photo decision (`/photos/<photo_id>/decision`) | `decision` = `APPROVED` or `HIDDEN` | A `photo_id` that does not belong to `<id>`: 404, nothing changes (SR-072). Allowed in every status while the report is not anonymised |
| Description (`/description`) | `description` (10-2000) | REJECTED: 409. Short: 400 with `details.desc.error` text. Old text is overwritten (ADR-012). Help text offers `REDACTED_PLACEHOLDER` ("[removed by a moderator]", 24 characters) |
| Location text (`/location-text`) | `location_text` (0 or 5-300) | Empty on a report **with** a map point: stored as NULL. Empty on a report **without** a map point: stored as `REDACTED_PLACEHOLDER` (CHECK C2; DBREV D-01). Anonymised report: 409 |
| Category (`/category`) | `category` (active code) | Same as current: no-op, no event |
| Location (`/location`) | `lat`, `lng` | `where.outside` text if outside. Recomputes `public_lat`/`public_lng`. Anonymised report: 409 "This report was anonymised and its location can no longer be changed." (**NEW**) |
| Status (`/status`) | expected fields, `to_status` (`IN_PROGRESS`, `RESOLVED`, `CLOSED`), `closure_reason` (required for `CLOSED`), `duplicate_reference` (required for `DUPLICATE`; another **published** report), `public_note` (0-500) | Not in `allowed_next(from)`: 409 "This status change is not allowed." Missing reason: 400 "Choose a reason." Bad duplicate: 400 "Enter the reference of another published report." |
| Reopen (`/reopen`, SHOULD) | expected fields (`RESOLVED` or `CLOSED`), `public_note` (1-500) | Empty note: 400 "Explain why the report is reopened." Clears `closure_reason` and `duplicate_of_id` |
| Reverse rejection (`/reverse-rejection`, SHOULD) | expected fields (`REJECTED`), `internal_note` (1-2000), `public_note` (0-500) | Same preconditions as approve. Clears `rejection_reason` **and `duplicate_of_id`** (DBREV D-03). Stores the internal note |
| Assign (`/assign`, SHOULD) | `assignee_id` (active staff id, or empty for unassigned) | REJECTED: 409 |
| Note (`/notes`, SHOULD) | `body` (1-2000) | Empty: 400 "Write a note first." |
| Account create/edit | `name` (1-100), `email` (<= 254, unique case-insensitive), `role`, `password` + `password_confirm` (create only) | Duplicate email: 400 "An account with this email already exists." (**NEW**). Django password validator messages. Mismatch: 400 "The passwords do not match." (**NEW**). Last admin demoted: 409 "There must be at least one active administrator." |
| Deactivate | confirm page, POST | Last active admin (including self): 409 same message. Ends the user's sessions at their next request |
| Change password | `current_password`, `new_password`, `new_password_confirm` | Wrong current: 400 "Your current password is incorrect." (**NEW**). Keeps the current session; other sessions end |
| Retention run | confirm page showing "This run would anonymise {a} reports and delete {d} reports." (**NEW**), POST `confirm=yes` | 303 settings with "Retention run finished: {a} reports anonymised, {d} reports deleted." Already running: 409 |
| Texts (SHOULD) | For each configured language: `emergency_line1_<lang>`, `emergency_line2_<lang>`, `official_channel_<lang>`, `hours_311_<lang>` (each <= 1000); `last_verified_on` (date, optional) | The first three per language are required: 400 "This text is required." `emergency_line1_<lang>` without "911": 400 "The emergency text must contain 911." (**NEW**, SEC-011). The `tel:911` link is a template constant and not editable |
| Retention period (SHOULD) | `retention_months`, `confirm` | Integer 1-12, else 400 "Enter a number of months from 1 to 12." Without `confirm=yes`: confirm page "With {n} months, the next run would anonymise {a} reports and delete {d} reports." (**NEW**, DBREV R-6) |
| Category create/edit (SHOULD) | `code` (create only, `[a-z0-9_]{2,40}`), `sort_order`, `name_<lang>` (1-80; required for `en` and `es`), `description_<lang>` (0-200), `emergency_hint_<lang>` (0-250) | Missing Spanish name or a name used by another active category in that language: 400. Deactivating the last active category: 409 "At least one category must stay active." |

## 6. JSON API

```yaml
openapi: 3.1.0
info: { title: Incident reporting public API, version: 1.0.0 }
paths:
  /api/v1/public/map-points:
    get:
      summary: Published reports for the browse map (newest first, capped)
      security: []          # public, read-only
      parameters:
        - { name: status, in: query, schema: { type: string, enum: [open, done, all] } }
        - { name: category, in: query, style: form, explode: true,
            schema: { type: array, items: { type: string, pattern: "^[a-z0-9_]{2,40}$" } } }
      responses:
        "200":
          description: Map points
          headers:
            Cache-Control: { schema: { type: string, example: "no-cache" } }
          content:
            application/json:
              schema: { $ref: "#/components/schemas/MapPoints" }
        "400":
          description: Invalid parameter
          content: { application/problem+json: { schema: { $ref: "#/components/schemas/Problem" } } }
components:
  schemas:
    MapPoints:
      type: object
      required: [total, shown, capped, points]
      additionalProperties: false
      properties:
        total:  { type: integer, description: "All published reports matching the filters" }
        shown:  { type: integer, description: "Length of points, at most MAP_MARKER_CAP" }
        capped: { type: boolean }
        points: { type: array, items: { $ref: "#/components/schemas/MapPoint" } }
    MapPoint:
      type: object
      required: [id, lat, lng, category, status, statusLabel, submitted, url]
      additionalProperties: false
      properties:
        id:          { type: string, description: "public_id, 10 symbols" }
        lat:         { type: number, description: "public_lat (3 decimals). Never the exact point" }
        lng:         { type: number, description: "public_lng (3 decimals)" }
        category:    { type: string, description: "Category name in the request language" }
        status:      { type: string, enum: [APPROVED, IN_PROGRESS, RESOLVED, CLOSED] }
        statusLabel: { type: string, description: "Public label in the request language (section 8.2)" }
        submitted:   { type: string, format: date, description: "submitted_at as a date in America/New_York" }
        url:         { type: string, description: "/reports/{id}" }
    Problem:
      type: object
      required: [type, title, status]
      properties:
        type: { type: string }
        title: { type: string }
        status: { type: integer }
        detail: { type: string }
        errors: { type: array, items: { type: object, properties: { field: { type: string }, message: { type: string } } } }
```

Session extend: `POST /staff/session/extend` with the CSRF header `X-CSRFToken`. 204 with no body, or 401 problem.

## 7. Public data exposure (privacy contract) and photo serving

### 7.1 Field whitelist per public view

Public views read **only** through `reports.selectors.public` and `photos.selectors` (section 9). Anything not listed is forbidden in the HTML, JSON, `data-*` attributes and HTML comments.

| View | May show |
|---|---|
| Browse list item | `public_id` (link), category name, public status label, first 140 characters of the moderated description (cut on a word boundary), submitted date |
| Map point | Section 6 `MapPoint` fields only |
| Public report page | Category name; moderated description; location text (absent once anonymised); `public_lat`/`public_lng`; submitted date; noticed-on date; approved photos (public URLs, alt `report.photo.alt`); status and public label; disclaimer flag; public history (date, label, public note) of `STATUS_CHANGED` events to published statuses; "Duplicate of" link (`public_id`) with the original's current label; count of linked duplicates; `report.photos.removed` when anonymised |
| Lookup, SUBMITTED | Category name, submitted date, label "Awaiting review" + `lookup.awaiting` |
| Lookup, REJECTED | Label "Not published", rejection reason label, `lookup.rejected.911` when the reason is `EMERGENCY`, "Duplicate" link to the original only if the original is published |
| Lookup, published | Public label, disclaimer when the label is "Open" or "Being followed up", public history (as on the public page), link to the public page |
| Emails (SHOULD) | Reference, public label, public note, disclaimer, `/lookup` link, unsubscribe link, demo line |

**Never public:** `reporter_email` (or whether one exists), exact `lat`/`lng`, internal notes, staff names or ids, assignee, `reference` (except to the reporter on the confirmation page, in the lookup result context and in emails), integer report ids, pending or hidden photos, photo storage keys, the rejection event and reason on the public page, `submission_token_hash`, `details` JSON of events, anything from `throttle_counters`, the submission token, staged-photo tokens of other sessions, and the description of SUBMITTED or REJECTED reports (privacy markers, SR-112).

The disclaimer (`report.disclaimer`) appears wherever the label "Open" or "Being followed up" is shown: browse page (once, under the intro, also when empty), public report page, lookup published result, status emails (ui-spec DEC-14).

### 7.2 Photo serving

| URL | Served when | Headers |
|---|---|---|
| `/photos/<photo_public_id>` and `/thumb` | `photo.decision = APPROVED` and report status in the published set and `anonymised_at IS NULL`; otherwise 404 | `Content-Type: image/jpeg`, `Cache-Control: no-cache`, `X-Content-Type-Options: nosniff`, `Content-Disposition: inline`, `Cross-Origin-Resource-Policy: same-origin` |
| `/staff/photos/<photo_id>` and `/thumb` | Valid staff session | As above, `Cache-Control: no-store` |
| `/report/photos/<token>` | The token matches `[0-9a-f]{32}` (converter) **and** is in the current session's draft | As above, `Cache-Control: no-store` |

The permission check runs **before** any conditional-GET (304) handling, and the 404 is byte-identical for "does not exist" and "not allowed" (SR-110). Hiding a published photo takes effect on the next request (no caching beyond `no-cache` revalidation) (STORY-022 AC3).

## 8. Enumerations, labels and transitions

### 8.1 Codes

Codes are stable and stored as upper-case text (data-model section 3). Python: `enum.StrEnum` / Django `TextChoices` in `reports/domain/enums.py` (WP-002).

### 8.2 Public labels (EN / ES draft; msgids and contexts per ADR-011)

| Status | Label key | EN | ES | Disclaimer shown |
|---|---|---|---|---|
| SUBMITTED | `status.submitted` | Awaiting review | En espera de revisión | no |
| APPROVED | `status.approved` | Open | Abierto | **yes** |
| REJECTED | `status.rejected` | Not published | No publicado | no |
| IN_PROGRESS | `status.in_progress` | Being followed up | En seguimiento | **yes** |
| RESOLVED | `status.resolved` | Resolved | Resuelto | no |
| CLOSED | closure reason label (below) | | | no |

| Reason code | EN | ES |
|---|---|---|
| Rejection `SPAM` | Spam or advertising | Spam o publicidad |
| `EMERGENCY` | Emergency (call 911) | Emergencia (llame al 911) |
| `OUT_OF_AREA` | Outside the service area | Fuera del área de servicio |
| `OFFENSIVE` | Offensive or abusive | Ofensivo o abusivo |
| `PRIVATE_MATTER` | Personal or private matter, not a public-space issue | Asunto personal o privado, no es un problema en un espacio público |
| `DUPLICATE` | Duplicate of another report | Duplicado de otro reporte |
| `UNREMOVABLE_PERSONAL_DATA` | Cannot be published because it contains personal details that cannot be removed | No se puede publicar porque contiene datos personales que no se pueden quitar |
| Closure `DUPLICATE` | Closed: duplicate | Cerrado: duplicado |
| `USE_OFFICIAL_CHANNEL` | Closed: please use the official County channel (311) | Cerrado: use el canal oficial del Condado (311) |
| `NOT_VERIFIED` | Closed: could not be verified | Cerrado: no se pudo verificar |
| `NO_LONGER_RELEVANT` | Closed: no longer relevant | Cerrado: ya no es relevante |

No label contains "referred", "forwarded" or "sent" (STORY-016 AC7, BR-05). A test checks every catalogue for these words in status texts.

### 8.3 Allowed transitions (process.md 1.2; the single source is `reports.domain.lifecycle.ALLOWED_TRANSITIONS`)

| From | To | Endpoint | Required | WP |
|---|---|---|---|---|
| SUBMITTED | APPROVED | `/approve` | map point; every photo decided | 012 |
| SUBMITTED | REJECTED | `/reject` | reason; original reference for DUPLICATE | 012 |
| APPROVED | IN_PROGRESS, RESOLVED, CLOSED | `/status` | closure reason for CLOSED | 013 |
| IN_PROGRESS | RESOLVED, CLOSED | `/status` | closure reason for CLOSED | 013 |
| RESOLVED, CLOSED | IN_PROGRESS | `/reopen` | public note | 018 (SHOULD) |
| REJECTED | APPROVED | `/reverse-rejection` | internal note; map point; every photo decided | 018 (SHOULD) |

`allowed_next(status)` returns only the targets of the generic `/status` endpoint. Every other pair is refused with `TransitionNotAllowed` (409). Open311 mapping for later use: APPROVED and IN_PROGRESS map to `open`; RESOLVED and CLOSED map to `closed` (data-model 4.4).

## 9. Internal Python interfaces (module boundaries)

Rule: apps call each other **only** through these functions, dataclasses, errors and signals. Views never import another app's models. Signatures are frozen; private helpers are free. All dataclasses are `@dataclass(frozen=True, slots=True)`.

### 9.1 Errors (`reports/errors.py`, `photos/errors.py`, `staff/errors.py`)

```python
class DomainError(Exception): ...                       # reports/errors.py (WP-003)
class ReportNotFound(DomainError): ...
class TransitionNotAllowed(DomainError): ...
class ConcurrentChange(DomainError):
    decided_by: str            # staff name, "System" or "Reporter"
    decided_at: datetime       # UTC
class PublishPreconditionFailed(DomainError):
    code: Literal["no_map_point", "photos_undecided"]
class InvalidInput(DomainError):
    field: str
    code: str                  # e.g. "too_short", "outside_area", "duplicate_ref", "required"
class ReportLocked(DomainError): ...                     # edit of a REJECTED report; location/location-text/email edit of an anonymised report

class PhotoError(Exception): ...                         # photos/errors.py (WP-005)
class PhotoTooLarge(PhotoError): file_name: str          # also raised for files the upload handler skipped
class PhotoTypeNotAllowed(PhotoError): file_name: str    # wrong format, too many pixels, truncated, undecodable
class PhotoLimitReached(PhotoError): ...
class StagingFull(PhotoError): ...                       # staging over STAGING_MAX_BYTES -> 503

class LastAdministratorError(Exception): ...             # staff/errors.py (WP-011)
```

### 9.2 Pure domain (WP-003; WP-002 owns `enums.py`)

```python
# reports/domain/enums.py  (WP-002)
class ReportStatus(models.TextChoices): SUBMITTED, APPROVED, REJECTED, IN_PROGRESS, RESOLVED, CLOSED
class RejectionReason(models.TextChoices): ...   # 7 codes, section 8.2
class ClosureReason(models.TextChoices): ...     # 4 codes
class ReportEventType(models.TextChoices): ...   # data-model section 3
class ActorType(models.TextChoices): REPORTER, STAFF, SYSTEM
PUBLISHED: frozenset[ReportStatus]               # APPROVED, IN_PROGRESS, RESOLVED, CLOSED

# reports/domain/rules.py
DESCRIPTION_MIN = 10; DESCRIPTION_MAX = 2000
LOCATION_TEXT_MIN = 5; LOCATION_TEXT_MAX = 300
PUBLIC_NOTE_MAX = 500; INTERNAL_NOTE_MAX = 2000
EMAIL_MAX = 254; PHOTOS_MAX = 3; PHOTO_MAX_BYTES = 10 * 1024 * 1024
EXCERPT_CHARS = 140; LIST_PAGE_SIZE = 20; STAFF_PAGE_SIZE = 25
REDACTED_PLACEHOLDER = "[removed by a moderator]"    # 24 chars: satisfies description >= 10 and location text >= 5
DRAFT_MAX_AGE = timedelta(hours=24)

# core/limits.py  (WP-001; read by the body-size middleware and the upload handler)
BODY_CAP_DETAILS = 32 * 1024 * 1024; BODY_CAP_DEFAULT = 1 * 1024 * 1024
UPLOAD_TOTAL_CAP = 32 * 1024 * 1024; MAX_FILES_PER_REQUEST = 10; MAX_FIELDS_PER_REQUEST = 200

# reports/domain/lifecycle.py
ALLOWED_TRANSITIONS: Mapping[ReportStatus, frozenset[ReportStatus]]
def check_transition(from_status: ReportStatus, to_status: ReportStatus) -> None   # raises TransitionNotAllowed
def allowed_next(status: ReportStatus) -> list[ReportStatus]                       # generic /status targets only
def public_label(status: ReportStatus, closure_reason: ClosureReason | None) -> str   # lazy-translated
def shows_disclaimer(status: ReportStatus) -> bool                                 # APPROVED, IN_PROGRESS
def open311_status(status: ReportStatus) -> Literal["open", "closed"] | None

# reports/domain/references.py
ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
def new_reference() -> str            # 12 symbols, secrets.choice
def new_public_id() -> str            # 10 symbols
def normalise_reference(raw: str) -> str | None   # upper-case, strip spaces and dashes; None if not 12 valid symbols
def format_reference(ref: str) -> str             # "XXXX-XXXX-XXXX"

# geo/__init__.py
def is_in_service_area(lat: Decimal, lng: Decimal) -> bool
def round_public(lat: Decimal, lng: Decimal) -> tuple[Decimal, Decimal]   # 3 decimals, ROUND_HALF_EVEN
MAP_DEFAULT_CENTER: tuple[float, float]; MAP_DEFAULT_ZOOM: int            # from settings
```

### 9.3 Shared services and selectors (WP-003 unless stated)

```python
# core/throttle.py  (key composition and limits per scope: ADR-008)
class ThrottleScope(StrEnum): SUBMIT, LOOKUP, DRAFT, UPLOAD, SIGNIN_IP, SIGNIN_ACCT, SIGNIN_LOCK, SIGNIN_ACCT_ALL
    # codes stored by core.models (WP-002)
@dataclass class ThrottleResult: allowed: bool; retry_after_seconds: int; count: int
def network_of(request: HttpRequest) -> str          # REMOTE_ADDR, or XFF per TRUSTED_PROXY_HOPS; IPv6 /64. Never logged
def hit(scope: ThrottleScope, request: HttpRequest, *, subject: str | None = None, amount: int = 1,
        now: datetime | None = None) -> ThrottleResult
    # counts `amount` and reports whether the count is still within the limit.
    # `subject` (lower(trim(email))) is required for SIGNIN_ACCT and SIGNIN_ACCT_ALL, refused for others
def is_locked(request: HttpRequest, *, subject: str, now: datetime | None = None) -> bool   # SIGNIN_LOCK active
def lock(request: HttpRequest, *, subject: str, now: datetime | None = None) -> None        # writes SIGNIN_LOCK
def reset(scope: ThrottleScope, request: HttpRequest, *, subject: str | None = None) -> None # e.g. SIGNIN_ACCT on success
def purge_older_than(cutoff: datetime) -> int

# catalog/selectors.py
@dataclass class CategoryView: code: str; name: str; description: str; emergency_hint: str | None; is_active: bool
@dataclass class SiteText: key: str; value: str; last_verified_on: date | None
def active_categories(lang: str) -> list[CategoryView]           # ordered (is_fallback, sort_order, id)
def category_by_code(code: str, lang: str) -> CategoryView | None
def category_name(category_id: int, lang: str) -> str
def site_text(key: str, lang: str) -> SiteText                   # lang, then en, then built-in default; never empty for safety keys
def retention_months() -> int     # app_settings value once an admin saved it (updated_by_id set), else RETENTION_MONTHS_DEFAULT

# reports/services/events.py
@dataclass class Actor:
    type: ActorType; staff_id: int | None = None
    @classmethod def reporter(cls) -> "Actor"; @classmethod def system(cls) -> "Actor"
    @classmethod def staff(cls, user: StaffUser) -> "Actor"
def record_event(report_id: int, *, event_type: ReportEventType, actor: Actor, now: datetime,
                 from_status: ReportStatus | None = None, to_status: ReportStatus | None = None,
                 reason_code: str | None = None, public_note: str | None = None,
                 details: Mapping[str, str | int] | None = None) -> None
    # raises ValueError for a details key outside the allow-list (data-model 4.5)

# reports/signals.py   (sent via transaction.on_commit by the services)
report_submitted = Signal()        # kwargs: report_id: int
report_status_changed = Signal()   # kwargs: report_id, from_status, to_status, public_note: str | None

# reports/selectors/public.py   (the privacy firewall, section 7.1)
@dataclass class PublicHistoryEntry: occurred_at: datetime; label: str; public_note: str | None
@dataclass class PublicLink: public_id: str; label: str
@dataclass class PublicReportCard: public_id: str; category: str; status: ReportStatus; label: str; excerpt: str; submitted_at: datetime
@dataclass class PublicReport:
    report_pk: int                      # internal; for photos.selectors only, never rendered
    public_id: str; category: str; status: ReportStatus; label: str; shows_disclaimer: bool
    description: str; location_text: str | None; public_lat: Decimal; public_lng: Decimal
    submitted_at: datetime; noticed_on: date | None; history: list[PublicHistoryEntry]
    duplicate_of: PublicLink | None; duplicates_count: int; anonymised: bool
@dataclass class PublicPage: items: list[PublicReportCard]; page: int; pages: int; total: int; any_disclaimer: bool
@dataclass class MapPoints: total: int; shown: int; capped: bool; points: list[dict[str, object]]   # MapPoint shape, section 6
@dataclass class LookupResult:
    state: Literal["awaiting", "rejected", "published"]; category: str; submitted_at: datetime
    label: str; shows_disclaimer: bool; rejection_reason_label: str | None; is_emergency_rejection: bool
    history: list[PublicHistoryEntry]; public_id: str | None; duplicate_of: PublicLink | None
StatusGroup = Literal["open", "done", "all"]
def list_published(lang: str, page: int, *, categories: Sequence[str] = (), status_group: StatusGroup = "all") -> PublicPage
def map_points(lang: str, *, categories: Sequence[str] = (), status_group: StatusGroup = "all", cap: int) -> MapPoints
def get_published(public_id: str, lang: str) -> PublicReport | None
def lookup(reference: str, lang: str) -> LookupResult | None      # reference already normalised
```

### 9.4 Photos (WP-005)

```python
# photos/services.py
# photos/upload.py  (WP-001 stub = plain pass-through; WP-005 builds it)
class CappedUploadHandler(FileUploadHandler): ...   # StopUpload past UPLOAD_TOTAL_CAP; SkipFile per file > PHOTO_MAX_BYTES,
                                                    # skipped names exposed as request.upload_skipped: list[str]

# photos/services.py
TOKEN_RE = re.compile(r"^[0-9a-f]{32}$")
@dataclass class StagedPhoto: token: str; original_name: str; width: int; height: int; byte_size: int
def is_valid_token(token: str) -> bool                                # format only; callers also check draft membership
def process_upload(file: UploadedFile) -> StagedPhoto                 # raises PhotoTooLarge, PhotoTypeNotAllowed, StagingFull;
                                                                      # decode inside the PHOTO_CONCURRENCY semaphore
def process_image_bytes(data: bytes, name: str) -> StagedPhoto        # same pipeline; used by seed_demo
def discard_staged(token: str) -> None                                # no-op for an invalid token; never builds a path from it
def staged_thumbnail_path(token: str) -> Path | None                  # None if invalid, unknown or expired
    # Rule (SEC-006): wizard calls discard_staged / staged_thumbnail_path only with a token that is in
    # session["draft"]["photos"]; photos.storage asserts every path resolves inside its root
def attach_staged(report_id: int, staged: Sequence[StagedPhoto]) -> None   # inside the caller's transaction; moves files on commit
def set_decision(report_id: int, photo_id: int, decision: PhotoDecision, actor_id: int, now: datetime) -> int  # returns position
def delete_for_report(report_id: int) -> int                          # rows + files (files after commit)
def purge_staging(older_than: datetime) -> int
def sweep_orphans(older_than: datetime) -> int

# photos/selectors.py
@dataclass class PhotoView: id: int; public_id: str; position: int; decision: PhotoDecision; width: int; height: int
def public_photos(report_pk: int) -> list[PhotoView]       # APPROVED only; caller already checked the report is public
def staff_photos(report_id: int) -> list[PhotoView]
def undecided_count(report_id: int) -> int
def photo_count(report_id: int) -> int
```

### 9.5 Report services (one module per WP)

```python
# reports/services/submission.py  (WP-007)
@dataclass class SubmissionData:
    category_code: str; description: str; location_text: str | None
    lat: Decimal | None; lng: Decimal | None; noticed_on: date | None
    language: str; reporter_email: str | None
@dataclass class SubmitResult: reference: str; created: bool
def submit_report(data: SubmissionData, staged_photos: Sequence[StagedPhoto], submission_token: str,
                  *, now: datetime | None = None) -> SubmitResult
    # validates again (InvalidInput), generates reference and public id, computes the public point,
    # inserts report + photos + SUBMITTED event in one transaction, sends report_submitted on commit

# reports/services/events.py  (WP-003)
@dataclass class Expected: status: ReportStatus; changed_at: datetime    # from the hidden form fields (ADR-012)

# reports/services/moderation.py  (WP-012)
def approve_report(report_id: int, actor: Actor, expected: Expected,
                   public_note: str | None = None, *, now: datetime | None = None) -> None
def reject_report(report_id: int, actor: Actor, expected: Expected, reason: RejectionReason,
                  duplicate_reference: str | None = None, public_note: str | None = None, *, now=None) -> None
def decide_photo(report_id: int, photo_id: int, decision: PhotoDecision, actor: Actor, *, now=None) -> None

# reports/services/editing.py  (WP-013)
def redact_description(report_id: int, new_text: str, actor: Actor, *, now=None) -> None
def redact_location_text(report_id: int, new_text: str | None, actor: Actor, *, now=None) -> None
    # None/empty: NULL if the report has a map point, else REDACTED_PLACEHOLDER; ReportLocked if anonymised
def change_category(report_id: int, category_code: str, actor: Actor, *, now=None) -> None
def set_location(report_id: int, lat: Decimal, lng: Decimal, actor: Actor, *, now=None) -> None   # ReportLocked if anonymised

# reports/services/status.py  (WP-013)
def change_status(report_id: int, actor: Actor, expected: Expected, to_status: ReportStatus,
                  closure_reason: ClosureReason | None = None, duplicate_reference: str | None = None,
                  public_note: str | None = None, *, now=None) -> None

# reports/services/teamwork.py  (WP-018, SHOULD)
def assign(report_id: int, assignee_id: int | None, actor: Actor, *, now=None) -> None
def add_internal_note(report_id: int, body: str, actor: Actor, *, now=None) -> None
def reopen(report_id: int, actor: Actor, expected: Expected, public_note: str, *, now=None) -> None
    # clears closure_reason and duplicate_of_id
def reverse_rejection(report_id: int, actor: Actor, expected: Expected, internal_note: str,
                      public_note: str | None = None, *, now=None) -> None
    # clears rejection_reason and duplicate_of_id

# reports/services/contact.py  (WP-016, SHOULD)
def remove_email(report_id: int, *, now=None) -> bool          # writes EMAIL_REMOVED; False if none stored

# reports/selectors/staff.py  (WP-012; stub with queue_count() from WP-001)
def queue_count() -> int
def queue(page: int) -> Page[StaffQueueRow]                    # SUBMITTED, oldest first
def staff_report(report_id: int) -> StaffReport | None         # includes masked email ("m•••@example.org"), exact point
def history(report_id: int) -> list[StaffHistoryEntry]         # every event, actor names kept for inactive staff
```

Every service: one `transaction.atomic()` (requests are **not** wrapped: `ATOMIC_REQUESTS=False`, ADR-003), writes its event(s), raises the errors in 9.1, sends signals on commit. Status-changing services update `WHERE status = expected.status AND status_changed_at = expected.changed_at`, set `status_changed_at = now`, and raise `ConcurrentChange` when 0 rows match. An `IntegrityError` from the "published needs a map point" CHECK is mapped to `PublishPreconditionFailed("no_map_point")`.

### 9.6 Staff, retention, notifications

```python
# staff/decorators.py (WP-001)
def staff_required(view): ...     # no session -> 302 sign-in; inactive -> flush + 302; sets view.staff_access = "staff"
def admin_required(view): ...     # staff_required + role ADMIN, else 403 page; sets view.staff_access = "admin"
    # The deny-by-default test builds its URL list from the resolver and asserts the marker on every /staff/ view (SR-070, SR-071)

# staff/services/accounts.py (WP-011)
def create_account(name: str, email: str, role: StaffRole, password: str, actor_id: int | None, *, now=None) -> int
def update_account(account_id: int, name: str, email: str, role: StaffRole, actor_id: int, *, now=None) -> None
def deactivate(account_id: int, actor_id: int, *, now=None) -> None     # LastAdministratorError
def reactivate(account_id: int, actor_id: int, *, now=None) -> None
def change_own_password(account_id: int, current: str, new: str, *, now=None) -> None

# reports/services/retention.py (WP-014): the only code that anonymises or deletes reports
def process_retention_batch(cutoff: datetime, *, now: datetime, limit: int = 100) -> tuple[int, int, list[int]]
    # returns (anonymised, deleted, report_ids whose photos must be removed); ONE IMMEDIATE transaction that
    # selects (submitted_at < cutoff AND anonymised_at IS NULL) and acts, with the re-checks in ADR-013 step 4-5
def count_candidates(cutoff: datetime) -> tuple[int, int]             # (would_anonymise, would_delete); read-only
def clear_old_submission_tokens(older_than: datetime) -> int

# retention/services.py (WP-014): orchestration, run records, photo deletion through photos.services
@dataclass class RetentionResult: run_id: int | None; anonymised: int; deleted: int; skipped: bool
def run_retention(*, now: datetime | None = None, trigger: RetentionTrigger, actor_id: int | None = None) -> RetentionResult
def preview(months: int, *, now: datetime | None = None) -> tuple[int, int]   # counts for a period; used by WP-019
def housekeeping(*, now: datetime | None = None) -> dict[str, int]    # counts per task, incl. the WAL checkpoint

# notifications/receivers.py (WP-016, SHOULD): connected only when FEATURE_EMAIL_UPDATES is true
def on_report_submitted(sender, report_id: int, **kwargs) -> None
def on_report_status_changed(sender, report_id: int, from_status, to_status, public_note, **kwargs) -> None
```

## 10. Session draft structure (`session["draft"]`, ADR-006)

```python
{
  "v": 1,
  "created_at": "2026-12-08T15:04:05Z",     # UTC; drives MIN_SUBMIT_SECONDS and the 24 h expiry
  "check_passed": False,
  "category": "pothole" | None,              # category code
  "lat": "25.774123" | None, "lng": "-80.193512" | None,   # strings, 6 decimals
  "location_source": "map" | "device" | "keyboard" | None,
  "location_text": str | None,
  "description": str | None,
  "noticed_on": "2026-12-01" | None,
  "email": str | None,                       # only when FEATURE_EMAIL_UPDATES
  "photos": [ {"token": "<uuid4 hex: 32 lower-case hex>", "name": "IMG_0042.jpg", "width": 2048, "height": 1536, "bytes": 812345} ],
  "submission_token": "<token_urlsafe(32)>",
}
session["last_reference"] = "K7QM4TXP9WDR"   # for /report/done only; removed when a new draft starts
```

Owned by `wizard/draft.py` (WP-006). Only `wizard` reads or writes these keys. Rules:

- **Token validation (SEC-006, SR-096):** `wizard.draft.owned_token(session, token) -> str | None` returns the token only if it matches `^[0-9a-f]{32}$` **and** is in `draft["photos"]`. `remove_photo` and the draft thumbnail view (`wizard.views_details.draft_thumbnail`, WP-007) call `photos.services` only with a token that passed it; otherwise 404 or ignored, with no file-system call.
- **Age (SR-056):** a draft with `now > created_at + 24 h` is discarded by `wizard.draft.load()`, whatever the session's expiry.
- Session expiry for public sessions: `SESSION_COOKIE_AGE` 24 h; the draft is deleted at submit or cancel.

## 11. Configuration (environment variables)

Parsed and validated once in `config/env.py` (WP-001). Each value comes from the process environment first, then (secrets only) from `DATA_DIR/.secrets.env`, which `python -m incident_reporting.bootstrap` writes on first start (ADR-004). Start-up fails with a clear message that **never echoes the value** on a missing or invalid value, on a placeholder (`change-me...`) or short secret, or on `SECRET_KEY == THROTTLE_HMAC_KEY` (SR-010, SR-011). `.env.example` (WP-004) lists every app variable with placeholders and **no password lines** (SR-020). A fresh clone needs no `.env` at all.

| Variable | Default | Rule / use |
|---|---|---|
| `SECRET_KEY` | generated on first start if unset | >= 50 chars; signing, sessions, unsubscribe tokens |
| `THROTTLE_HMAC_KEY` | generated on first start if unset | >= 32 chars; different from `SECRET_KEY` (ADR-008) |
| `DEBUG` | `false` | Start-up refuses `true` outside the pytest settings (SR-012) |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | Comma list; `*` refused. `USE_X_FORWARDED_HOST=False`; absolute URLs only from `SITE_BASE_URL`, never `request.get_host()` (SR-013) |
| `SITE_BASE_URL` | `http://localhost:8000` | Absolute links in emails; its origin is the only `CSRF_TRUSTED_ORIGINS` entry |
| `COOKIE_SECURE` | `false` | `Secure` cookies + HSTS when true |
| `DATA_DIR` | `/data` | DB at `DATA_DIR/db.sqlite3`, media at `DATA_DIR/media`, generated secrets at `DATA_DIR/.secrets.env`, demo logins at `DATA_DIR/demo-credentials.txt` (both 0600) |
| `LOG_LEVEL` | `INFO` | |
| `APP_LANGUAGES` | `en:English,es:Español` | ADR-011 |
| `DEMO_MODE` | `true` | Seeding on start + `footer.demo` label (ADR-004). `false` is refused unless `COOKIE_SECURE=true`, and while an active `seed_demo` account exists (SEC-013) |
| `STAFF_AREA_ENABLED` | `true` | `false`: every `/staff/*` route returns 404 (LAN override, SEC-007) |
| `TRUSTED_PROXY_HOPS` | `0` | 0-5. 0: `X-Forwarded-For` ignored, network = `REMOTE_ADDR`. n: the n-th address from the right of `X-Forwarded-For` (ADR-008, SR-016) |
| `FEATURE_PHOTOS` | `true` | Photo input in step 3 (coupling with STORY-022) |
| `FEATURE_EMAIL_UPDATES` | `false` | Email field + notifications (ADR-014) |
| `MAP_TILE_URL` | `https://tile.openstreetmap.org/{z}/{x}/{y}.png` | Also drives CSP `img-src` |
| `MAP_TILE_ATTRIBUTION` | `&copy; OpenStreetMap contributors` | Always shown |
| `MAP_MARKER_CAP` | `200` | 50-1000 (ADR-009) |
| `MAP_DEFAULT_CENTER` | `25.76,-80.19` | Display only |
| `MAP_DEFAULT_ZOOM` | `10` | 8-16 |
| `SUBMIT_LIMIT_PER_HOUR` | `5` | ADR-008 |
| `LOOKUP_LIMIT_PER_10_MIN` | `20` | ADR-008 |
| `DRAFT_LIMIT_PER_HOUR` | `60` | New drafts per network (SEC-010) |
| `UPLOAD_LIMIT_PER_HOUR` | `30` | Photo files per network, counted before decoding (SEC-002) |
| `SIGNIN_LIMIT_PER_15_MIN` | `20` | `SIGNIN_IP` (ADR-005) |
| `LOCKOUT_THRESHOLD` / `LOCKOUT_MINUTES` | `5` / `15` | Failures per (email, network) and lock length (REQ-113, ADR-005 option B) |
| `SIGNIN_ALERT_PER_DAY` | `50` | Cross-network failures per email that trigger `signin_attack_suspected` (no lock) |
| `MIN_SUBMIT_SECONDS` | `5` | ADR-008 |
| `PHOTO_MAX_PIXELS` | `20000000` | Checked before decode (ADR-007); lowered from 50 MP by SEC-021 |
| `PHOTO_CONCURRENCY` / `PASSWORD_HASH_CONCURRENCY` | `1` / `2` | Process-wide semaphores (SR-094); photo default lowered from 2 by SEC-021 |
| `STAGING_MAX_BYTES` | `1073741824` (1 GiB) | Staging quota; above it new photos get 503 |
| `STAFF_IDLE_MINUTES` / `STAFF_ABSOLUTE_HOURS` | `30` / `12` | REQ-113 |
| `RETENTION_MONTHS_DEFAULT` | `12` | 1-12. Effective retention period until an administrator saves one (data-model 4.3). Never read by migrations |
| `HOUSEKEEPING_INTERVAL_SECONDS` | `3600` | 60-86400. Worker heartbeat must be younger than twice this value |
| `EMAIL_HOST` / `EMAIL_PORT` / `EMAIL_FROM` | `mailpit` / `1025` / `noreply@example.org` | ADR-014 |
| `DEMO_ADMIN_EMAIL`, `DEMO_MODERATOR1_EMAIL`, `DEMO_MODERATOR2_EMAIL` | `admin@example.org`, `moderator1@example.org`, `moderator2@example.org` | Must be on `example.org`. **There are no password variables**: demo passwords are generated per install into `DATA_DIR/demo-credentials.txt` and shown only by `show_demo_credentials` (PM decision, SEC-008) |

**Compose-only variables** (read by `compose.yaml`, never by the app; listed in `.env.example`, ops review issue 11):

| Variable | Default | Use |
|---|---|---|
| `WEB_BIND` | `127.0.0.1` | Host address for the web port. The LAN override sets `0.0.0.0` together with `STAFF_AREA_ENABLED=false` |
| `WEB_PORT` | `8000` | Host port |
| `COMPOSE_PROFILES` | empty | `email` starts Mailpit (set together with `FEATURE_EMAIL_UPDATES=true` by WP-016) |

Fixed in code (not env): `TIME_ZONE = "America/New_York"`, `USE_TZ = True`, `LANGUAGE_CODE = "en"`, `ATOMIC_REQUESTS = False`, the request-size constants (`core/limits.py`), `FILE_UPLOAD_HANDLERS` and `FILE_UPLOAD_MAX_MEMORY_SIZE = 32 MiB`, `DATA_UPLOAD_MAX_NUMBER_FILES = 10`, `DATA_UPLOAD_MAX_NUMBER_FIELDS = 200`, `DATA_UPLOAD_MAX_MEMORY_SIZE = 1 MiB`, `SESSION_SERIALIZER` JSON, `CSRF_COOKIE_HTTPONLY = True`, `PASSWORD_HASHERS[0]` Argon2.

## 12. Email contract (SHOULD, WP-016)

| Email | Trigger | Subject / body | Must contain | Must not contain |
|---|---|---|---|---|
| Confirmation | `report_submitted`, email present | ui-spec 6.12 "Confirmation" | Reference (formatted), `/lookup` link, review sentence, official-channel text, 911 line, unsubscribe line, demo line if `DEMO_MODE` | Response time, exact location |
| Status update | `report_status_changed`, email present | ui-spec 6.12 "Update" | New public label, public note if any, **`report.disclaimer`**, `/lookup` link, unsubscribe line, demo line if `DEMO_MODE` | Internal note, staff name, exact location, response time |

Language: `report.language`. Plain text, UTF-8. From: `EMAIL_FROM`. Failure: log `notification_failed` with `report_id` only.

## 13. Management commands (`python -m incident_reporting <command>`)

| Command | WP | Contract |
|---|---|---|
| `seed_demo [--if-empty] [--perf N] [--include-expired]` | 015 | Refuses to run unless `DEMO_MODE=true`. Staff passwords from `DATA_DIR/demo-credentials.txt` (never env, never printed). `--if-empty`: no-op when any report exists. Content from a deterministic random seed; references and public ids from `secrets`. Old reports are dated inside the cutoff; `--include-expired` adds reports older than it. `--perf` runs in one outer `atomic()`. Exit 0 on success |
| `run_retention [--now ISO8601]` | 014 | Runs ADR-013 once (trigger `MANUAL` when started by an admin page, `AUTO` from the worker; this command uses `AUTO`). Prints a one-line JSON summary |
| `run_worker [--once]` | 014 | The housekeeping loop (ADR-013). Touches `/tmp/worker.heartbeat` after each cycle and every 60 s while sleeping. Handles SIGTERM between tasks |
| `check_translations [--strict]` | 001 | Lists untranslated entries per non-English language; `--strict` exits 1 when any exist |
| `show_demo_credentials` | 001 | Prints the demo logins from `DATA_DIR/demo-credentials.txt` to the caller's stdout (used through `docker compose exec`, so they never reach the container log). Exit 1 with a message when the file does not exist or `DEMO_MODE=false` |
| `python -m incident_reporting.bootstrap` (module, not a Django command) | 001 | Run first by the web entrypoint; imports no Django. Writes missing secrets to `DATA_DIR/.secrets.env` and, in demo mode, missing demo passwords to `DATA_DIR/demo-credentials.txt` (mode 0600, created atomically, never overwritten). Prints nothing secret |

Stubs of `seed_demo`, `run_retention` and `run_worker` exist from WP-001. The `seed_demo` and `run_retention` stubs exit 0 with "not built yet". The `run_worker` stub sleeps in a loop and touches the heartbeat file, so the worker container stays healthy before WP-014.

## 14. Headers, caching and log events

Global set (every HTML response unless stated; SR-030 to SR-035):

| Header | Value |
|---|---|
| `Content-Security-Policy` | `default-src 'self'; img-src 'self' data: <tile origin>; script-src 'self'; style-src 'self'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; form-action 'self'; base-uri 'none'`. `<tile origin>` = scheme and host from `MAP_TILE_URL` (the `{s}` subdomains of that host only). No `unsafe-inline`, no `unsafe-eval` |
| `X-Content-Type-Options` | `nosniff` on **every** response (HTML, JSON, images, static) |
| `X-Frame-Options` | `DENY` |
| `Cross-Origin-Opener-Policy` | `same-origin` |
| `Permissions-Policy` | `geolocation=(self), camera=(), microphone=(), payment=(), usb=()` |
| `Referrer-Policy` | `strict-origin-when-cross-origin`, except the groups below |
| `Strict-Transport-Security` | `max-age=31536000` (no `preload`), only when `COOKIE_SECURE=true` |
| CORS | No route sends `Access-Control-Allow-Origin` |

| Route group | Headers in addition to the global set |
|---|---|
| `/report/*`, `/lookup`, `/staff/*`, `/unsubscribe/*`, staff and draft photos | `Cache-Control: no-store` |
| Public photos, map-points API | `Cache-Control: no-cache` |
| `/lookup`, `/staff/*`, `/unsubscribe/*` | `Referrer-Policy: no-referrer` |
| Map pages (`/report/where`, `/reports`, `/reports/<id>`, staff report detail) | `Referrer-Policy: strict-origin-when-cross-origin` (tile policy) |
| Photos | `Cross-Origin-Resource-Policy: same-origin` |

Logging rules (SEC-009, SR-120 to SR-124): the JSON formatter and `PiiScrubFilter` are attached to the **handler**, so records from root, `django`, `django.request`, `django.security.*`, `django.db.backends` (WARNING), `gunicorn.error` and `py.warnings` all pass through it. Dropped keys: `email`, `reporter_email`, `description`, `lat`, `lng`, `location_text`, `note`, `body`, `public_note`, `internal_note`, `reason`, `reference`, `duplicate_reference`, `password`, `current_password`, `new_password`, `new_password_confirm`, `password_confirm`, `token`, `submission_token`, `website`, `name`, `csrfmiddlewaretoken`, `sid`, `cookie`, `authorization`, `next`, `remote_addr`, `ip`. Masked anywhere in a message: email-like strings, references (`[2-9A-HJ-NP-Z]{4}-?[2-9A-HJ-NP-Z]{4}-?[2-9A-HJ-NP-Z]{4}`), coordinates (`-?\d{1,3}\.\d{4,}`), IPv4 and IPv6. The request field is the URL **name** (for example `wizard:draft_thumb`), never the raw path, and no query strings anywhere. Exceptions are logged with type, module and line and a scrubbed message; no frame locals, no request body.

Log events (JSON lines; never email, IP, reference, description, coordinates or note text):

| Event | Level | Fields |
|---|---|---|
| `report_submitted` | info | `report_id`, `photo_count` |
| `report_status_changed` | info | `report_id`, `from_status`, `to_status`, `staff_id` |
| `report_edited` | info | `report_id`, `field`, `staff_id` |
| `signin_succeeded` / `signin_failed` / `signin_locked` | info / warning / warning | `staff_id` (null for unknown email) |
| `signin_attack_suspected` | warning | `staff_id` (null for unknown email) |
| `permission_denied` | warning | `staff_id`, `route` (URL name) |
| `rate_limited` | warning | `scope` |
| `request_too_large` | warning | `route`, `status` (411 or 413) |
| `secrets_generated` | info | `names` (which secrets were generated, never values) |
| `wal_checkpoint` | info / warning (busy) | `busy`, `log_frames`, `checkpointed_frames` |
| `honeypot_triggered` | info | - |
| `retention_run` | info | `run_id`, `trigger`, `anonymised`, `deleted`, `status` |
| `housekeeping` | info | counts per task |
| `notification_failed` | warning | `report_id` |
| `translations_missing` | warning | `lang`, `count` |

## 15. Change control

- This contract is frozen when the CEO approves the design (APR, M1). During a build sprint, changes need a software-architect decision, announced through the PM.
- **Pre-approved changes:** the browse/map-points `status` default switches from `all` to `open` when WP-017 is built. Adding a SHOULD/COULD route listed here does not change the contract.
- Additive changes (a new optional field, a new route for a new story) are non-breaking. Renaming or removing anything in sections 2, 4-6 or 9 is breaking and needs an ADR.
- Strings marked **NEW** (`common.too_long`, `details.date.invalid`, `err.413`, `details.photos.limit`, `details.photos.busy`, and the staff messages for duplicate email, password mismatch, wrong current password, anonymised location, missing 911, and the two retention confirm texts) go to the ux-ui-designer to confirm the wording and add the Spanish text to ui-spec 6 (public keys only; staff pages are English). Developers use the English text given here until then.
- Revision 2026-12-08: security, database and ops review changes applied before the freeze (overview section 13). The design is not yet approved, so these are not change requests against a frozen contract.
