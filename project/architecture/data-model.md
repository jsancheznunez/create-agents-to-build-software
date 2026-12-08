---
id: DATA-001
title: Data model (outline for database-engineer refinement)
status: IN_REVIEW
owner: software-architect
updated: 2026-12-08
links: [ARCH-001, CONTRACTS-001, WP-PLAN-001, ADR-003, ADR-005, ADR-006, ADR-007, ADR-008, ADR-011, ADR-012, ADR-013, PRD-001, PROC-001, NFR-001]
---
# Data model

Outline by the software-architect. The **database-engineer refines** types, constraints and indexes and owns the migrations (WP-002). Exception: `staff_users` and `staff_account_events` are created by WP-001 in `staff/migrations/0001_initial.py`, because Django needs the custom user model (`AUTH_USER_MODEL`) in the very first migration; the database-engineer reviews that migration. Anything marked **(DB-ENG)** is an explicit question for that review. Database: SQLite in WAL mode (ADR-003), schema kept portable to PostgreSQL. Django ORM and migrations only; no hand-written schema changes.

Conventions: `snake_case`, plural table names, surrogate `id` (`bigint` identity / Django `BigAutoField`), `created_at` and `updated_at` in UTC on mutable tables, FKs named `<entity>_id`, indexes `idx_<table>__<cols>`. Text limits are enforced by `CHECK (length(col) <= n)` and by forms. Enumerations are stored as short upper-case text codes with a `CHECK (col IN (...))`.

## 1. Entities

| Entity (table) | Purpose | Owner app | Est. rows (demo / 1 yr real use guess) | PII |
|---|---|---|---|---|
| `staff_users` | Staff accounts (custom Django user) | `staff` | 3 / 20 | Yes: name, email |
| `staff_account_events` | Append-only account audit (created, role changed, deactivated, password changed) | `staff` | 10 / 200 | Indirect (staff ids) |
| `categories` | Report categories, order, active flag, Open311 service code | `catalog` | 12 / 15 | No |
| `category_translations` | Name, description, emergency hint per language | `catalog` | 24 / 45 | No |
| `site_texts` | Configurable texts per language (911 banner lines, official channel, 311 hours) with last-verified date | `catalog` | 8 / 12 | No |
| `app_settings` | Singleton row: retention months | `catalog` | 1 | No |
| `reports` | The report: status, category, text, locations, dates, reasons, links | `reports` | 40 (1,000 perf) / 10,000 | Yes: email, exact location, free text |
| `report_events` | Append-only history (audit trail) incl. public status notes | `reports` | 150 / 50,000 | Indirect (staff ids); public notes must not contain PII (BR-09) |
| `report_internal_notes` | Staff-only notes (SHOULD, STORY-027) | `reports` | 10 / 5,000 | Possibly (free text) |
| `photos` | Processed photos and per-photo decision | `photos` | 30 / 15,000 | Yes (image content) |
| `throttle_counters` | Fixed-window rate-limit counters keyed by HMAC of network address | `core` | transient, < 2,000 | Pseudonymous, kept <= 24 h |
| `retention_runs` | Record of each retention run and its counts | `retention` | 1 / 400 | No |
| `django_session` (framework) | Public drafts and staff sessions | Django | transient | Yes: draft text, optional email, kept <= 24 h |

Files on the `appdata` volume (not tables): `/data/media/photos/<2-char prefix>/<uuid>.jpg` and `..._t.jpg` (thumbnail), `/data/media/staging/<uuid>.jpg` (draft photos, <= 24 h).

## 2. ER diagram

```mermaid
erDiagram
  staff_users ||--o{ staff_account_events : "actor / subject"
  staff_users ||--o{ report_events : "actor (nullable)"
  staff_users ||--o{ report_internal_notes : "author"
  staff_users |o--o{ reports : "assignee (SHOULD)"
  staff_users |o--o{ photos : "decided_by"
  staff_users |o--o{ retention_runs : "triggered_by"
  categories ||--|{ category_translations : "has"
  categories ||--o{ reports : "classifies"
  reports ||--o{ report_events : "history"
  reports ||--o{ report_internal_notes : "notes"
  reports ||--o{ photos : "0 to 3"
  reports |o--o{ reports : "duplicate_of"
```

