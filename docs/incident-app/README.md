# Community Incident Reporting (prototype)

> **Independent community tool, not an official Miami-Dade County service.**
> It is not connected to the County, does not send reports to the County, and promises no response time or repair.
> All data in the demo is **fictional demo data**. **Not for real use.** For emergencies call 911.

A web app where residents report local problems (for example a pothole or a broken streetlight) by choosing a category, placing a pin on a map, describing the issue and optionally adding photos. Moderators review each report before it becomes public. Everyone can browse published reports on a list and a map. English and Spanish.

Status: version 0.1.0-prototype, local only, unreleased. See [CHANGELOG](../../CHANGELOG.md).

## Documents

| Document | For | Content |
|---|---|---|
| [run-guide.md](run-guide.md) | Anyone who wants to run it | Exact commands with and without Docker |
| [user-guide.md](user-guide.md) | Reporters and moderators | Walkthrough |
| [technical.md](technical.md) | Developers | Architecture, configuration, tests, security, limitations |

## What is built

| Area | State |
|---|---|
| Emergency check and 911 guidance, report wizard (category, map pin or typed location, description, up to 3 photos, review, submit) | Built |
| Reference number and status lookup | Built |
| Public list, map and report page (published reports only) | Built |
| Staff sign-in, moderation queue, approve or reject reports and photos, history | Built |
| Staff accounts (admin creates accounts) | Built |
| Retention worker (anonymise or delete old reports) | Built, covered by automated tests, not exercised in a live run |
| 40 fictional demo reports and 3 demo staff accounts | Built |
| English and Spanish | Built; Spanish is a draft needing native review |
| Editing or redacting published reports, moving reports to in progress, resolved or closed, search and filters, email updates, category and settings screens, CSV export, address search | **Not built** (deferred, ISS-008) |

## Known limitations (read before demoing)

- Moderators can only approve or reject reports and photos. Published reports cannot be redacted or corrected in the UI.
- A report with only a typed location cannot be published (no screen to set a map point, ISS-009). Place a map pin.
- Rate limits are shared by all visitors when run in Docker (everyone looks like one client).
- No TLS, no multi-factor sign-in, no backups, no encryption at rest.
- The Spanish text is a draft and needs review by a native speaker.
- The 311 contact facts are only partly verified (ISS-005). Legal review has not happened (ISS-003).
- Docker files were never run by the team, and tests ran on Python 3.13, not 3.12 (ISS-006, ISS-010).
- Browser-side behaviour (map, "use my location", layout) was not tested in a browser.

More detail: [technical.md](technical.md#known-limitations).
