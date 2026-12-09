# Status - Miami-Dade public incident reporting app
Current step: 9 - Present (WAITING ON CEO: APPROVE or REQUEST CHANGES)        Updated: 2026-12-09
Overall: AMBER-GREEN - prototype built, 1603 tests pass, no S1/S2 bugs; scope reduced (ISS-008); final report presented.

| Step | Status | Owner | Output |
|---|---|---|---|
| 1 Receive requirements | DONE | project-manager | project/brief.md (section 9 has the CEO answer) |
| 2 Analyse | DONE | business-analyst (+ux, researcher) | project/specs/, project/design/, project/research/ |
| 3 Design (+ APR M1) | DONE | software-architect | project/architecture/ (15 ADRs, contracts, 20 WPs, reviews) |
| 4 Organise tasks | DONE | project-manager | project/backlog.md, project/sprints/ |
| 5 Build | DONE | software-developer | src/, tests/ |
| 6 Test | DONE | qa-tester | project/qa/ |
| 7 Fix | DONE | software-developer | fixes + regression tests |
| 8 Document | DONE | documentation-specialist | README, docs/, CHANGELOG.md |
| 9 Present | IN_PROGRESS (presented, waiting on CEO) | project-manager | project/delivery/final-report.md |

## Task tracker
| Task | Owner | Status | Notes |
|---|---|---|---|
| Brief and status | project-manager | DONE | |
| Research RES-001 (311, Ch.119, OSM) | technical-researcher | DONE | 311 facts PARTLY verified (ISS-005) |
| Specs: PRD, 39 stories (25 MUST), NFR, process | business-analyst | DONE | REQ-029 demo footer added |
| UX flows, wireframes, UI spec | ux-ui-designer | DONE | Spanish copy needs native review |
| Architecture, ADRs, contracts, WPs | software-architect | DONE | |
| DB / security / devops reviews | specialists | DONE | applied |
| APR M1/M4/M6 | project-manager | DONE | project/approvals/ |
| Backlog and sprints | project-manager | DONE | project/backlog.md (TASK-001..020; 15 MUST), sprints 1-2 |
| TASK-001 skeleton | software-developer | DONE (reviewed) | 9f7c6a9 |
| TASK-002+003 data model, domain core | software-developer | DONE (reviewed) | b537086 |
| TASK-005 photos | software-developer | DONE (reviewed) | f1eb230 |
| TASK-008, 010, 011 pages, staff sign-in, accounts | software-developer | DONE (reviewed) | bec83be |
| TASK-006+007 report wizard | software-developer | DONE (reviewed) | f8df4f6 |
| TASK-009, 012, 014 browse, moderation, retention | software-developer | DONE (reviewed) | 88a3607; 1590 tests pass |
| TASK-004 packaging, TASK-015 demo seed, wizard Spanish | software-developer | DONE (reviewed) | caa3a11, 1a85a5d; Docker unverified |
| Code review batch, QA rounds 1-2, security review, FIX-round-1, docs | reviewer, qa, security, developer, docs | DONE | see project/reviews, qa, security, docs/incident-app; BUG-001 accepted (ISS-009) |
| TASK-013, 016, 017, 018, 019, 020 | - | DEFERRED | scope reduction, ISS-008 |

## Approvals
| APR | Type | Subject | Status | Decided |
|---|---|---|---|---|
| APR-001 | M1 (+M3) | Solution design, ADR-001..015 | APPROVED (CEO delegation) | 2026-12-08 |
| APR-002 | M4 | Personal data handling | APPROVED (CEO delegation) | 2026-12-08 |
| APR-003 | M6 | $0 budget, free/OSS only | APPROVED (CEO delegation) | 2026-12-08 |

## Problems
| ISS | Severity | Summary | Status |
|---|---|---|---|
| ISS-001 | High | Impersonating the county | Mitigated by Q1 A (independent branding + notice) |
| ISS-002 | High | Emergency misuse | Requirements in specs (911 banner, gate) |
| ISS-003 | Medium | Legal/records/retention | Open: prototype only, accepted risk, final report |
| ISS-004 | Low | Geocoder/OSM external service | Resolved by assumption: no geocoder |
| ISS-005 | Low | 311 facts partly verified | Open: human check before outside demo |
| ISS-006 | Low | uv denied; tests on host Python 3.13 | Mitigated, in final report |
| ISS-008 | Medium | Scope reduced to fit usage budget: TASK-013 and optional tasks deferred | Logged; CEO reviews at step 9 |
| ISS-007 | Low | Leaflet 1.9.3 vendored instead of 1.9.4 | Mitigated, in final report |

## Decisions log
| Date | Decision | By |
|---|---|---|
| 2026-12-06 | CEO answer to Q1-Q8, verbatim: "Please proceed with a solution wiotut asking me any question". Recommended option applied to each question (mapping in brief.md section 9); standing delegation for in-scope approvals, reviewed at step 9 | CEO (sentence); mapping by main session |
| 2026-12-06 | UQ-01 Home not counted in 5 screens; UQ-04 neutral closure wording; UQ-09 demo footer (REQ-029); UQ-05 no marker-cluster plugin; no geocoder (STORY-036 not built) | project-manager |
| 2026-12-08 | Security/DB/ops decisions inside scope: lockout per email+network (R6 option B); demo passwords generated on first start; location text nulled at anonymisation; marker cap 200 | project-manager |
| 2026-12-06 | Never push, merge to main, tag, publish or deploy; local prototype only | CEO instruction |

## Pending small items
- UX: stale UQ-01 line in ux-flows.md; Spanish for NEW strings in contracts section 15 (developers add them).

## Lean plan (usage budget limited, CEO instruction via main session)
Fewer, larger tasks: (1) TASK-002+003, (2) public side TASK-005,006,007,008,009, (3) staff side TASK-010..014, (4) TASK-004 packaging + TASK-015 seed. One batched code review of the whole build, QA + security, one fix round, docs. Optional TASK-016..020 not built.

## Scope reduction (M2, under CEO delegation)
Deferred: TASK-013 (moderator redact/correct and status changes after approval: reports can be approved or rejected but not moved to in-progress/resolved in the UI), TASK-016..020 (email updates, filters/search, teamwork, admin screens, extras). Lifecycle code exists in the domain core.

## Next up
CEO decision on project/delivery/final-report.md. On APPROVE nothing is merged, pushed, tagged or deployed (no M7 exists). On REQUEST CHANGES, route to step 2, 3 or 4.
