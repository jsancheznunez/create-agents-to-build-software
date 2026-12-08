---
id: ADR-012
title: Report lifecycle state machine, append-only audit trail and optimistic concurrency
status: PROPOSED
owner: software-architect
updated: 2026-12-08
links: [ARCH-001, DATA-001, DBREV-001, SEC-014, PROC-001, ADR-003, STORY-020, STORY-021, STORY-023, STORY-024, STORY-025, STORY-030, REQ-018, REQ-019, REQ-118, BR-06]
---
# ADR-012: Report lifecycle state machine, append-only audit trail and optimistic concurrency

Approval type: team decision within ADR-001 and ADR-003 (no new dependency). PROPOSED with the design package.

## Context

- Statuses and transitions are exactly those in process.md 1.2. Anything else is refused with "This status change is not allowed." (BR-06, STORY-024 AC6).
- Every change to a report is recorded with date-time and actor, and cannot be edited through the product (REQ-019, REQ-118, STORY-025 AC2).
- Redaction keeps **no** old text anywhere in the product (STORY-023 AC1).
- Two moderators may act on the same report: the first decision stands, and the second sees "This report was already reviewed by <name> at <time>." (STORY-020 AC4).
- SQLite has no row locks (ADR-003).

## Options considered

| Topic | Option | Pros | Cons |
|---|---|---|---|
| Lifecycle | A Pure-Python transition table in `reports/domain/lifecycle.py`, used by services and views | No dependency, trivially unit-tested, the UI lists only allowed next statuses | Our own code |
| | B `django-fsm` | Decorator-based | Deprecated by its maintainers in favour of another package (an M3 dependency on a moving target) |
| Audit | A Append-only `report_events` rows written by the services in the same transaction as the change | Exactly what STORY-025 needs. Stores no old text | Services must remember to write events (tests enforce it) |
| | B `django-simple-history` | Automatic | Stores full old rows, including redacted text: **breaks STORY-023 AC1** |
| Concurrency | A Conditional update `UPDATE reports SET ... WHERE id = :id AND status = :expected` and check the row count | Works on SQLite and PostgreSQL. No locks held | The form must carry the expected status |
| | B Integer version column | Detects every concurrent edit | More plumbing for edits where last-write-wins is fine |
| | C `SELECT ... FOR UPDATE` | Familiar | Not supported by SQLite |

## Decision

We will use **A / A / A**.

- `ALLOWED_TRANSITIONS` (contracts.md section 8.3) is the single source of truth. `check_transition(from, to)` raises `TransitionNotAllowed`. Views offer only `allowed_next(status)`. A direct POST of a disallowed transition gets 409 and the message.
- Every service that changes a report calls `reports.services.events.record_event(...)` inside the same `transaction.atomic()` block. `details` holds non-personal facts only (data-model 4.5). Redaction events say which field changed, never the old or new text.
- There are no update or delete code paths for `report_events`, `report_internal_notes` and `staff_account_events`. **Decided (DBREV-001 Q3, SEC-014): SQLite triggers `BEFORE UPDATE ... RAISE(ABORT)` also enforce it** on all three tables (data-model 4.12; WP-002, including `staff/migrations/0002`). No DELETE trigger: deletes happen only through the report cascade at retention.
- Every status-changing staff form has two hidden fields: `expected_status` and `expected_changed_at` (the report's `status_changed_at` as UTC ISO-8601 with microseconds). The service runs `UPDATE reports SET ... WHERE id = :id AND status = :expected_status AND status_changed_at = :expected_changed_at` and sets `status_changed_at = now`. This closes the ABA gap (A holds RESOLVED, B reopens and resolves again, A's stale action would otherwise apply) (DBREV-001 C-1, change 15). 0 rows means `ConcurrentChange`, which carries the actor name and time of the latest `STATUS_CHANGED` event. The view returns 409 with the STORY-020 AC4 message, and the report keeps the first decision.
- Preconditions that are check-then-act (approve and reverse-rejection need a map point and every photo decided): the map point is backed by the `reports` CHECK C3, and an `IntegrityError` from it is mapped to the same 400 "Set a map point before publishing." Photo decisions only move out of `PENDING`, so the photo precondition is race-safe (DBREV-001 C-3).
- Reverse-rejection clears `rejection_reason` **and** `duplicate_of_id`; reopen clears `closure_reason` and `duplicate_of_id` (CHECK C6, D-03).
- Edits that do not change status (redaction, category, location) are last-write-wins; each one is recorded in the history. Edits of location, location text or email on an anonymised report are refused with `ReportLocked` (409; CHECK C8).
- Domain signals `report_submitted` and `report_status_changed` are sent with `transaction.on_commit`, so listeners (email, ADR-014) never see a rolled-back change.

## Consequences

- Positive: one table drives the UI, the services and the tests. The history is complete and immutable through the product, and no redacted text survives.
- Negative: services carry the audit duty. Mitigation: a test per service asserts the event row; code review checks it.
- Negative: one more hidden form field per status form; a stale page always gets 409, even when the intermediate changes were harmless. Acceptable: the message tells the moderator who acted.
- Follow-up: WP-003 (lifecycle, events helper with the `details` key allow-list, signals, errors), WP-012, WP-013 and WP-018 (services and forms with `expected_changed_at`), WP-002 (triggers, CHECKs).
