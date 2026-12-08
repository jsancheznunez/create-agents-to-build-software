---
id: APR-001
title: Approve the solution design (stack, architecture, data, external components, ADR-001 to ADR-015)
type: M1 (with M3 items)
status: APPROVED (CEO delegation)
requested: 2026-12-08
decided: 2026-12-08
links: [ADR-001, ADR-002, ADR-003, ADR-004, ADR-005, ADR-009, ADR-010, ADR-014, ADR-015]
---
## Decision needed
Approve the solution design (stack, architecture, data, external components, ADR-001 to ADR-015).

## Context
Step 3 produced the design in project/architecture/ (see approval-summary.md). Django 5.2 modular monolith, server-rendered UI (no non-Python UI, so no TypeScript ADR needed), SQLite on a Docker volume, local Docker Compose. M3 items: Django, Pillow, argon2-cffi, gunicorn, WhiteNoise, Leaflet (vendored), OpenStreetMap tiles loaded by the browser, US Census county boundary (vendored), optional Mailpit, dev/test tools. No paid service, no API key, no geocoder, no county integration. Specialist reviews (database, security, devops) are applied; the one High security finding is closed in the design.

## Options
| A. Design as proposed (recommended) | Minimal moving parts, $0, all MUST stories covered | Not production-ready (no TLS, MFA, encryption at rest, backups) | 15 MUST work packages | Low for a local prototype |
| B. Postgres/PostGIS + SPA | More scalable | Heavier, more dependencies and effort | Higher | Medium |

## Recommendation
Option A: it matches the CEO's scope (local prototype, $0, free/open-source only).

## Impact if approved / if rejected
Approved: step 4 can start and the ADRs become ACCEPTED under this APR. Rejected: step 3 is redone.

## CEO decision
Delegated decision. The CEO's sentence, verbatim (2026-12-06): "Please proceed with a solution wiotut asking me any question"

Decided under the CEO's standing delegation of 2026-12-06; reviewed by the CEO at step 9.
