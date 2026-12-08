---
id: ADR-013
title: Retention (anonymise or delete) and hourly housekeeping in a worker container
status: PROPOSED
owner: software-architect
updated: 2026-12-08
links: [ARCH-001, DATA-001, ADR-003, ADR-004, ADR-006, ADR-007, ADR-008, STORY-033, STORY-034, REQ-024, REQ-122, REQ-125, BR-07, AS-07]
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
| Published reports | A Anonymise and keep public (AS-07) | Matches the decided rule | Public text stays (OQ-08, CEO at step 9) |
| | B Delete everything | Least data | Contradicts AS-07 |
| Internal notes at anonymisation | A Delete them (keep the `INTERNAL_NOTE_ADDED` events, which hold no text) | Notes may contain personal data | Staff lose context on old reports |
| | B Keep them | Context kept | Personal data could outlive the retention period |

## Decision

We will use **A / A / A**.

- `retention.services.run_retention(now, trigger, actor_id)` (WP-014):
  1. Skip if a run is `RUNNING` and started less than 1 hour ago (overlap guard). Otherwise insert a `retention_runs` row.
  2. `cutoff = now - retention_months` in **calendar months**, computed with the standard library (day clamped to the month's length). `retention_months` comes from `app_settings`.
  3. Candidates: `submitted_at < cutoff` and (`status IN (SUBMITTED, REJECTED)` or `anonymised_at IS NULL`). Processed in batches of 100, one IMMEDIATE transaction per batch.
  4. SUBMITTED/REJECTED: delete the report (events, notes and photo rows cascade); photo files are deleted after commit.
  5. Published: `reporter_email = NULL`, `lat = lng = NULL` (public point kept), delete photo rows and files, delete internal notes, set `anonymised_at`, write `ANONYMISED_BY_RETENTION` with actor System. `public_id` and `duplicate_of_id` are kept, so links still work (AC6).
  6. Finish the run row with counts and status. Then `PRAGMA wal_checkpoint(TRUNCATE)`.
- Photo file deletion failures are logged (no personal data) and picked up by the orphan sweep: housekeeping deletes files under `media/photos` that have no row and are older than 1 hour.
- `run_worker` (WP-014) loops: run retention (trigger `AUTO`), purge throttle counters older than 24 h, `clearsessions`, delete staged photos older than 24 h, clear `submission_token_hash` older than 24 h, the orphan sweep. Each task is isolated: one failing task is logged and does not stop the others. `--once` runs a single cycle (tests, `make retention`).
- Manual run: `GET /staff/settings` (admin) shows the last runs; "Run retention now" goes to a confirm page; the POST runs synchronously (trigger `MANUAL`) and shows "Retention run finished: {a} reports anonymised, {d} reports deleted."
- Changing `retention_months` (STORY-033, WP-019) affects the next run and the privacy notice.

## Consequences

- Positive: the daily guarantee holds whenever the stack runs. Runs are idempotent and recorded, and personal data is overwritten in the file (`secure_delete`, ADR-003).
- Negative: while the laptop is off, nothing runs. The start-up run catches up immediately. Documented in the runbook.
- Negative: photo files are unlinked, not securely wiped (prototype debt, data-model section 5).
- Follow-up: the database-engineer verifies the cost of the WAL checkpoint and the batch size (overview section 10.2).
