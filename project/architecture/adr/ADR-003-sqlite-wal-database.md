---
id: ADR-003
title: SQLite in WAL mode as the database, kept portable to PostgreSQL
status: PROPOSED
owner: software-architect
updated: 2026-12-08
links: [ARCH-001, DATA-001, DBREV-001, DEVOPS-001, ADR-004, ADR-012, ADR-013, REQ-131, REQ-150, REQ-151, REQ-125]
---
# ADR-003: SQLite in WAL mode as the database, kept portable to PostgreSQL

Approval type: **M1** (data store). PROPOSED until the CEO approves the design. The database-engineer reviews the settings (overview section 10.2).

## Context

- Local Docker Compose prototype, one command, $0 (D7, D10, REQ-150, REQ-151).
- Load: 20 concurrent users, 1,000 reports, p95 at most 500 ms (REQ-131). Writes are rare: submissions, moderation actions, throttle counters, the hourly worker.
- Two processes write: `web` (gunicorn, 3 workers x 4 threads) and `worker` (housekeeping, retention).
- Deleted personal data and redacted text must not stay readable in the database file (REQ-125, STORY-023 AC1).
- No backups and no production use in this delivery.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| A SQLite (WAL) file on a named Docker volume | No extra container. Zero configuration. Reset is "delete the volume". Bundled with Python. `secure_delete` overwrites deleted content | One writer at a time (fine at this load). No row locks. Must not use a bind mount on macOS/Windows (WAL locking over shared folders is unreliable) |
| B PostgreSQL 16 container | Production-grade concurrency, row locks, full-text search | One more container, credentials, start-up ordering and health checks. More memory on the CEO's laptop. Nothing in the NFRs needs it |
| C SQLite now, plus an optional PostgreSQL CI job | A's simplicity, with proof that the exit path works | Slightly more CI time |

## Decision

We will use **option A**. Option C's PostgreSQL CI job is a **COULD after WP-004** (it needs `ci.yml`, which WP-002 does not own); every schema feature chosen is portable (DBREV-001 Q5).

Connection settings (Django 5.1+ SQLite, `config/database.py`, owned by WP-002; revised per DBREV-001 Q1 and changes 16, 21):

| Setting | Where | Value | Why |
|---|---|---|---|
| `timeout` | `OPTIONS` | 20 (s) | Wait for the write lock instead of failing |
| `transaction_mode` | `OPTIONS` | `IMMEDIATE` | Take the write lock at `BEGIN`, which avoids lock-upgrade deadlocks |
| `journal_mode=WAL`, `synchronous=NORMAL`, `secure_delete=ON`, `temp_store=MEMORY` | `OPTIONS["init_command"]` (these are not `OPTIONS` keys of their own) | as listed | Readers do not block the writer; safe faster commits; deleted and redacted content overwritten; no temp files with personal data |
| `foreign_keys` | Django sets it on every connection | `ON` | Enforce the FKs |
| `ATOMIC_REQUESTS` | `DATABASES["default"]` | **`False`** | With IMMEDIATE, every `atomic()` takes the write lock. Requests must not be wrapped, so public reads never queue behind writers. Reads run outside `atomic()`; each service opens its own short `atomic()` (C-2) |

`init_command` runs on **every** connection: web, worker and every management command (so `secure_delete` is always on). The `sqlite3` CLI does not apply it and must not be used on live data. WP-002 tests assert each PRAGMA on a fresh connection in all three process types, and assert the bundled SQLite version is at least 3.35 (partial indexes, `RETURNING`).

Checkpoints: the worker runs `PRAGMA wal_checkpoint(TRUNCATE)` every housekeeping cycle (hourly) and after each retention run, and checks the returned row: `busy = 1` means readers blocked the truncate; it is logged (no data) and retried next cycle (R-3, ADR-013).

Two containers, one file (C-7, ops review issue 6): `web` and `worker` must mount the **same named volume read-write** on the same Docker host (WAL needs the shared `-shm` file). Never a bind mount, never `:ro` on the worker, never a second worker replica. Only `web` runs `migrate`.

Single-row rules ("last active admin", "last active category") run inside the write's `atomic()`. That is safe on SQLite because IMMEDIATE serialises writers; the PostgreSQL exit path must add an explicit lock (D-08e).

Database file: `/data/db.sqlite3` on the named volume `appdata`. Tests use a temporary file database per test session.

**Exit criteria to PostgreSQL** (a new ADR when any is met): more than one app host; a real deployment; `database is locked` errors in the REQ-131 load test (the perf run greps the logs for it); a need for full-text search beyond `icontains`.

## Consequences

- Positive: one fewer container; instant reset; nothing to configure.
- Positive: strong deletion hygiene with `secure_delete`.
- Negative: write contention under bursts (risk R1). Mitigation: short transactions, IMMEDIATE mode, a 20 s busy timeout, retention in batches of 100.
- Negative: no `SELECT ... FOR UPDATE`. Concurrency uses conditional updates instead (ADR-012).
- Rule for all migrations: Django ORM operations only, no SQLite-specific SQL, except the append-only triggers (data-model 4.12, decided yes), written with `RunSQL` guarded by `connection.vendor`, a reverse, and the PostgreSQL equivalent noted. Migrations never read environment variables (D-08f).
- Review trail: DBREV-001 changes 16 and 21, C-2, C-7, D-08e, Q1, Q5 are applied here (overview section 13).
