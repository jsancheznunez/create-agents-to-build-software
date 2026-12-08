---
id: ADR-003
title: SQLite in WAL mode as the database, kept portable to PostgreSQL
status: PROPOSED
owner: software-architect
updated: 2026-12-08
links: [ARCH-001, DATA-001, ADR-004, ADR-012, ADR-013, REQ-131, REQ-150, REQ-151, REQ-125]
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

We will use **option A, plus option C's portability check as an optional CI job** (database-engineer decides in WP-002).

Connection settings (Django 5.1+ SQLite `OPTIONS`, set in `config/database.py`, owned by WP-002):

| Setting | Value | Why |
|---|---|---|
| `journal_mode` | `WAL` | Readers do not block the writer |
| `synchronous` | `NORMAL` | Safe with WAL, faster commits |
| `foreign_keys` | `ON` | Enforce the FKs in data-model.md |
| `busy_timeout` / Django `timeout` | 20 s | Wait for the write lock instead of failing |
| `transaction_mode` | `IMMEDIATE` | Take the write lock at `BEGIN`, which avoids lock-upgrade deadlocks |
| `secure_delete` | `ON` | Deleted and redacted content is overwritten in the file |
| `temp_store` | `MEMORY` | Avoid temp files with personal data |

After each retention run: `PRAGMA wal_checkpoint(TRUNCATE)` (ADR-013).

Database file: `/data/db.sqlite3` on the named volume `appdata`. Tests use a temporary file database per test session.

**Exit criteria to PostgreSQL** (a new ADR when any is met): more than one app host; a real deployment; `database is locked` errors in the REQ-131 load test; a need for full-text search beyond `LIKE`.

## Consequences

- Positive: one fewer container; instant reset; nothing to configure.
- Positive: strong deletion hygiene with `secure_delete`.
- Negative: write contention under bursts (risk R1). Mitigation: short transactions, IMMEDIATE mode, a 20 s busy timeout, retention in batches of 100.
- Negative: no `SELECT ... FOR UPDATE`. Concurrency uses conditional updates instead (ADR-012).
- Rule for all migrations: Django ORM operations only, no SQLite-specific SQL, except optional append-only triggers that the database-engineer writes with a PostgreSQL equivalent noted.