Caption: the persistent entities and their relations. `site_texts`, `app_settings` and `throttle_counters` stand alone.

## 3. Enumerations (codes are stable; labels come from gettext)

| Enum | Codes |
|---|---|
| `ReportStatus` | `SUBMITTED`, `APPROVED`, `REJECTED`, `IN_PROGRESS`, `RESOLVED`, `CLOSED` |
| Published set | `APPROVED`, `IN_PROGRESS`, `RESOLVED`, `CLOSED` |
| `RejectionReason` (BR-04) | `SPAM`, `EMERGENCY`, `OUT_OF_AREA`, `OFFENSIVE`, `PRIVATE_MATTER`, `DUPLICATE`, `UNREMOVABLE_PERSONAL_DATA` |
| `ClosureReason` (BR-05, UQ-04 wording) | `DUPLICATE`, `USE_OFFICIAL_CHANNEL`, `NOT_VERIFIED`, `NO_LONGER_RELEVANT` |
| `PhotoDecision` | `PENDING`, `APPROVED`, `HIDDEN` |
| `StaffRole` | `MODERATOR`, `ADMIN` |
| `ActorType` | `REPORTER`, `STAFF`, `SYSTEM` |
| `ReportEventType` | `SUBMITTED`, `STATUS_CHANGED`, `CATEGORY_CHANGED`, `LOCATION_CHANGED`, `DESCRIPTION_REDACTED`, `LOCATION_TEXT_REDACTED`, `PHOTO_APPROVED`, `PHOTO_HIDDEN`, `ASSIGNED`, `INTERNAL_NOTE_ADDED`, `EMAIL_REMOVED` (unsubscribe), `ANONYMISED_BY_RETENTION` |
| `AccountEventType` | `CREATED`, `UPDATED`, `ROLE_CHANGED`, `DEACTIVATED`, `REACTIVATED`, `PASSWORD_CHANGED`, `PASSWORD_SET_BY_ADMIN` |
| `ThrottleScope` | `SUBMIT`, `LOOKUP`, `SIGNIN_IP` |
| `RetentionTrigger` | `AUTO`, `MANUAL` |
| Language codes | `en`, `es` (from `APP_LANGUAGES`; `ht` later without schema change) |

## 4. Tables (outline)

### 4.1 `staff_users` (Django `AbstractBaseUser`, `AUTH_USER_MODEL = "staff.StaffUser"`)

| Column | Type | Null | Default | Constraint / note |
|---|---|---|---|---|
| id | bigint PK | no | identity | |
| email | text | no | | `UNIQUE` on lower(email) (store lower-cased); <= 254; login identifier |
| name | text | no | | 1-100 chars; shown in history |
| role | text | no | `MODERATOR` | `CHECK IN ('MODERATOR','ADMIN')` |
| password | text | no | | Django hash string (Argon2id) |
| is_active | bool | no | true | Deactivation, never delete (history keeps the name, STORY-025 AC4) |
| failed_login_count | int | no | 0 | Reset on success |
| first_failed_login_at | timestamptz | yes | | Start of the 15-min failure window |
| locked_until | timestamptz | yes | | Lockout end (REQ-113) |
| last_login | timestamptz | yes | | Django field |
| password_changed_at | timestamptz | yes | | |
| created_at, updated_at | timestamptz | no | now | |

Rule (app level, in a transaction): at least one row with `role='ADMIN' AND is_active` must remain (STORY-031 AC4). No Django `is_staff`/`is_superuser`/permissions tables are used for authorisation (no `PermissionsMixin`) **(DB-ENG: confirm no auth_permission dependency is needed)**.

### 4.2 `categories` and `category_translations`

`categories`

| Column | Type | Null | Default | Constraint / note |
|---|---|---|---|---|
| id | bigint PK | no | | |
| code | text | no | | `UNIQUE`, slug `[a-z0-9_]{2,40}` (e.g. `pothole`); also the Open311 `service_code` |
| sort_order | int | no | 100 | UQ-06 |
| is_fallback | bool | no | false | "Other": always sorted last. At most one row true (partial unique index or app rule) |
| is_active | bool | no | true | At least one active (STORY-032 AC4, app rule) |
| created_at, updated_at | timestamptz | no | now | |

