---
id: ADR-013
title: Retention (anonymise or delete) and hourly housekeeping in a worker container
status: PROPOSED
owner: software-architect
updated: 2026-12-08
links: [ARCH-001, DATA-001, DBREV-001, DEVOPS-001, ADR-003, ADR-004, ADR-006, ADR-007, ADR-008, STORY-033, STORY-034, REQ-024, REQ-122, REQ-125, BR-07, AS-07]
---
# ADR-013: Retention (anonymise or delete) and hourly housekeeping in a worker container

Approval type: **M4** (deletion and anonymisation of personal data). PROPOSED until the CEO approves the design.

## Context

- At N months after submission (default 12, setting 1-12): published reports lose the email, all photos and the exact location, and record "Anonymised by retention"; SUBMITTED and REJECTED reports are deleted with their photos and history (AS-07, STORY-034 AC1-AC2).
- One day before the cutoff nothing changes (AC3). It runs at least daily without anyone acting, and an administrator can run it by hand and see the counts (AC4). Running twice gives the same result as once (AC5). Duplicate links to anonymised originals keep working (AC6).
- Other transient data also expires: throttle counters (24 h, REQ-122), drafts and sessions (24 h), staged photos (24 h), submission-token hashes (24 h).

## Options considered

| Topic | Option | Pros | Cons |
|---|---|---|---|
| Trigger | A Worker container loop every `HOUSEKEEPING_INTERVAL_SECONDS` (default 3600), and once at start-up | Portable. Covers laptops that were off. Idempotent runs make frequency harmless | One more process |
| | B Host cron | Familiar | Not portable to Windows. Outside compose |
| | C Run on web requests | No worker | Does not run when nobody visits |
| Published reports | A Anonymise and keep public (AS-07) | Matches the decided rule | The moderated description stays public (OQ-08, CEO at step 9); location text is removed (R-1) |
| | B Delete everything | Least data | Contradicts AS-07 |
| Internal notes at anonymisation | A Delete them (keep the `INTERNAL_NOTE_ADDED` events, which hold no text) | Notes may contain personal data | Staff lose context on old reports |
| | B Keep them | Context kept | Personal data could outlive the retention period |

## Decision

We will use **A / A / A**. Revised 2026-12-08 for DBREV-001 (D-05, D-09, C-6, R-1, R-3, R-5, R-6, R-8) and the ops review (issue 8). **PM decision 2026-12-08 (R-1, M4 item for the CEO approval): `location_text` is set to NULL at anonymisation**, because it can be an exact street address.

- `retention.services.run_retention(now, trigger, actor_id)` (WP-014):
  1. **Overlap guard** in one `atomic()`: mark `RUNNING` rows older than 1 h as `FAILED`, then insert a `RUNNING` row. The partial unique index `UNIQUE (status) WHERE status = 'RUNNING'` makes a concurrent second insert fail; `IntegrityError` = skip (`skipped=True`) (C-6).
  2. `cutoff = now - retention_months` in **calendar months** (day clamped to the month's length). `retention_months` is the effective value from `catalog.selectors.retention_months()` (data-model 4.3).
  3. Each batch is **one IMMEDIATE transaction** that both selects and acts (D-05): select up to 100 ids with `submitted_at < cutoff AND anonymised_at IS NULL` (served by the partial index `idx_reports__submitted_at_unanonymised`, D-09); then
  4. **Delete** `WHERE id IN (...) AND status IN ('SUBMITTED','REJECTED') AND submitted_at < cutoff` (the re-check stops a report approved since the select from being deleted). Events, notes and photo rows cascade; the photo files of deleted reports are removed after commit.
  5. **Anonymise** the published ones `WHERE id IN (...) AND anonymised_at IS NULL AND status IN (published)`: `reporter_email`, `lat`, `lng`, **`location_text`** = NULL (public point kept), delete photo rows and internal notes, set `anonymised_at`, write `ANONYMISED_BY_RETENTION` with actor System. `public_id`, description, category, dates, public point, history and `duplicate_of_id` are kept, so links still work (AC6). The `reports` CHECK C8 enforces "anonymised means no personal data" in the database (D-04). Photo files are removed after commit.
  6. Repeat until a batch is empty. Finish the run row with counts and `OK` (or `FAILED` on an exception). Then `PRAGMA wal_checkpoint(TRUNCATE)` and check the result row (`busy = 0`).
- Photo file deletion failures are logged (no personal data) and picked up by the orphan sweep: files under `media/photos` with no row, older than 1 hour.
- `run_worker` (WP-014) loops every `HOUSEKEEPING_INTERVAL_SECONDS` and once at start-up: retention (trigger `AUTO`); purge throttle rows older than 24 h; `clearsessions`; delete staged photos older than 24 h; clear `submission_token_hash` older than 24 h; orphan sweep; **`wal_checkpoint(TRUNCATE)` with result check** (so redacted text does not wait for the next retention run to leave the WAL, R-3). Each task is isolated: one failure is logged and does not stop the others. **Heartbeat:** after each cycle (and every 60 s while sleeping) the worker touches `/tmp/worker.heartbeat`; the compose healthcheck fails when its age exceeds `2 x HOUSEKEEPING_INTERVAL_SECONDS` (ops review issue 8). SIGTERM is handled between tasks. `--once` runs a single cycle.
- Manual run: `GET /staff/settings` (admin) shows the last runs; "Run retention now" goes to a confirm page that shows **how many reports the run would anonymise and delete** (`count_candidates(cutoff)`); the POST runs synchronously (trigger `MANUAL`) and shows "Retention run finished: {a} reports anonymised, {d} reports deleted."
- Changing `retention_months` (STORY-033, WP-019) goes through a confirm page with the same counts for the new period before saving (R-6), and affects the next run and the privacy notice.
- Exactly one worker replica (ADR-003); the overlap guard also covers `run_retention` started by `docker compose exec` while the loop runs.

## Consequences

- Positive: the daily guarantee holds whenever the stack runs. Runs are idempotent and recorded, and personal data is overwritten in the file (`secure_delete`, ADR-003).
- Negative: while the laptop is off, nothing runs. The start-up run catches up immediately. Documented in the runbook.
- Positive: anonymised public reports keep no address text (R-1 decision), and the database itself refuses an anonymised row with personal data.
- Negative: an anonymised report shows no location text, only the rounded map point; reporters' wording of the place is lost after N months. Accepted by the PM decision; the CEO confirms it as an M4 item in the design approval.
- Negative: photo files are unlinked, not securely wiped; the local test mailbox keeps reporter emails until reset or message rotation (prototype debt, data-model section 5, R-5).
- Negative: drafts can live about 25 h (24 h rule plus the hourly `clearsessions`, R-8).
- Follow-up: WP-002 (partial indexes, CHECK C8, run-guard index, residue test), WP-014 (this ADR), WP-019 (period confirm page with counts), WP-004 (worker healthcheck on the heartbeat), WP-015 (seed reports inside the cutoff, `--include-expired`).
