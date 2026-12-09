# Changelog

All notable changes to the incident reporting prototype are documented here. Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Pre-1.0: anything may change between versions.

## [0.1.0-prototype] - unreleased (local only)

Not published, tagged or deployed. Runs locally with fictional demo data. Not an official Miami-Dade County service.

### Added
- Emergency check with 911 guidance before the report form (STORY-001, 003).
- Report wizard: category, map pin or typed location, description, up to 3 photos, review, submit, reference number (STORY-004 to 008, 010).
- Report status lookup by reference (STORY-012).
- Public list, map and report pages for published reports; English and Spanish (STORY-014, 016, 017).
- About and Privacy pages (STORY-002, 018).
- Abuse protection: rate limits, honeypot, minimum submit time (STORY-011).
- Staff sign-in with lockout, moderation queue, approve or reject reports and photos, report history, staff accounts (STORY-019 to 022, 025, 031).
- Retention worker and admin settings page (STORY-034).
- 40 fictional demo reports and 3 generated-password demo accounts (STORY-035).
- `scripts/devctl.py` and `Makefile`: no-Docker run (`local`), Docker Compose commands, local checks (`ci`).
- Docker image and `compose.yaml` (never run).

### Known issues
- Not built (ISS-008): redact or correct published reports, in progress, resolved and closed status changes, email updates, search and filters, category and settings screens, export, address search.
- Typed-only location cannot be published (ISS-009, BUG-001). `/staff` without a slash returns 404 (BUG-002).
- Rate limits are global inside Docker. No TLS, multi-factor sign-in, backups or encryption at rest.
- Spanish is a draft; 311 facts partly verified (ISS-005); legal review pending (ISS-003).
- Docker and Python 3.12 unverified; no browser testing (ISS-006, ISS-010).

[0.1.0-prototype]: #010-prototype---unreleased-local-only