Ordering everywhere: `ORDER BY is_fallback, sort_order, id`.

`category_translations`

| Column | Type | Null | Constraint / note |
|---|---|---|---|
| id | bigint PK | no | |
| category_id | FK categories | no | `ON DELETE CASCADE` (categories are never deleted in practice, only deactivated) |
| lang | text | no | `CHECK (length(lang) BETWEEN 2 AND 8)` |
| name | text | no | 1-80 |
| description | text | no | 0-200 |
| emergency_hint | text | yes | 0-250 |

`UNIQUE (category_id, lang)`. Name uniqueness among *active* categories per language is an app rule (STORY-032 AC3). English row required for every category; Spanish required by the admin form (REQ-144). Seeded by a data migration with the 12 categories of PRD 7.2 and ui-spec 6.4.

### 4.3 `site_texts` and `app_settings`

`site_texts`: `id`, `key` (`emergency_line1`, `emergency_line2`, `official_channel`, `hours_311`), `lang`, `value` (1-1000, required for the first three keys), `last_verified_on` date null, `updated_at`, `updated_by_id` FK staff_users null `ON DELETE PROTECT`. `UNIQUE (key, lang)`. Seeded with ui-spec 6.1 texts. Read through `catalog.selectors.site_text(key, lang)` with fallback: requested language, then `en`, then the built-in gettext default (the page never renders without the 911 text, ui-spec 3.1).

`app_settings`: singleton (`id = 1`, `CHECK (id = 1)`), `retention_months` int `CHECK (retention_months BETWEEN 1 AND 12)` default 12 (from env `RETENTION_MONTHS_DEFAULT` at seed), `updated_at`, `updated_by_id`.

### 4.4 `reports`

| Column | Type | Null | Default | Constraint / note | PII class |
|---|---|---|---|---|---|
| id | bigint PK | no | | Staff URLs use it | - |
| reference | text(12) | no | | `UNIQUE`; 12 symbols of `23456789ABCDEFGHJKLMNPQRSTUVWXYZ`, stored without dashes (ADR-006); Open311 `service_request_id` | Bearer secret (not personal) |
| public_id | text(10) | no | | `UNIQUE`; same alphabet; public page URL | Public |
| status | text | no | `SUBMITTED` | `CHECK IN (6 codes)` | - |
| category_id | FK categories | no | | `ON DELETE PROTECT` | - |
| description | text | no | | 10-2000 after trim; replaced on redaction (old text not kept) | Free text (may contain PII until moderated) |
| location_text | text | yes | | 5-300 when present | Free text |
| lat, lng | decimal(9,6) | yes | | Exact point. Both null or both set. NULL after retention anonymisation | **Personal (exact location)** |
| public_lat, public_lng | decimal(8,3) | yes | | Rounded point (ADR-009), computed whenever `lat`/`lng` change. Both null or both set. Required when status is published | Public |
| noticed_on | date | yes | | Not in the future (checked at submit) | - |
| submitted_at | timestamptz | no | now | Retention clock (BR-07); Open311 `requested_datetime` | - |
| language | text | no | | Language used to submit (`en`/`es`), for emails and staff display | Low |
| reporter_email | text | yes | | <= 254; NULL when not given, after unsubscribe, after retention. Only present when `FEATURE_EMAIL_UPDATES` | **Personal** |
| rejection_reason | text | yes | | `CHECK ((status = 'REJECTED') = (rejection_reason IS NOT NULL))`. The reversal REJECTED to APPROVED (STORY-030) clears it in the same update | - |
| closure_reason | text | yes | | `CHECK ((status = 'CLOSED') = (closure_reason IS NOT NULL))` (cleared on reopen) | - |
| duplicate_of_id | FK reports | yes | | `ON DELETE SET NULL`; required when reason is `DUPLICATE` (app rule); not self (CHECK `duplicate_of_id <> id`) | - |
| assignee_id | FK staff_users | yes | | SHOULD; `ON DELETE PROTECT` (staff never deleted) | - |
| published_at | timestamptz | yes | | First approval | - |
| status_changed_at | timestamptz | no | now | Last status change (for ordering and "already reviewed at") | - |
| anonymised_at | timestamptz | yes | | Set by retention; drives "Photos removed after the retention period." | - |
| submission_token_hash | text(64) | yes | | `UNIQUE`; SHA-256 of the draft's submission token; cleared after 24 h (ADR-006) | - |
| created_at, updated_at | timestamptz | no | now | | - |

