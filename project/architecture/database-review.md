---
id: DBREV-001
title: Database review of the prototype data design
status: IN_REVIEW
owner: database-engineer
updated: 2026-12-08
links: [DATA-001, ADR-003, ADR-006, ADR-012, ADR-013, CONTRACTS-001, NFR-001, WP-002]
---
# Database review (design level)

Scope: `data-model.md`, ADR-003, ADR-006, ADR-012, ADR-013, contracts 8.3 and 10, NFR REQ-118, REQ-121 to REQ-125, REQ-131. No application code was written. Checked: I ran one throwaway SQLite 3.53 experiment on 10,000 synthetic rows (outside the repo) for the query plans in D-09 and D-10. Not checked: Django behaviour (no Django or `src/` exists yet), PostgreSQL, WAL residue on disk (see R-3).

## 1. Verdict

**APPROVE WITH CHANGES.** The design is sound for the stated load (20 users, 1,000 to 10,000 reports): the model is normalised, the lifecycle uses a conditional update that is correct on SQLite, and retention is idempotent and batched. There are **no data-loss or blocking conflicts**. There are 5 defects that would cause a bug or a privacy hole if built as written (D-01 to D-05, listed first), plus smaller items. All changes are in section 5 and need no new dependency, so none is an M-type decision except R-1 (M4: it changes what personal data is kept).

## 2. Defects (build would be wrong or unsafe as written)

| # | Where | Problem | Impact |
|---|---|---|---|
| D-01 | data-model 4.4 checks, `location_text` redaction | `CHECK (lat IS NOT NULL OR location_text IS NOT NULL OR anonymised_at IS NOT NULL)` conflicts with `LOCATION_TEXT_REDACTED`. A report that has text but no pin cannot have its text redacted: the UPDATE fails with `IntegrityError` | 500 on a moderation action |
| D-02 | 4.4 `description` 10-2000 and "replaced on redaction" | The redaction placeholder must itself be at least 10 characters, or the CHECK rejects the redaction. Same for `location_text` (5 to 300) | Redaction fails (STORY-023 AC1) |
| D-03 | 4.4 `duplicate_of_id` + `ON DELETE SET NULL` + "required when reason is DUPLICATE" | If this "required" rule is ever made a CHECK, retention deleting an unpublished original would violate it and abort the batch. Today it is app-only, so a REJECTED duplicate can silently lose its link. Also contracts 8.3 says reopen clears `duplicate_of_id` but reverse-rejection only clears `rejection_reason` | Stale or orphan links; the CHECK proposed in change 3 would fail on reverse-rejection unless it also clears the link |
| D-04 | 4.4 / ADR-013 step 5 | Nothing stops an anonymised report from getting an exact point, email or notes again (a later location edit, an email restore). The invariant "anonymised means no personal data" lives only in code | Privacy regression is possible without any test noticing |
| D-05 | ADR-013 steps 3 to 4 | Candidate selection and the delete must happen in the same IMMEDIATE transaction, and the delete must re-check `status IN (SUBMITTED, REJECTED)`. Otherwise a moderator approves a report between select and delete, and retention deletes a now-published report. The candidate predicate also scans (see D-09) | Data loss of a published report (low probability, high impact) |

## 3. Risks and smaller issues

### 3.1 Integrity constraints

