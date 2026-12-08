---
id: ADR-012
title: Report lifecycle state machine, append-only audit trail and optimistic concurrency
status: PROPOSED
owner: software-architect
updated: 2026-12-08
links: [ARCH-001, DATA-001, PROC-001, ADR-003, STORY-020, STORY-021, STORY-023, STORY-024, STORY-025, STORY-030, REQ-018, REQ-019, REQ-118, BR-06]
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
- There are no update or delete code paths for `report_events`, `report_internal_notes` and `staff_account_events`. The database-engineer decides in WP-002 whether SQLite triggers (`BEFORE UPDATE ... RAISE(ABORT)`) also enforce this. Recommended: yes, with a PostgreSQL equivalent noted. Deletes happen only through the report cascade at retention.
- Every status-changing staff form has a hidden `expected_status`. The service runs the conditional update; 0 rows means `ConcurrentChange`, which carries the actor name and time of the latest `STATUS_CHANGED` event. The view returns 409 with the STORY-020 AC4 message, and the report keeps the first decision.
- Edits that do not change status (redaction, category, location) are last-write-wins; each one is recorded in the history.
- Domain signals `report_submitted` and `report_status_changed` are sent with `transaction.on_commit`, so listeners (email, ADR-014) never see a rolled-back change.

## Consequences

- Positive: one table drives the UI, the services and the tests. The history is complete and immutable through the product, and no redacted text survives.
- Negative: services carry the audit duty. Mitigation: a test per service asserts the event row; code review checks it.
- Follow-up: WP-003 (lifecycle, events helper, signals, errors), WP-012 and WP-013 (services), WP-002 (optional triggers).