Integrity checks (target set; DB-ENG finalises):
- `CHECK ((lat IS NULL) = (lng IS NULL))`, same for `public_lat/public_lng`.
- `CHECK (lat IS NOT NULL OR location_text IS NOT NULL OR anonymised_at IS NOT NULL)` (G2: every report has a location at submission).
- `CHECK (status NOT IN ('APPROVED','IN_PROGRESS','RESOLVED','CLOSED') OR public_lat IS NOT NULL)` (G2: every published report has a map point).
- Ranges: `lat BETWEEN 24 AND 27`, `lng BETWEEN -82 AND -79` as a coarse sanity check; the polygon check is in code.

Open311 GeoReport v2 mirror (RES-001; mapping, not column renames):

| Open311 field | Source |
|---|---|
| `service_request_id` | `reference` (but only exposed to the reporter; a public feed would use `public_id`) |
| `service_code` / `service_name` | `categories.code` / translation `name` |
| `description` | `description` (moderated) |
| `lat` / `long` | `public_lat` / `public_lng` (never the exact point) |
| `address_string` | `location_text` |
| `requested_datetime` / `updated_datetime` | `submitted_at` / `status_changed_at` |
| `status` | derived: `APPROVED`, `IN_PROGRESS` -> `open`; `RESOLVED`, `CLOSED` -> `closed` |
| `media_url` | first approved photo URL |

### 4.5 `report_events` (append-only)

| Column | Type | Null | Note |
|---|---|---|---|
| id | bigint PK | no | |
| report_id | FK reports | no | `ON DELETE CASCADE` (retention deletes history of deleted reports, STORY-034 AC2) |
| occurred_at | timestamptz | no | |
| actor_type | text | no | `REPORTER`, `STAFF`, `SYSTEM` |
| actor_id | FK staff_users | yes | Required when `actor_type='STAFF'`; `ON DELETE PROTECT` |
| event_type | text | no | `ReportEventType` |
| from_status, to_status | text | yes | For `SUBMITTED` (to only) and `STATUS_CHANGED` |
| reason_code | text | yes | Rejection or closure reason code |
| public_note | text | yes | <= 500; shown in public history and lookup only for `STATUS_CHANGED` to a published status, and for rejection |
| details | JSON text | yes | Non-personal facts only: `{"from_category": "pothole", "to_category": "flooding"}`, `{"photo_position": 2}`, `{"duplicate_of": "<public_id>"}`, `{"assignee_id": 5}`, `{"field": "description"}`. **Never** description text, coordinates, emails or note bodies |

Index `idx_report_events__report_id_occurred_at`. No UPDATE path in code; DELETE only via cascade **(DB-ENG: SQLite trigger `BEFORE UPDATE ... RAISE(ABORT)` on this table and `staff_account_events`?)**.

Public history (lookup and public page) = events with `event_type='STATUS_CHANGED'` and `to_status` in the published set, plus the rejection event for the lookup only; showing date, status label (gettext) and `public_note`.

### 4.6 `report_internal_notes` (SHOULD)

`id`, `report_id` FK CASCADE, `author_id` FK staff_users PROTECT, `body` text 1-2000, `created_at`. No update or delete path. An `INTERNAL_NOTE_ADDED` event (without the body) is written alongside. Retention: deleted with the report. **Decision (ADR-013): notes are also deleted at anonymisation**, because they may contain personal data; the `INTERNAL_NOTE_ADDED` event rows (which hold no text) stay. The database-engineer and security-engineer confirm in their reviews.