| # | Finding |
|---|---|
| D-06 | `varchar(n)`-style limits are **not enforced by SQLite**. Every "<= n" in data-model 4 needs a `CheckConstraint` with `Length(...)`, including `reference` (= 12), `public_id` (= 10), `key_hash` (= 64), `submission_token_hash` (= 64), `public_note` (<= 500). |
| D-07 | `details` is "JSON text". Use Django `JSONField`: it adds `json_valid` on SQLite and `jsonb` on PostgreSQL. A hand-written `json_valid` CHECK is not portable. The "no personal data in details" rule cannot be a constraint, so keep it as a test (a key allow-list in `record_event`). |
| D-08 | The coarse bounding box `lat BETWEEN 24 AND 27 / lng BETWEEN -82 AND -79` is a deployment constant frozen in a migration. If the service area (ADR-010) is configurable, a change needs a migration. Use global ranges (-90..90, -180..180) and keep the polygon in code. Apply the same to `public_lat/lng`. |
| D-08b | `report_events` has no coupling check between `actor_type` and `actor_id`, no check on `from_status/to_status` values, and `STATUS_CHANGED` can lack `to_status`. `reports` has no check that `published_at` is set when the status is published. `staff_users.email` uses "UNIQUE on lower(email)" although the model already stores it lower-case. |
| D-08c | Django creates an index on **every** FK by default. That duplicates `(report_id, occurred_at)` and `(report_id, position)` and adds unjustified indexes on rarely-queried FKs (`decided_by_id`, `report_events.actor_id`, `retention_runs.triggered_by_id`, `site_texts.updated_by_id`). Indexes also get Django hash names, not the `idx_` convention. |
| D-08d | `retention_runs.trigger` is a reserved word in SQLite and PostgreSQL (works only because Django quotes it; breaks in hand-written trigger SQL and ad-hoc queries). |
| D-08e | Single-row and singleton rules are app-only: "at most one `is_fallback`" can be a partial unique index (supported by SQLite and PostgreSQL). "At least one active category" and "last admin" cannot be constraints; they are safe on SQLite only because every write transaction is IMMEDIATE and the count is read inside the same `atomic()` block. That is a portability note for the PostgreSQL exit path (it would need a lock). |
| D-08f | The data migration reads `RETENTION_MONTHS_DEFAULT` from the environment. Migrations must be reproducible; an invalid value (the CHECK is 1-12) would also fail the migration at deploy. |

### 3.2 Indexes (the queue, map and lookup queries)

I ran `EXPLAIN QUERY PLAN` on 10,000 synthetic rows (SQLite 3.53; the experiment is not in the repo):

| Query | Proposed index | Plan result |
|---|---|---|
| Queue `status='SUBMITTED' ORDER BY submitted_at` | `(status, submitted_at)` | `SEARCH ... COVERING INDEX (status=?)`, no sort. Good. Also covers the queue count |
| Browse and map `status IN (4 published) ORDER BY submitted_at DESC LIMIT n` | same index | `SEARCH` on the index plus `USE TEMP B-TREE FOR ORDER BY`: the 4 status ranges are not merged in order. At 1,000 to 10,000 rows this is sub-millisecond work; fine for REQ-131. A partial index on `submitted_at DESC WHERE status IN (...)` was **not chosen** by the planner, so do not add it |
| Retention `submitted_at < cutoff AND (status IN (SUBMITTED, REJECTED) OR anonymised_at IS NULL)` | `idx_reports__submitted_at` | **`SCAN reports`**: the OR defeats the index (D-09). With the simplified predicate `submitted_at < cutoff AND anonymised_at IS NULL` and a partial index `(submitted_at) WHERE anonymised_at IS NULL`, the plan is `SEARCH ... USING INDEX (submitted_at<?)` |
| Lookup by reference, public page by public id | UNIQUE constraints | Good. References are stored in plain text (bearer secret): see R-4 |
| Map points "group by (public_lat, public_lng)" | `(status, public_lat, public_lng)` | **Not needed.** ADR-009 returns one marker per report, newest N (cap 200), so the map is the same query as the browse list. The data-model text and index contradict ADR-009. Drop the index and the "group by" |
| Throttle purge `window_start < now - 24 h` | the UNIQUE leads with `scope` | Scan of fewer than 2,000 rows; no index needed (documented, not added) |
| `idx_reports__category_id` for the category filter | | Low cardinality (about 12 values); keep only if EXPLAIN on the 1,000-row perf seed shows a gain. It is also needed for the `ON DELETE PROTECT` check, which Django's FK index already gives |

D-09 (retention OR predicate scans) and D-10 (map index and "group by" contradict ADR-009) are the two index-related defects.

### 3.3 Concurrency of status transitions (ADR-012)

What is correct: the conditional `UPDATE ... WHERE id=? AND status=?` plus row-count check is serialised by SQLite's single writer, and also correct on PostgreSQL READ COMMITTED. Events are written in the same transaction. The `status NOT IN published OR public_lat IS NOT NULL` CHECK is a good backstop for the approve race with a location edit.

