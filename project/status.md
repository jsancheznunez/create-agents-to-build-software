# Status - Miami-Dade public incident reporting app
Current step: 3 - Design (architect re-delegated; APR M1 to follow)        Updated: 2026-12-06
Overall: GREEN - CEO answered Q1-Q8 (delegation), step 2 done, step 3 in progress.

| Step | Status | Owner | Output |
|---|---|---|---|
| 1 Receive requirements | DONE | project-manager | project/brief.md (section 9 has the CEO answer) |
| 2 Analyse | DONE | business-analyst (+ux, researcher) | project/specs/, project/design/, project/research/ |
| 3 Design (+ APR M1) | IN_PROGRESS | software-architect | project/architecture/ (overview, data-model drafted) |
| 4 Organise tasks | TODO | project-manager | project/backlog.md, project/sprints/ |
| 5 Build | TODO | software-developer | src/, tests/ |
| 6 Test | TODO | qa-tester | project/qa/ |
| 7 Fix | TODO | software-developer | fixes + regression tests |
| 8 Document | TODO | documentation-specialist | README, docs/, CHANGELOG.md |
| 9 Present | TODO | project-manager | project/delivery/final-report.md |

## Task tracker
| Task | Owner | Status | Notes |
|---|---|---|---|
| Brief and status | project-manager | DONE | |
| Research RES-001 (311, Ch.119, OSM) | technical-researcher | DONE | 311 facts PARTLY verified (ISS-005) |
| Specs: PRD, 39 stories (25 MUST), NFR, process | business-analyst | DONE | REQ-029 demo footer added |
| UX flows, wireframes, UI spec | ux-ui-designer | DONE | Spanish copy needs native review |
| Architecture (overview, data model drafted; rest pending) | software-architect | IN_PROGRESS | previous run was cut off |
| DB / security / devops reviews | specialists | TODO | after the architect |
| APR M1 solution design | project-manager | TODO | CEO delegation |

## Approvals
| APR | Type | Subject | Status | Decided |
|---|---|---|---|---|
| (none yet) | | M1 design, M4 personal data, M6 $0 budget follow step 3 | | |

## Problems
| ISS | Severity | Summary | Status |
|---|---|---|---|
| ISS-001 | High | Impersonating the county | Mitigated by Q1 A (independent branding + notice) |
| ISS-002 | High | Emergency misuse | Requirements in specs (911 banner, gate) |
| ISS-003 | Medium | Legal/records/retention | Open: prototype only, accepted risk, final report |
| ISS-004 | Low | Geocoder/OSM external service | Resolved by assumption: no geocoder |
| ISS-005 | Low | 311 facts partly verified | Open: human check before outside demo |

## Decisions log
| Date | Decision | By |
|---|---|---|
| 2026-12-06 | CEO answer to Q1-Q8, verbatim: "Please proceed with a solution wiotut asking me any question". Recommended option applied to each question (mapping in brief.md section 9); standing delegation for in-scope approvals, reviewed at step 9 | CEO (sentence); mapping by main session |
| 2026-12-06 | UQ-01 Home not counted in 5 screens; UQ-04 neutral closure wording; UQ-09 demo footer (REQ-029); UQ-05 no marker-cluster plugin; no geocoder (STORY-036 not built) | project-manager |
| 2026-12-06 | Never push, merge to main, tag, publish or deploy; local prototype only | CEO instruction |

## Pending small spec fixes
- BA: REQ-133 and STORY-014 "clustered markers" -> "capped markers, list is complete". UX: stale UQ-01 reference at ux-flows.md line 167.

## Next up
Architect finishes step 3 -> specialists review -> APR M1/M4/M6 -> step 4.
