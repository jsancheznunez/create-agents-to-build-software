---
id: APPROVAL-SUMMARY-001
title: Design summary for CEO approval (M1, with the M3, M4 and M6 items)
status: IN_REVIEW
owner: software-architect
updated: 2026-12-08
links: [ARCH-001, DATA-001, CONTRACTS-001, WP-PLAN-001, TM-001, SECREQ-001, DBREV-001, DEVOPS-001, ADR-001, ADR-002, ADR-003, ADR-004, ADR-005, ADR-006, ADR-007, ADR-008, ADR-009, ADR-010, ADR-011, ADR-012, ADR-013, ADR-014, ADR-015]
---
# Design summary for approval

Input for the PM's approval request. Detail: `overview.md` (section 13 maps every review finding), `data-model.md`, `contracts.md`, `work-packages.md`, ADR-001 to ADR-015.

## What will be built

A local, Docker-based prototype of a public, non-emergency incident reporting web app for the Miami-Dade area. The public reports an issue in 4 steps (no account), gets a reference and can look it up. Moderators publish or reject each report and photo. Published reports appear on a list and a map with the location rounded to about 100 m. Data is anonymised or deleted after 12 months. The app is English and Spanish, and meets WCAG 2.2 AA. It is not published or deployed; that would need a separate M7 approval.

## Stack and architecture (M1)

| Decision | Choice | ADR |
|---|---|---|
| Language and framework | Python 3.12, Django 5.2 LTS, one modular monolith (13 apps) | ADR-001 |
| UI | Server-rendered HTML that works without JavaScript; small JS enhancements; no front-end build | ADR-002 |
| Database | SQLite (WAL) on a Docker volume, kept portable to PostgreSQL | ADR-003 |
| Hosting | Local Docker Compose only: `web`, `worker` (hourly housekeeping), optional Mailpit. One command on a fresh clone, no `.env` needed | ADR-004 |
| Staff sign-in | Django auth, Argon2id, two roles, lock after 5 failures per email and network, 30 min idle and 12 h session limits | ADR-005 |

Other ADRs (team-level or M3/M4): drafts and references (006), photos (007), abuse protection without CAPTCHA (008), maps (009), service-area boundary (010), i18n (011), lifecycle and audit (012), retention (013), email to a local mailbox (014), test tooling (015). **All 15 ADRs are PROPOSED** and become ACCEPTED with the APR id once approved.

## External services and new dependencies (M3)

| Item | Licence | Use |
|---|---|---|
| Django, Pillow, argon2-cffi, gunicorn, WhiteNoise | BSD-3, MIT-CMU, MIT, MIT, MIT | Runtime libraries |
| Leaflet 1.9.4 (vendored) | BSD-2 | Map |
| OpenStreetMap tiles (browser loads them) | ODbL data, usage policy | Map background; already allowed by decision D7. The only outbound traffic |
| US Census county boundary (vendored) | Public domain | Service-area check |
| Mailpit container image | MIT | Local test mailbox; only if the optional email stories are built |
| Dev and test only: pytest, pytest-django, Ruff, mypy, django-stubs, pip-audit, uv, Playwright, axe-core, gitleaks (optional CI binary) | MIT, BSD, Apache-2.0, MPL-2.0 (axe-core, test-only, unmodified) | Quality checks |

No GPL or AGPL, no SaaS, no API keys. The reviews added no new dependency except the optional gitleaks binary.

## Personal data (M4)

| Data | Kept | Removed |
|---|---|---|
| Exact location of a report | Staff only | Anonymised at 12 months (rounded public point kept) |
| Description and location text (may contain personal details until moderated) | Description public after moderation | **Location text removed at anonymisation** (PM decision; can be a street address). The moderated description stays public (OQ-08, for the CEO to confirm) |
| Reporter email (optional, off by default until the email stories ship) | Masked for staff | Unsubscribe, anonymisation |
| Photos (metadata removed by re-encoding) | Public only when a moderator approves each photo | Anonymisation or deletion |
| Unpublished (SUBMITTED, REJECTED) reports | Staff only | Deleted at 12 months |
| Unsubmitted drafts | Server session | About 25 h |
| Network address, typed sign-in email | Only as a keyed hash in rate-limit counters | 24 h |
| Staff names and emails, audit trail | Staff area | Never deleted (accounts deactivated) |
| Generated secrets and demo passwords | Data volume, owner-only file mode | Volume reset |

Prototype limits (not for real use): no encryption at rest, no backups, no TLS, no MFA; the local test mailbox keeps emails until reset; OpenStreetMap receives visitors' IP addresses and the map area viewed (stated in the privacy notice).

## Cost and time (M6)

**$0.** No paid service, licence or hosting. The reviews add work to 3 foundation packages (WP-001 L+, WP-002 and WP-004 M+), with no new package and no change to the critical path (7 sequential runs).

## Risks

| Risk | Mitigation |
|---|---|
| Not production-ready (no TLS, MFA, encryption, backups) | Local only; listed in the final report; required before any real use |
| Docker not verified in the build sandbox | Smoke and image checks run on a machine with Docker before the demo; reported honestly |
| Inside Docker every visitor shares one address, so rate limits are global on the laptop | Documented; limits configurable; proxy setting ready for later |
| SQLite write contention | Short transactions, 20 s busy timeout; PostgreSQL exit criteria in ADR-003 |
| Image decoder vulnerabilities | Latest Pillow, audit in CI, three formats, size and pixel caps |
| Legal and records duties unknown (ISS-003) | Prototype only; counsel before any launch |

Specialist verdicts: database APPROVE WITH CHANGES, ops APPROVE WITH CHANGES, security 1 High and 8 Medium findings with must-fix design changes. All requested changes are applied. The one High finding (unbounded upload size) is closed in the design.

## Recommendation

Approve the design as proposed: the M1 stack and architecture, the M3 list, the M4 data handling (including removing location text and keeping the moderated description public after anonymisation), and the $0 budget (M6). Step 4 (task planning) can then start.