| # | Finding |
|---|---|
| C-1 | The expected-status guard has an ABA gap: A holds `RESOLVED`, B reopens (to `IN_PROGRESS`) and resolves again, and A's stale action then applies. Add `status_changed_at` (or an integer `status_version`) to the WHERE clause. Cheap, and the "already reviewed by" message still works. |
| C-2 | `ATOMIC_REQUESTS` must be **False**. With `transaction_mode=IMMEDIATE`, every `atomic()` takes the write lock at BEGIN, so wrapping each request would make public read pages queue behind writers. Reads must stay outside `atomic()`. |
| C-3 | The approve and reverse-rejection preconditions ("map point set", "every photo decided") are check-then-act. The DB CHECK covers the map point; map the resulting `IntegrityError` to the 400 message. Photo decisions only move out of `PENDING`, so the photo precondition is race-safe. |
| C-4 | Throttle upsert: `INSERT ... ON CONFLICT DO UPDATE SET count = count + 1` is raw SQL and conflicts with "ORM only" (Django's `bulk_create(update_conflicts=True)` cannot express `count + 1`). Use inside one `atomic()`: `update(count=F("count")+1)`, and if 0 rows, `create`; on `IntegrityError` retry once. Portable and safe under IMMEDIATE. |
| C-5 | Staff lockout: `failed_login_count` must be incremented with `F("failed_login_count") + 1` in one UPDATE, not read-modify-write. |
| C-6 | Retention overlap guard ("skip if RUNNING and started < 1 h ago") is check-then-insert. Make it one `atomic()` that first marks stale `RUNNING` rows (older than 1 h) as `FAILED`, then inserts; enforce with a partial unique index `UNIQUE (status) WHERE status = 'RUNNING'` and treat `IntegrityError` as "skip". |
| C-7 | Two containers (web and worker) write to one WAL file. This works only if both mount the same named volume read-write on the same Linux kernel (WAL needs the shared `-shm` file). A read-only mount in the worker or a bind mount on macOS/Windows breaks it. Put it in the runbook and `make smoke`. |
| C-8 | `SESSION_SAVE_EVERY_REQUEST` (if used for the staff idle timeout) makes every staff request a write. Acceptable at 3 staff users; do not enable it for public sessions. |

### 3.4 Retention and anonymisation correctness

| # | Finding |
|---|---|
| R-1 (**M4**) | After anonymisation the public report keeps `description` and `location_text`. `location_text` is the Open311 `address_string` and can be an exact street address, which defeats removing `lat/lng`. This is the open OQ-08 (public text stays). Decision for the CEO: (a) null `location_text` at anonymisation (recommended), (b) keep it. The location CHECK already allows both to be null once `anonymised_at` is set. |
| R-2 | The rule "published reports are kept, anonymised" leaves `report_events.details` and `public_note` as the only free text outside the report; this is acceptable only because BR-09 forbids PII there. A test must scan events of anonymised reports. |
| R-3 | `secure_delete` and `wal_checkpoint(TRUNCATE)` are correct in principle, but: `secure_delete` is **per connection** (must be in `init_command` for web, worker, and every management command; the `sqlite3` CLI does not have it); `TRUNCATE` waits on readers up to the busy timeout and may return busy without truncating, so the run must check the returned row; redaction (STORY-023 AC1) also leaves old text in the WAL until the next checkpoint, so the worker should checkpoint hourly, not only after retention. My quick experiment could not show residue because closing the connection auto-checkpointed; WP-002 must test it properly with a second reader open: write a marker, redact, checkpoint, byte-search `db.sqlite3` and `-wal`. |
| R-4 | `reference` is a bearer secret stored in plain text, and contracts allow staff to type it for duplicates. A leaked DB file exposes every lookup. Not a defect for a local prototype; flag for the security-engineer (alternative: store an HMAC and show the reference only once). |
| R-5 | Residues outside the DB that the retention matrix does not cover: the local test mailbox (ADR-014) holds reporter emails; orphan photo files live up to one cycle (hourly) after a failed unlink. Document both as prototype debt; the security-engineer confirms. |
| R-6 | Lowering `retention_months` (e.g. 12 to 1) makes the next run delete every unreviewed SUBMITTED report older than 1 month. The confirm page (WP-019) should show the counts of reports that would be deleted and anonymised before saving. |
| R-7 | Cutoff compare relies on `USE_TZ=True` and UTC text timestamps in SQLite, which sort lexicographically. State "all datetimes UTC, `USE_TZ=True`" in the migration notes. |
| R-8 | Drafts in `django_session` live up to 24 h + the hourly `clearsessions` gap, so up to about 25 h. The retention matrix says "24 h"; say "25 h". |

### 3.5 Seed data

| # | Finding |
|---|---|
| S-1 | **Conflict:** `seed_demo` creates at least 2 reports older than 12 months, but the worker runs retention once at start-up, so they are deleted or anonymised before anyone sees them (and any SUBMITTED one disappears). Seed them at `cutoff + 10 days` (about 11 months 20 days) so the CEO can lower the setting and run the manual retention to see it, and test retention with back-dated factories, not the seed. Offer `--include-expired` for the strict case. |
| S-2 | Reference data (12 categories, site texts, `app_settings`) in data migrations is right (the app does not work without it). Requirements: use historical models (`apps.get_model`), idempotent `get_or_create` by `code` and `(key, lang)` so a re-run never overwrites an admin's edit, and a reverse function that deletes by `code` so `migrate` to zero works. |
| S-3 | Tests: Django `TransactionTestCase` flushes all tables, which removes migrated reference data. Provide a `tests/factories.py` `ensure_reference_data()` (or `serialized_rollback`) so every test gets categories and site texts. |
| S-4 | `seed_demo` through services: `auto_now`/`auto_now_add` fields would override the injected clock for `created_at/updated_at`; use explicit defaults from the clock, not `auto_now`. Seeded references and public ids must come from a seeded generator only in demo mode (deterministic references are guessable), and `seed_demo` must refuse to run unless demo mode is on. Coordinates must be random points or public landmarks, never real addresses or people. Wrap the 1,000-report perf seed in one outer `atomic()` (nested services become savepoints) so it finishes in seconds. |

## 4. Answers to the architect's questions (data-model section 8)

| Q | Answer |
|---|---|
| 1 PRAGMAs | Django already sets `foreign_keys=ON` on every connection. Everything else goes in `OPTIONS`: `timeout: 20`, `transaction_mode: "IMMEDIATE"`, `init_command: "PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL; PRAGMA secure_delete=ON; PRAGMA temp_store=MEMORY;"` (`journal_mode`, `synchronous`, `secure_delete` and `temp_store` are not `OPTIONS` keys of their own, so ADR-003's table wording should say `init_command`). `ATOMIC_REQUESTS=False`. WP-002 tests assert each PRAGMA on a fresh connection in the web, worker and a management command. |
| 2 Status CHECKs | Keep `rejection_reason` and `closure_reason` biconditionals (write them as `Q(...) \| (~Q(...) & Q(..isnull=True))`, not boolean `=`). Add: `duplicate_of_id IS NULL OR rejection_reason='DUPLICATE' OR closure_reason='DUPLICATE'`; published implies `published_at` and `public_lat` set. Do **not** add "DUPLICATE implies `duplicate_of_id` set" (D-03). |
| 3 Triggers | **Yes** for `BEFORE UPDATE ... RAISE(ABORT)` on `report_events`, `report_internal_notes` and `staff_account_events`. Not on DELETE (retention cascades need it). Django never updates those rows, so there is no conflict. Create them with `RunSQL` guarded by `connection.vendor == 'sqlite'`, with a reverse (`DROP TRIGGER`) and the PostgreSQL equivalent as a comment. The `staff_account_events` trigger needs a `staff` migration, which WP-002 does not own (see section 6). |
| 4 Indexes | Final list in change 14 (section 5). Verified plans in 3.2. Re-run on the 1,000-row perf seed once `seed_demo --perf` exists. |
| 5 PostgreSQL portability | Make it a COULD, not part of WP-002: it needs devops files (`ci.yml`) that WP-002 does not own, and WP-004 runs in parallel. All proposals here (partial indexes, `JSONField`, `F()` upserts, biconditional CHECKs) are portable. Do not use `LIKE` for staff search without `icontains` (SQLite LIKE is case-insensitive, PostgreSQL is not). |
| 6 Notes at anonymisation | **Confirmed**: delete them. Also delete `INTERNAL_NOTE_ADDED` only if its `details` could hold text (it must not). The batch deletes notes and photo rows in the same transaction that sets `anonymised_at`. |
| 7 `staff` migration 0001 | Review when it exists. No `auth_permission` dependency is needed. Keep `django.contrib.auth` and `contenttypes` installed (Django requires them for `authenticate`/login); their migrations create empty permission and group tables, which are harmless. Do not install `django.contrib.admin`. Put the `email = lower(email)` CHECK and role CHECK in 0001's `CreateModel`. |

## 5. Recommended changes for the architect (apply to data-model.md and the ADRs)

Numbered so the architect can reply per item. Items marked (ADR) also touch an ADR.

**Constraints**

1. (D-01) Replace the location CHECK with `lat IS NOT NULL OR location_text IS NOT NULL OR anonymised_at IS NOT NULL` **and** state the service rule: redacting `location_text` on a report without a pin is refused ("Set a map point first") or replaced by a placeholder of at least 5 characters.
2. (D-02) State the redaction placeholders in contracts (for example `[removed by a moderator]`, 22 characters), each satisfying the length CHECK.
3. (D-03) Do not add a "DUPLICATE implies `duplicate_of_id`" CHECK. Add `CHECK (duplicate_of_id IS NULL OR rejection_reason = 'DUPLICATE' OR closure_reason = 'DUPLICATE')`. Contracts 8.3 / section 7: reverse-rejection must also clear `duplicate_of_id`.
4. (D-04) Add `CHECK (anonymised_at IS NULL OR (lat IS NULL AND lng IS NULL AND reporter_email IS NULL))`. Services refuse location and email edits on anonymised reports (409).
5. (D-06) Add `Length` CHECKs for every limit, with exact lengths: `reference` = 12, `public_id` = 10, `public_id` of photos = 22, `key_hash` = 64, `submission_token_hash` = 64. Empty strings are never stored: optional text is `NULL` or has length at least 1.
6. (D-07) `details` columns are `JSONField`.
7. (D-08) Replace the county bounding box CHECK with global lat/lng ranges, for `lat/lng` and `public_lat/public_lng`.
8. (D-08b) Add: `CHECK ((actor_type = 'STAFF') = (actor_id IS NOT NULL))` and value checks on `from_status/to_status` (generated from the enum); `CHECK (event_type <> 'STATUS_CHANGED' OR to_status IS NOT NULL)`; `CHECK (status NOT IN (published) OR published_at IS NOT NULL)`; `staff_users`: `CHECK (email = lower(email))` plus a plain `UNIQUE (email)`.
9. (D-08e) Make "at most one `is_fallback`" a partial `UniqueConstraint(condition=Q(is_fallback=True))`. Add to the ADR-003 rule: the "last admin" and "last active category" checks must run inside the same `atomic()` as the write, and need an explicit lock if the database ever becomes PostgreSQL.
10. (D-08d) Rename `retention_runs.trigger` to `trigger_kind`. Add `CHECK ((status = 'RUNNING') = (finished_at IS NULL))`, counts at least 0, `retention_months` 1 to 12, and the partial unique index of C-6.
11. (D-08f) The `app_settings` data migration inserts the constant 12. `RETENTION_MONTHS_DEFAULT` is removed from migrations (apply it in `seed_demo` or startup only while `updated_by_id IS NULL`, and validate 1 to 12 with a clear error).

**Indexes and FKs**

12. (D-08c) State in the data model: every FK is declared with an explicit `db_index` decision. `db_index=False` for `report_events.report_id`, `photos.report_id` and `category_translations.category_id` (covered by composite or unique indexes), and for `decided_by_id`, `report_events.actor_id`, `retention_runs.triggered_by_id`, `site_texts.updated_by_id`, `app_settings.updated_by_id`, `report_internal_notes.author_id`. Keep FK indexes on `reports.category_id`, `reports.duplicate_of_id`, `reports.assignee_id`, `report_internal_notes.report_id`. All named `idx_<table>__<cols>` through `Meta.indexes`.
13. (D-09) Retention candidate predicate becomes `submitted_at < cutoff AND anonymised_at IS NULL` (the `status IN (SUBMITTED, REJECTED)` branch is redundant: those rows are deleted, never anonymised). Replace `idx_reports__submitted_at` with the partial `idx_reports__submitted_at_unanonymised (submitted_at) WHERE anonymised_at IS NULL`.
14. (D-10) Final index list for `reports`: `(status, submitted_at)`, partial `(submitted_at) WHERE anonymised_at IS NULL`, `category_id`, `duplicate_of_id`, `assignee_id`, and the UNIQUE columns. Delete `idx_reports__status_public_point`. Change data-model section 6 map row to "same query as the browse list, `ORDER BY submitted_at DESC LIMIT MAP_MARKER_CAP`" (aligns with ADR-009).

**Concurrency and retention**

15. (C-1) ADR-012: the conditional update adds `AND status_changed_at = :expected_changed_at` (hidden second field next to `expected_status`).
16. (C-2) ADR-003: add `ATOMIC_REQUESTS = False`; reads run outside `atomic()`; rename the PRAGMA delivery to `init_command` (Q1).
17. (C-4) Data-model 4.8: replace the raw `ON CONFLICT` upsert by `F()` update then `create` with one retry, inside `atomic()`.
18. (C-5, C-6) Data-model 4.1 / 4.9: atomic `F()` increment for failed logins; the retention overlap guard as in C-6.
19. (D-05) ADR-013 step 3 and 4: select the batch and delete or anonymise inside the same IMMEDIATE transaction; the DELETE is `WHERE id IN (...) AND status IN ('SUBMITTED','REJECTED') AND submitted_at < cutoff`, and the anonymising UPDATE re-checks `anonymised_at IS NULL`.
20. (R-1, M4) CEO decision: null `location_text` at anonymisation (recommended) or keep it; record in ADR-013.
21. (R-3) ADR-003/013: check the `wal_checkpoint` result row; add an hourly `wal_checkpoint(TRUNCATE)` to the worker; `secure_delete` in `init_command` for every process. WP-002 gets the residue test.
22. (R-5, R-6, R-8) Retention matrix: add the mailbox and orphan files as prototype debt, change the session row to 25 h, and add "confirm page shows counts" to WP-019.

**Seeds**

23. (S-1) Change the seed requirement to ">= 2 reports at about 11 months 20 days (inside the cutoff); `--include-expired` adds older ones". Retention is tested with back-dated factories.
24. (S-2 to S-4) Add to data-model section 7: historical models, idempotent insert by natural key, reverse function, `ensure_reference_data()` for tests, injected-clock defaults instead of `auto_now`, demo-mode-only deterministic ids, synthetic coordinates and text, one outer `atomic()` for `--perf`.

**Migrations**

25. All constraints and indexes go inside the initial `CreateModel`/`options` of each app's `0001`, not as later `AddConstraint`/`AlterField` steps (each of those rebuilds the table on SQLite). Dependency order: `staff.0001` then `catalog.0001`, `core.0001`, `reports.0001`, `photos.0001`, `retention.0001`, then the reference-data migration. CI runs `makemigrations --check` (WP-004) and WP-002 tests `migrate` to zero and back.

## 6. Is WP-002 well scoped?

**Yes, with 3 corrections.** Size M is borderline, closer to M+ once the 25 items above are included; it is still one coherent package and I recommend keeping it as one, because splitting would put two writers on the same migrations.

1. **Ownership gap:** the append-only trigger for `staff_account_events` (and any constraint fix to `staff_users`) needs a migration in `staff/`, which WP-002 does not own and WP-001 created. Fix: add `pkg/staff/migrations/0002_append_only_trigger.py` to WP-002's files (CHANGE REQUEST for the architect); WP-002 only reviews `0001`.
2. **Remove from scope:** the optional PostgreSQL CI job (needs `ci.yml`, owned by WP-004, running in parallel). Make it COULD after WP-004.
3. **Add to scope and tests:** the redaction-residue test (R-3), PRAGMA tests for the worker and management-command connections, the retention-run guard (C-6), the `anonymised_at` invariant (D-04), `ensure_reference_data()` in `tests/factories.py` (S-3), migrate-to-zero (already listed).

Dependencies are right: WP-003 needs the models, enums and factories from WP-002; `config/database.py` is a stub from WP-001 that WP-002 takes over. WP-015 (seed) depends on the S-1 to S-4 changes, so the architect should note them in WP-015's description too (not my file).

## 7. What I did not verify

- Django-specific behaviour (`init_command` handling, `transaction_mode`, constraint generation on SQLite) is from documentation knowledge; WP-002's tests must prove each one.
- Plans are for SQLite 3.53 on synthetic data. The Docker image's SQLite version may differ (partial indexes and `RETURNING` need at least 3.35); CI should assert the version.
- Nothing was run against PostgreSQL.
