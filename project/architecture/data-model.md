---
id: DATA-001
title: Data model (revised after the database, security and ops reviews)
status: IN_REVIEW
owner: software-architect
updated: 2026-12-08
links: [ARCH-001, CONTRACTS-001, WP-PLAN-001, DBREV-001, TM-001, SECREQ-001, ADR-003, ADR-005, ADR-006, ADR-007, ADR-008, ADR-011, ADR-012, ADR-013, PRD-001, PROC-001, NFR-001]
---
# Data model

Revision 2 (2026-12-08): applies DBREV-001 section 5 changes 1-25, the WP-002 corrections, seed changes S-1 to S-4, the R6 lockout decision (lock by email and network in `throttle_counters`; lockout columns dropped) and the decision to null `location_text` at anonymisation. Mapping per finding: `overview.md` section 13.

The **database-engineer owns the migrations** (WP-002). Exception: `staff_users` and `staff_account_events` are created by WP-001 in `staff/migrations/0001_initial.py`, because Django needs the custom user model (`AUTH_USER_MODEL`) in the very first migration. The database-engineer reviews `0001` and owns `staff/migrations/0002_append_only_trigger.py`. Database: SQLite in WAL mode (ADR-003), schema kept portable to PostgreSQL. Django ORM and migrations only; the only raw SQL is the constant PRAGMAs in `config/database.py` and the append-only triggers (section 4.12).

## 0. Conventions and rules for every table

| Rule | Detail |
|---|---|
| Names | `snake_case`, plural tables, surrogate `id` (`BigAutoField`), FKs `<entity>_id`, indexes `idx_<table>__<cols>` declared in `Meta.indexes` |
| Time | `timestamptz` (UTC, `USE_TZ=True`). On SQLite, Django stores UTC ISO text, which sorts correctly for the retention cutoff compare (R-7). `created_at`/`updated_at` take their value from the service's injected clock (`now`), **not** `auto_now`/`auto_now_add` (S-4) |
| Text limits | SQLite does not enforce `max_length` (D-06). **Every** limit is a `CheckConstraint` with `Length(...)`, including exact lengths: `reference` = 12, `public_id` = 10, photo `public_id` = 22, `key_hash` = 64, `submission_token_hash` = 64. Empty strings are never stored: optional text is `NULL` or has length >= 1 |
| Enums | Short upper-case codes with a `CHECK (col IN (...))` generated from the `TextChoices` class |
| JSON | `details` columns are Django `JSONField` (adds `json_valid` on SQLite, `jsonb` on PostgreSQL) (D-07). Allowed keys are enforced by `record_event` (allow-list) and a test; no personal data |
| FK indexes | Every FK declares `db_index` explicitly (D-08c). See section 6 for the list |
| Constraints in 0001 | All constraints and indexes are inside each app's `0001` `CreateModel` options, never later `AddConstraint`/`AlterField` steps (each rebuilds the table on SQLite) (change 25) |
| Migration order | `staff.0001` -> `catalog.0001`, `core.0001`, `reports.0001`, `photos.0001`, `retention.0001` -> reference-data migration -> `staff.0002` and `reports` trigger migration. CI runs `makemigrations --check` (WP-004); WP-002 tests `migrate` to zero and back |
| Single-row rules on SQLite | "Last active admin" and "last active category" are checked inside the same `atomic()` as the write. They are safe on SQLite because every write transaction is IMMEDIATE (one writer). On PostgreSQL they would need an explicit lock (D-08e; ADR-003 exit path) |

## 1. Entities