### 4.7 `photos`

| Column | Type | Null | Note |
|---|---|---|---|
| id | bigint PK | no | Staff URLs |
| public_id | text(22) | no | `UNIQUE`; `secrets.token_urlsafe(16)`; public URL id |
| report_id | FK reports | no | `ON DELETE CASCADE` (files removed by the service before the row) |
| position | smallint | no | 1-3; `UNIQUE (report_id, position)` |
| storage_key | text | no | `photos/ab/<uuid4hex>.jpg` (random, no user input) |
| thumb_key | text | no | `photos/ab/<uuid4hex>_t.jpg` |
| width, height | int | no | Of the stored full image |
| byte_size | int | no | |
| decision | text | no | `PENDING`, `APPROVED`, `HIDDEN`; default `PENDING` |
| decided_at | timestamptz | yes | |
| decided_by_id | FK staff_users | yes | PROTECT |
| created_at | timestamptz | no | |

The original file name is **not stored** (it can contain a name); it lives only in the draft session for the thumbnail label. At most 3 rows per report (app rule plus `position` check).

### 4.8 `throttle_counters`

`id`, `scope` (`ThrottleScope`), `key_hash` text(64) (HMAC-SHA256 of the network address with `THROTTLE_HMAC_KEY` and the scope), `window_start` timestamptz (window floor), `count` int, `UNIQUE (scope, key_hash, window_start)`. Upsert with `INSERT ... ON CONFLICT DO UPDATE SET count = count + 1` (supported by SQLite >= 3.24 and PostgreSQL). Purged when `window_start < now - 24 h` (worker, hourly) (REQ-122, AS-06).

### 4.9 `retention_runs`

`id`, `trigger` (`AUTO`/`MANUAL`), `triggered_by_id` FK null, `started_at`, `finished_at` null, `status` (`RUNNING`, `OK`, `FAILED`), `retention_months` int, `cutoff` timestamptz, `anonymised_count`, `deleted_count`. Used for the manual-run result (STORY-034 AC4) and to stop overlapping runs (a run is skipped if another is `RUNNING` and started < 1 h ago).

### 4.10 `staff_account_events` (append-only)

`id`, `occurred_at`, `actor_id` FK staff_users (null for `seed_demo`/System), `subject_id` FK staff_users, `event_type` (`AccountEventType`), `details` JSON (e.g. `{"from_role": "MODERATOR", "to_role": "ADMIN"}`; never passwords or hashes). REQ-118.

### 4.11 Session draft (not a table; `django_session.session_data`)

Structure fixed in `contracts.md` section 10. Contains personal data (description, optional email, location). Lifetime: deleted at successful submit; otherwise expires 24 h after creation; `clearsessions` runs hourly in the worker.

## 5. Data lifecycle and retention matrix

| Data | Created | Changed | Removed |
|---|---|---|---|
| Draft (session + staged photo files) | Step 1 to 3 | Each step | On submit (photos moved), cancel, or 24 h expiry |
| Report core fields | Submit | Moderation (redaction replaces text; history keeps no old text) | SUBMITTED/REJECTED: deleted at retention cutoff. Published: kept, anonymised |
| `reporter_email` | Submit (optional) | - | Unsubscribe (`EMAIL_REMOVED` event), retention, or deletion of the report |
| Exact `lat`/`lng` | Submit or moderator | Moderator correction | Retention anonymisation (public point kept) |
| Photos (files + rows) | Submit (from staging) | Decision changes | Retention (all photos, any decision); report deletion |
| `report_events` | Each action | Never | With the report (deleted reports only) |
| Internal notes | Staff | Never | With the report, and at anonymisation (ADR-013) |
| `submission_token_hash` | Submit | - | Cleared 24 h after submit (worker) |
| Throttle counters | Each submit, lookup, sign-in POST | Increment | 24 h after window start |
| Staff accounts | Admin or seed | Admin | Never deleted (deactivated) |

