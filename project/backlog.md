---
id: BACKLOG-001
title: Backlog for the incident reporting prototype
status: ACTIVE
owner: project-manager
updated: 2026-12-08
links: [WP-PLAN-001, APR-001]
---
# Backlog

One TASK per work package (project/architecture/work-packages.md, which holds the files owned, SR ids and tests for each). Statuses: TODO, IN_PROGRESS, IN_REVIEW, IN_QA, DONE, BLOCKED, CANCELLED. Review loop: 2 rounds then architect arbitrates. Test and fix loop: 3 rounds per story then CEO escalation.
Local branches only. Never push, merge to main, tag or deploy. Branch per task: `feat/TASK-###-<slug>` merged into the integration branch `incident-app-work` (not main).

| TASK | WP | Title | Owner | Priority | Order | depends_on | Stories | Size | Sprint | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| TASK-001 | WP-001 | Project skeleton, shell layout, i18n and test harness | software-developer | MUST | 1 | - | 001, 002, 017, 035 AC7-8, REQ-029 | L | 1 (wave 0) | DONE |
| TASK-002 | WP-002 | Data model, migrations and reference data | database-engineer | MUST | 2 | TASK-001 | 004 (seed), 025 (storage) | M | 1 (wave 1) | DONE |
| TASK-003 | WP-003 | Domain core: lifecycle, references, geo, events, selectors, throttle | software-developer | MUST | 3 | TASK-002 | 005 AC5, 011, 012, 014, 016, 024 AC6, 025 | L | 1 (wave 2) | DONE |
| TASK-004 | WP-004 | Packaging, Compose and CI | devops-engineer | MUST | 4 | TASK-001 | 035 AC4, REQ-150, REQ-151 | M | 1 (wave 1) | DONE |
| TASK-005 | WP-005 | Photo pipeline and serving | software-developer | MUST | 5 | TASK-003 | 008, 022 | M | 1 (wave 3) | DONE |
| TASK-006 | WP-006 | Report flow 1: draft, emergency check, 911 guidance, what and where | software-developer | MUST | 6 | TASK-003 | 003, 004, 005, 006, 017 AC3 | M | 1 (wave 3) | DONE |
| TASK-007 | WP-007 | Report flow 2: details, photos, review, submit, confirmation | software-developer | MUST | 7 | TASK-005, TASK-006 | 007, 008, 010, 011, 002 AC3, 018 AC3 | L | 2 (wave 4) | TODO |
| TASK-008 | WP-008 | Home, About, Privacy and Lookup | software-developer | MUST | 8 | TASK-003 | 002 AC3, 012, 018, 011 AC4 | M | 1 (wave 3) | DONE |
| TASK-009 | WP-009 | Browse: list, map, map-points API, public report page | software-developer | MUST | 9 | TASK-003, TASK-005 | 014, 016 | M | 2 (wave 4) | TODO |
| TASK-010 | WP-010 | Staff sign-in, sessions and timeouts | software-developer | MUST | 10 | TASK-003 | 019 | M | 1 (wave 3) | DONE |
| TASK-011 | WP-011 | Staff accounts and password change | software-developer | MUST | 11 | TASK-010 | 031 | M | 2 (wave 4) | DONE |
| TASK-012 | WP-012 | Moderation 1: queue, detail, history, approve/reject, photo decisions | software-developer | MUST | 12 | TASK-005, TASK-010 | 020, 021, 022, 025 | L | 2 (wave 4) | TODO |
| TASK-013 | WP-013 | Moderation 2: redact and correct, status changes | software-developer | MUST | 13 | TASK-006, TASK-012 | 023, 024 | M | 2 (wave 5) | DEFERRED |
| TASK-014 | WP-014 | Retention and housekeeping worker | software-developer | MUST | 14 | TASK-005 | 034 | M | 2 (wave 4) | DONE |
| TASK-015 | WP-015 | Demo data seeding and the no-stubs check | software-developer | MUST | 15 | TASK-007, TASK-011, TASK-013 | 035 AC1-3, AC5-6 | M | 2 (wave 6) | TODO |
| TASK-016 | WP-016 | Email updates (local mailbox) | software-developer | SHOULD | 16 | TASK-007, TASK-013 | 009+013 | M | - (not scheduled) | DEFERRED |
| TASK-017 | WP-017 | Public filters and staff search | software-developer | SHOULD | 17 | TASK-009, TASK-012 | 015, 029 | M | - (not scheduled) | DEFERRED |
| TASK-018 | WP-018 | Teamwork and lifecycle extras | software-developer | SHOULD | 18 | TASK-013 | 026-028, 030 | M | - (not scheduled) | DEFERRED |
| TASK-019 | WP-019 | Admin: categories, texts, retention period | software-developer | SHOULD | 19 | TASK-011, TASK-014 | 032, 033 | M | - (not scheduled) | DEFERRED |
| TASK-020 | WP-020 | Could-haves: nearby, CSV export, counts | software-developer | COULD | 20 | TASK-007, TASK-012 | 037-039 | M | - (not scheduled) | DEFERRED |

Review: every TASK goes to code-reviewer (APPROVE or REQUEST_CHANGES) before IN_QA. QA (step 6) owns tests/e2e and tests/perf. Optional TASK-016 to TASK-020 are scheduled only if MUST work and QA finish with time left; otherwise they are listed as not built in the final report.