| Entity (table) | Purpose | Owner app | Est. rows (demo / 1 yr real use guess) | PII |
|---|---|---|---|---|
| `staff_users` | Staff accounts (custom Django user) | `staff` | 3 / 20 | Yes: name, email |
| `staff_account_events` | Append-only account audit | `staff` | 10 / 200 | Indirect (staff ids) |
| `categories` | Report categories, order, active flag, Open311 service code | `catalog` | 12 / 15 | No |
| `category_translations` | Name, description, emergency hint per language | `catalog` | 24 / 45 | No |
| `site_texts` | Configurable texts per language with last-verified date | `catalog` | 8 / 12 | No |
| `app_settings` | Singleton row: retention months | `catalog` | 1 | No |
| `reports` | The report | `reports` | 40 (1,000 perf) / 10,000 | Yes: email, exact location, free text |
| `report_events` | Append-only history incl. public status notes | `reports` | 150 / 50,000 | Indirect; public notes must not contain PII (BR-09) |
| `report_internal_notes` | Staff-only notes (SHOULD) | `reports` | 10 / 5,000 | Possibly (free text) |
| `photos` | Processed photos and per-photo decision | `photos` | 30 / 15,000 | Yes (image content) |
| `throttle_counters` | Fixed-window counters and sign-in locks, keyed by HMAC | `core` | transient, < 5,000 | Pseudonymous (HMAC of network, or of email + network), kept <= 24 h |
| `retention_runs` | Record of each retention run | `retention` | 1 / 400 | No |
| `django_session` (framework) | Public drafts and staff sessions | Django | transient | Yes: draft text, optional email, kept <= 25 h |

Files on the `appdata` volume (not tables): `/data/media/photos/<2-char prefix>/<hex>.jpg` and `<hex>_t.jpg`; `/data/media/staging/<hex>.jpg` (draft photos, <= 24 h); `/data/.secrets.env` and `/data/demo-credentials.txt` (generated secrets and demo logins, mode 0600, ADR-004).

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
| `ClosureReason` (BR-05) | `DUPLICATE`, `USE_OFFICIAL_CHANNEL`, `NOT_VERIFIED`, `NO_LONGER_RELEVANT` |
| `PhotoDecision` | `PENDING`, `APPROVED`, `HIDDEN` |
| `StaffRole` | `MODERATOR`, `ADMIN` |
| `ActorType` | `REPORTER`, `STAFF`, `SYSTEM` |
| `ReportEventType` | `SUBMITTED`, `STATUS_CHANGED`, `CATEGORY_CHANGED`, `LOCATION_CHANGED`, `DESCRIPTION_REDACTED`, `LOCATION_TEXT_REDACTED`, `PHOTO_APPROVED`, `PHOTO_HIDDEN`, `ASSIGNED`, `INTERNAL_NOTE_ADDED`, `EMAIL_REMOVED`, `ANONYMISED_BY_RETENTION` |
| `AccountEventType` | `CREATED`, `UPDATED`, `ROLE_CHANGED`, `DEACTIVATED`, `REACTIVATED`, `PASSWORD_CHANGED`, `PASSWORD_SET_BY_ADMIN`, `SIGNIN_ATTACK_SUSPECTED` (new, SR-063) |
| `ThrottleScope` | `SUBMIT`, `LOOKUP`, `DRAFT`, `UPLOAD`, `SIGNIN_IP`, `SIGNIN_ACCT`, `SIGNIN_LOCK`, `SIGNIN_ACCT_ALL` (key composition in ADR-008) |
| `RetentionTrigger` | `AUTO`, `MANUAL` |
| `RetentionRunStatus` | `RUNNING`, `OK`, `FAILED` |
| Language codes | `en`, `es` (from `APP_LANGUAGES`; `ht` later without schema change) |

## 4. Tables

### 4.1 `staff_users` (Django `AbstractBaseUser`, `AUTH_USER_MODEL = "staff.StaffUser"`; WP-001 migration `0001`)

| Column | Type | Null | Default | Constraint / note |
|---|---|---|---|---|
| id | bigint PK | no | identity | |
| email | text | no | | Stored lower-cased; `CHECK (email = lower(email))`, plain `UNIQUE (email)`; length 3-254; login identifier (D-08b) |
| name | text | no | | Length 1-100; shown in history |
| role | text | no | `MODERATOR` | `CHECK IN ('MODERATOR','ADMIN')` |
| password | text | no | | Django hash string (Argon2id) |
| is_active | bool | no | true | Deactivation, never delete |
| last_login | timestamptz | yes | | Django field |
| password_changed_at | timestamptz | yes | | |
| created_at, updated_at | timestamptz | no | clock | |

**Removed (R6 decision, option B):** `failed_login_count`, `first_failed_login_at`, `locked_until`. Sign-in failures and locks live in `throttle_counters` under keys that include the typed email and the network, for every submitted email whether an account exists or not (SEC-003, SEC-004; ADR-005).