Deletion hygiene: `PRAGMA secure_delete = ON` so that redacted text and deleted personal data are overwritten in the database file, and `PRAGMA wal_checkpoint(TRUNCATE)` after each retention run so old pages do not linger in the WAL file **(DB-ENG: verify behaviour and cost)**. Photo files are deleted with `Path.unlink()` (no secure wipe on the volume; noted as prototype debt).

## 6. Queries that drive the indexes

| Query | Used by | Proposed index |
|---|---|---|
| Queue: `status='SUBMITTED' ORDER BY submitted_at` | STORY-020 | `idx_reports__status_submitted_at (status, submitted_at)` |
| Browse list: `status IN (published) [AND category IN ...] ORDER BY submitted_at DESC LIMIT 20 OFFSET n` | STORY-014, 015 | same composite index serves; plus `idx_reports__category_id` |
| Map points: published + filters, group by `(public_lat, public_lng)` | STORY-014 | `idx_reports__status_public_point (status, public_lat, public_lng)` **(DB-ENG: measure; 1,000 rows may not need it)** |
| Lookup by reference | STORY-012 | `UNIQUE (reference)` |
| Public page by public id | STORY-016 | `UNIQUE (public_id)` |
| Retention candidates: `submitted_at < cutoff AND (status IN (SUBMITTED, REJECTED) OR anonymised_at IS NULL)` | STORY-034 | `idx_reports__submitted_at` |
| History of a report | STORY-025 | `idx_report_events__report_id_occurred_at` |
| Photos of a report | STORY-016, 022 | `UNIQUE (report_id, position)` |
| Staff search (SHOULD): filters + `description LIKE %q%` | STORY-029 | Scan acceptable at 1,000 to 10,000 rows; FTS later |
| Duplicates of an original | STORY-028 | `idx_reports__duplicate_of_id` |
| Assigned to me (SHOULD) | STORY-026 | `idx_reports__assignee_id` |
| Throttle upsert | STORY-011 | `UNIQUE (scope, key_hash, window_start)` |

Pagination: offset pagination is acceptable for the public list (20 per page, <= 1,000 rows) and staff lists (25 per page); cursor pagination is not needed at this volume.

## 7. Seed data

| Kind | Where | Notes |
|---|---|---|
| 12 categories with EN/ES name, description, hint; `other` is `is_fallback` | Data migration (WP-002) | From PRD 7.2 and ui-spec 6.4 |
| Site texts EN/ES, `last_verified_on` NULL ("Not yet verified") | Data migration (WP-002) | ui-spec 6.1; OQ-01 |
| `app_settings` row (retention from `RETENTION_MONTHS_DEFAULT`, default 12) | Data migration (WP-002) | |
| Staff accounts (1 admin, 2 moderators) | `seed_demo` (WP-015) | Credentials from env `DEMO_ADMIN_EMAIL`, `DEMO_ADMIN_PASSWORD`, `DEMO_MODERATOR1_*`, `DEMO_MODERATOR2_*`; refuses placeholder values |
| >= 40 reports, all categories, all statuses (>= 5 SUBMITTED, >= 2 REJECTED), EN and ES text, spread across the county, >= 2 older than 12 months, some duplicates, some with generated photos | `seed_demo` (WP-015) | Uses `reports.services` with an injected clock so history is realistic; deterministic random seed; `example.org` emails only when `FEATURE_EMAIL_UPDATES` is on |
| 1,000 reports for performance | `seed_demo --perf` | Same generator |

## 8. Questions for the database-engineer (summary)

1. SQLite PRAGMAs and Django `OPTIONS` (`transaction_mode`, `init_command`, `timeout`) as listed in ADR-003; confirm each is applied per connection.
2. Final CHECK constraints for status-dependent fields, including the REJECTED-to-APPROVED reversal and the reopen (closure reason cleared).
3. Triggers for append-only tables, or app-only enforcement.
4. Index list in section 6 against `EXPLAIN QUERY PLAN` with `seed_demo --perf`.
5. Portability check against PostgreSQL 16 (optional CI job), so the exit path in ADR-003 stays cheap.
6. Confirm that internal notes are deleted at anonymisation (decided in ADR-013, section 4.6).
7. Review the `staff` migration `0001` created by WP-001 (section 4.1).