No `PermissionsMixin`. `django.contrib.auth` and `contenttypes` stay installed (needed by `authenticate`/`login`); their empty permission and group tables are harmless. `django.contrib.admin` is not installed. Rule: at least one active `ADMIN` remains (STORY-031 AC4), checked inside the write's `atomic()`.

### 4.2 `categories` and `category_translations`

`categories`

| Column | Type | Null | Default | Constraint / note |
|---|---|---|---|---|
| id | bigint PK | no | | |
| code | text | no | | `UNIQUE`; `CHECK` length 2-40 (pattern `[a-z0-9_]` validated in forms); Open311 `service_code` |
| sort_order | int | no | 100 | |
| is_fallback | bool | no | false | "Other", always last. **Partial unique** `UniqueConstraint(fields=["is_fallback"], condition=Q(is_fallback=True))` (change 9) |
| is_active | bool | no | true | At least one active (app rule in the write's `atomic()`) |
| created_at, updated_at | timestamptz | no | clock | |

Ordering everywhere: `ORDER BY is_fallback, sort_order, id`.

`category_translations`: `id`; `category_id` FK `ON DELETE CASCADE`, `db_index=False` (covered by the unique); `lang` (length 2-8); `name` (1-80); `description` (NULL or 1-200); `emergency_hint` (NULL or 1-250). `UNIQUE (category_id, lang)`. English row required; Spanish required by the admin form (REQ-144). Name uniqueness among active categories per language is an app rule.

### 4.3 `site_texts` and `app_settings`

`site_texts`: `id`, `key` (`CHECK IN ('emergency_line1','emergency_line2','official_channel','hours_311')`), `lang` (2-8), `value` (1-1000), `last_verified_on` date NULL, `updated_at`, `updated_by_id` FK staff_users NULL `ON DELETE PROTECT` `db_index=False`. `UNIQUE (key, lang)`. Read through `catalog.selectors.site_text(key, lang)`: requested language, then `en`, then the built-in gettext default. The `tel:911` link and the word "911" in the banner are template constants, not data (SEC-011).

`app_settings`: singleton (`id = 1`, `CHECK (id = 1)`), `retention_months` int `CHECK (retention_months BETWEEN 1 AND 12)`, `updated_at`, `updated_by_id` FK NULL `db_index=False`. The data migration inserts the **constant 12** (D-08f: migrations never read the environment). **Effective value** (`catalog.selectors.retention_months()`): `app_settings.retention_months` once an administrator has saved it (`updated_by_id IS NOT NULL`); before that, `RETENTION_MONTHS_DEFAULT` from env (validated 1-12 at start-up, default 12). Nothing writes the env value into the table.

### 4.4 `reports`

| Column | Type | Null | Default | Constraint / note | PII class |
|---|---|---|---|---|---|
| id | bigint PK | no | | Staff URLs | - |
| reference | text | no | | `UNIQUE`; length = 12; alphabet `23456789ABCDEFGHJKLMNPQRSTUVWXYZ`, no dashes (ADR-006). Always from `secrets`, also in `seed_demo` | Bearer secret |
| public_id | text | no | | `UNIQUE`; length = 10; same alphabet | Public |
| status | text | no | `SUBMITTED` | `CHECK IN (6 codes)` | - |
| category_id | FK categories | no | | `ON DELETE PROTECT`; indexed | - |
| description | text | no | | Length 10-2000 after trim; replaced on redaction (old text not kept) | Free text |
| location_text | text | yes | | NULL or length 5-300. **NULL after retention anonymisation** (R-1, PM decision) | Free text (can be an exact address) |
| lat, lng | decimal(9,6) | yes | | Exact point. Both null or both set. `lat BETWEEN -90 AND 90`, `lng BETWEEN -180 AND 180` (D-08; the service area is checked in code, ADR-010). NULL after anonymisation | **Personal** |
| public_lat, public_lng | decimal(8,3) | yes | | Rounded point (ADR-009), recomputed whenever `lat`/`lng` change. Both null or both set. Same global ranges | Public |
| noticed_on | date | yes | | Not in the future (checked at submit) | - |
| submitted_at | timestamptz | no | clock | Retention clock (BR-07) | - |
| language | text | no | | Length 2-8 | Low |
| reporter_email | text | yes | | NULL or length 3-254. NULL when not given, after unsubscribe, after anonymisation | **Personal** |
| rejection_reason | text | yes | | `RejectionReason` codes | - |
| closure_reason | text | yes | | `ClosureReason` codes | - |
| duplicate_of_id | FK reports | yes | | `ON DELETE SET NULL`; indexed; not self | - |
| assignee_id | FK staff_users | yes | | SHOULD; `ON DELETE PROTECT`; indexed | - |
| published_at | timestamptz | yes | | First approval | - |
| status_changed_at | timestamptz | no | clock | Last status change. Part of the concurrency guard (ADR-012, C-1) | - |
| anonymised_at | timestamptz | yes | | Set by retention | - |
| submission_token_hash | text | yes | | `UNIQUE`; length = 64 (SHA-256 hex); cleared 24 h after submit | - |
| created_at, updated_at | timestamptz | no | clock | | - |

**CHECK constraints** (all in `reports.0001`; Python `Q` objects, biconditionals written as `Q(a) & Q(b) | ~Q(a) & Q(b__isnull=True)`, never boolean `=`):

| # | Constraint | Source |
|---|---|---|
| C1 | `(lat IS NULL) = (lng IS NULL)`; `(public_lat IS NULL) = (public_lng IS NULL)` | |
| C2 | `lat IS NOT NULL OR location_text IS NOT NULL OR anonymised_at IS NOT NULL` (every report has a location until anonymised). Service rule: clearing `location_text` on a report **without** a map point stores `REDACTED_PLACEHOLDER` instead of NULL (contracts 5) | D-01, change 1 |
| C3 | `status NOT IN (published) OR (public_lat IS NOT NULL AND published_at IS NOT NULL)` | change 8, G2 |
| C4 | `status = 'REJECTED'` if and only if `rejection_reason IS NOT NULL` | DBREV Q2 |
| C5 | `status = 'CLOSED'` if and only if `closure_reason IS NOT NULL` | DBREV Q2 |
| C6 | `duplicate_of_id IS NULL OR rejection_reason = 'DUPLICATE' OR closure_reason = 'DUPLICATE'`. There is **no** "DUPLICATE implies `duplicate_of_id`" CHECK (retention may null the link through `SET NULL`) | D-03, change 3 |
| C7 | `duplicate_of_id IS NULL OR duplicate_of_id <> id` | |
| C8 | `anonymised_at IS NULL OR (lat IS NULL AND lng IS NULL AND reporter_email IS NULL AND location_text IS NULL)` (anonymised means no personal data) | D-04, change 4, R-1 |
| C9 | Length checks per the table above; coordinate ranges; enum value checks | D-06, D-08 |

`REDACTED_PLACEHOLDER = "[removed by a moderator]"` (24 characters) satisfies both the description (>= 10) and location-text (>= 5) minimums (D-02). Services refuse location, location-text and email changes on an anonymised report with `ReportLocked` (409).

Open311 GeoReport v2 mirror (RES-001; mapping only): `service_request_id` = `reference` (reporter only; a public feed would use `public_id`); `service_code`/`service_name` = category code / translated name; `description`; `lat`/`long` = `public_lat`/`public_lng` (never exact); `address_string` = `location_text` (NULL after anonymisation); `requested_datetime`/`updated_datetime` = `submitted_at`/`status_changed_at`; `status` = `open` for APPROVED and IN_PROGRESS, `closed` for RESOLVED and CLOSED; `media_url` = first approved photo URL.

### 4.5 `report_events` (append-only)

| Column | Type | Null | Note |
|---|---|---|---|
| id | bigint PK | no | |
| report_id | FK reports | no | `ON DELETE CASCADE`; `db_index=False` (covered by `idx_report_events__report_id_occurred_at`) |
| occurred_at | timestamptz | no | |
| actor_type | text | no | `ActorType` |
| actor_id | FK staff_users | yes | `ON DELETE PROTECT`; `db_index=False` |
| event_type | text | no | `ReportEventType` |
| from_status, to_status | text | yes | `ReportStatus` codes (value CHECKs) |
| reason_code | text | yes | Rejection or closure code |
| public_note | text | yes | NULL or length 1-500 |
| details | JSONField | yes | Allow-listed keys only: `from_category`, `to_category`, `photo_position`, `duplicate_of` (public id), `assignee_id`, `field`. **Never** text, coordinates, emails or note bodies |

CHECKs (change 8): `(actor_type = 'STAFF') = (actor_id IS NOT NULL)`; `event_type <> 'STATUS_CHANGED' OR to_status IS NOT NULL`. Index `idx_report_events__report_id_occurred_at (report_id, occurred_at)`. Append-only trigger in section 4.12.

Public history = events with `event_type='STATUS_CHANGED'` and `to_status` in the published set (plus the rejection event for the lookup only): date, label, `public_note`.

### 4.6 `report_internal_notes` (SHOULD)

`id`, `report_id` FK CASCADE (indexed), `author_id` FK staff_users PROTECT `db_index=False`, `body` (1-2000), `created_at`. No update path (trigger, section 4.12). An `INTERNAL_NOTE_ADDED` event (no body) is written alongside. **Deleted at anonymisation** (ADR-013; confirmed by DBREV Q6), in the same transaction that sets `anonymised_at`.

### 4.7 `photos`

| Column | Type | Null | Note |
|---|---|---|---|
| id | bigint PK | no | Staff URLs |
| public_id | text | no | `UNIQUE`; length = 22 (`secrets.token_urlsafe(16)`) |
| report_id | FK reports | no | `ON DELETE CASCADE`; `db_index=False` (covered by the unique) |
| position | smallint | no | `CHECK BETWEEN 1 AND 3`; `UNIQUE (report_id, position)` |
| storage_key | text | no | `photos/ab/<32 hex>.jpg` (random; no user input); length <= 64 |
| thumb_key | text | no | `photos/ab/<32 hex>_t.jpg` |
| width, height | int | no | `CHECK > 0` |
| byte_size | int | no | `CHECK > 0` |
| decision | text | no | `PhotoDecision`, default `PENDING` |
| decided_at | timestamptz | yes | |
| decided_by_id | FK staff_users | yes | PROTECT; `db_index=False` |
| created_at | timestamptz | no | |

The original file name is **not stored**; it lives only in the draft session for the thumbnail label.

### 4.8 `throttle_counters`

`id`, `scope` (`ThrottleScope`), `key_hash` (length = 64; HMAC-SHA256 hex, composition per scope in ADR-008), `window_start` timestamptz (window floor; for `SIGNIN_LOCK` the lock start), `count` int `CHECK >= 0`. `UNIQUE (scope, key_hash, window_start)`; no other index (the hourly purge scans < 5,000 rows).

**Counting** (C-4, change 17; no raw SQL): inside one `atomic()`: `filter(scope, key_hash, window_start).update(count=F("count") + n)`; if 0 rows, `create(count=n)`; on `IntegrityError` (a concurrent create) retry the update once. **Sign-in lock** (R6 option B): reaching `LOCKOUT_THRESHOLD` failures in a `SIGNIN_ACCT` window creates a `SIGNIN_LOCK` row with the same key hash and `window_start = now`; the email is refused from that network while `now < window_start + LOCKOUT_MINUTES`. A successful sign-in deletes that key's `SIGNIN_ACCT` rows. Purged when `window_start < now - 24 h` (worker, hourly; REQ-122).

### 4.9 `retention_runs`

`id`, `trigger_kind` (`AUTO`/`MANUAL`; renamed from `trigger`, a reserved word, D-08d), `triggered_by_id` FK NULL `db_index=False`, `started_at`, `finished_at` NULL, `status` (`RUNNING`/`OK`/`FAILED`), `retention_months` (1-12), `cutoff`, `anonymised_count` and `deleted_count` (`>= 0`).

CHECKs and indexes (change 10, C-6): `(status = 'RUNNING') = (finished_at IS NULL)`; **partial unique index** `idx_retention_runs__one_running UNIQUE (status) WHERE status = 'RUNNING'`. **Overlap guard** in one `atomic()`: mark `RUNNING` rows older than 1 h as `FAILED` (with `finished_at`), then insert the new `RUNNING` row; an `IntegrityError` means another run is active, so this run is skipped.

### 4.10 `staff_account_events` (append-only; WP-001 `0001`, trigger in WP-002 `staff.0002`)

`id`, `occurred_at`, `actor_id` FK NULL (null for `seed_demo` and System) `db_index=False`, `subject_id` FK (indexed), `event_type` (`AccountEventType`), `details` JSONField (e.g. `{"from_role": "MODERATOR", "to_role": "ADMIN"}`, `{"source": "seed_demo"}`; never passwords, hashes, emails or IPs). REQ-118, SR-024, SR-063.

### 4.11 Session draft (not a table; `django_session.session_data`)

Structure fixed in `contracts.md` section 10. Holds personal data. Deleted at submit or cancel; discarded by the wizard when `now > draft.created_at + 24 h`, whatever the session's sliding expiry (SR-056); expired sessions are removed by the hourly `clearsessions`, so a draft can exist for up to about 25 h (R-8).

### 4.12 Append-only triggers (SEC-014, DBREV Q3: yes)

`BEFORE UPDATE ON report_events | report_internal_notes | staff_account_events BEGIN SELECT RAISE(ABORT, 'append-only'); END`. No DELETE trigger (retention cascades need it). Created with `RunSQL` guarded by `connection.vendor == "sqlite"`, with a reverse `DROP TRIGGER` and the PostgreSQL equivalent as a comment. `reports` triggers in a `reports` migration; the `staff_account_events` trigger in `staff/migrations/0002_append_only_trigger.py` (WP-002).

## 5. Data lifecycle and retention matrix

| Data | Created | Changed | Removed |
|---|---|---|---|
| Draft (session + staged files) | Step 1 to 3 | Each step | Submit (photos moved), cancel, or 24 h after `created_at` (row gone within about 25 h) |
| Report core fields | Submit | Moderation (redaction replaces text; no old text kept) | SUBMITTED/REJECTED: deleted at the cutoff. Published: kept, anonymised |
| `reporter_email` | Submit (optional) | - | Unsubscribe, anonymisation, or report deletion |
| Exact `lat`/`lng` | Submit or moderator | Moderator correction | Anonymisation (public point kept) |
| `location_text` | Submit | Moderator redaction | **Anonymisation** (set NULL; R-1) or report deletion |
| Photos (files + rows) | Submit (from staging) | Decisions | Anonymisation (all photos), report deletion |
| `report_events` | Each action | Never (trigger) | With the report (deleted reports only) |
| Internal notes | Staff | Never (trigger) | With the report, and at anonymisation |
| `submission_token_hash` | Submit | - | 24 h after submit (worker) |
| Throttle counters and sign-in locks | Each counted request | Increment | 24 h after `window_start` |
| Staff accounts | Admin or seed | Admin | Never deleted (deactivated) |
| Generated secrets and demo logins (`/data/.secrets.env`, `/data/demo-credentials.txt`) | First start | - | Volume reset (`devctl reset`) |
| **Prototype debt (not covered by retention):** local test mailbox (Mailpit holds reporter emails until reset or `MP_MAX_MESSAGES` rotation); orphan photo files after a failed unlink (removed by the next hourly orphan sweep); unlinked photo files are not securely wiped | | | R-5 |

Deletion hygiene (R-3, change 21): `PRAGMA secure_delete=ON` in `init_command` for **every** connection (web, worker, management commands); the `sqlite3` CLI does not have it and must not be used on live data. The worker runs `PRAGMA wal_checkpoint(TRUNCATE)` **every cycle** (hourly) and after each retention run, and checks the result row (`busy = 0`); a busy result is logged and retried next cycle. WP-002 proves residue removal with a byte search of `db.sqlite3` and `-wal` while a second reader is open.

## 6. Queries and indexes (DBREV 3.2, changes 12-14)

| Query | Used by | Index |
|---|---|---|
| Queue: `status='SUBMITTED' ORDER BY submitted_at` | STORY-020 | `idx_reports__status_submitted_at (status, submitted_at)` (covering; also the queue count) |
| Browse list: `status IN (published) [AND category IN ...] ORDER BY submitted_at DESC LIMIT 20 OFFSET n` | STORY-014, 015 | same composite index (temp B-tree sort is sub-millisecond at this volume) |
| **Map points: same query as the browse list, `ORDER BY submitted_at DESC LIMIT MAP_MARKER_CAP`**, one marker per report (ADR-009) | STORY-014 | same composite index. No point index, no "group by" (D-10) |
| Lookup by reference / public page by public id | STORY-012, 016 | `UNIQUE (reference)`, `UNIQUE (public_id)` |
| Retention candidates: `submitted_at < cutoff AND anonymised_at IS NULL` | STORY-034 | partial `idx_reports__submitted_at_unanonymised (submitted_at) WHERE anonymised_at IS NULL` (D-09) |
| History of a report | STORY-025 | `idx_report_events__report_id_occurred_at` |
| Photos of a report | STORY-016, 022 | `UNIQUE (report_id, position)` |
| Category filter, `ON DELETE PROTECT` check | STORY-015 | `idx_reports__category_id` (keep only if `EXPLAIN` on the 1,000-row seed shows a gain; the FK check needs it anyway) |
| Duplicates of an original | STORY-028 | `idx_reports__duplicate_of_id` |
| Assigned to me (SHOULD) | STORY-026 | `idx_reports__assignee_id` |
| Notes of a report (SHOULD) | STORY-027 | `idx_report_internal_notes__report_id` |
| Account events of a user | STORY-031 | `idx_staff_account_events__subject_id` |
| Staff search (SHOULD): filters + `description__icontains` | STORY-029 | Scan acceptable at 10,000 rows. Use `icontains`, never a raw `LIKE` (case rules differ on PostgreSQL) |
| Throttle counting and purge | STORY-011, 019 | `UNIQUE (scope, key_hash, window_start)`; purge scans |

FKs with `db_index=False`: `report_events.report_id`, `photos.report_id`, `category_translations.category_id` (covered), and `photos.decided_by_id`, `report_events.actor_id`, `retention_runs.triggered_by_id`, `site_texts.updated_by_id`, `app_settings.updated_by_id`, `report_internal_notes.author_id`, `staff_account_events.actor_id` (rarely queried). Every other FK is indexed by name as above.

Pagination: offset pagination (20 public, 25 staff); cursors are not needed at this volume.

## 7. Reference data, seed data and test data

| Kind | Where | Rules |
|---|---|---|
| 12 categories (EN/ES), `other` is `is_fallback`; site texts EN/ES with `last_verified_on` NULL; `app_settings` row with the constant 12 | Data migration (WP-002) | Historical models (`apps.get_model`); idempotent `get_or_create` by `code` and `(key, lang)`, so a re-run never overwrites an administrator's edit; reverse function deletes by natural key so `migrate` to zero works (S-2) |
| Reference data in tests | `tests/factories.py` `ensure_reference_data()` (WP-002) | Called by fixtures, because `TransactionTestCase` flushes migrated rows (S-3) |
| Staff accounts: 1 admin, 2 moderators | `seed_demo` (WP-015) | Emails from `DEMO_ADMIN_EMAIL`, `DEMO_MODERATOR1_EMAIL`, `DEMO_MODERATOR2_EMAIL` (defaults on `example.org`). **Passwords are generated on first start** into `/data/demo-credentials.txt` (0600) and read from there; never from env, never logged, shown only by `show_demo_credentials` (PM decision, SEC-008). Each CREATED event has `details.source = "seed_demo"` |
| >= 40 reports through the real services | `seed_demo` (WP-015) | Every category and status (>= 5 SUBMITTED, >= 2 REJECTED), EN and ES text, a duplicate pair, an official-channel closure, generated photos through `process_image_bytes`. **At least 2 reports dated `cutoff + 10 days`** (about 11 months 20 days old), so they survive the start-up retention run and the CEO can see retention by lowering the period and running it by hand; `--include-expired` adds reports older than the cutoff (S-1). Injected clock for every timestamp (no `auto_now`). Deterministic random seed for **content only**; references and public ids always come from `secrets` (S-4). Coordinates are random points inside the polygon or public landmarks; text is synthetic; no real names, addresses or phone numbers. Refuses to run unless `DEMO_MODE=true` |
| 1,000 reports for performance | `seed_demo --perf N` | Same generator, wrapped in one outer `atomic()` (nested services become savepoints) so it finishes in seconds (S-4) |
| Retention tests | Back-dated factories in WP-014 tests | Never rely on the seed for retention behaviour (S-1) |

## 8. Database-engineer questions: status

All seven questions are answered in DBREV-001 section 4 and applied above. Remaining items for WP-002 to prove by test: each PRAGMA on a fresh web, worker and management-command connection; each CHECK; the triggers; migrate to zero; the redaction residue test; the retention-run guard; the `anonymised_at` invariant; the SQLite version in the image (>= 3.35 for partial indexes and `RETURNING`). The optional PostgreSQL CI job is a COULD after WP-004 (not in WP-002).
