---
id: NFR-001
title: Non-functional requirements
status: IN_REVIEW
owner: business-analyst
updated: 2026-12-08
links: [PRD-001, RES-001, ISS-001, ISS-002, ISS-003, SEC-003, SEC-004, SEC-008, SEC-012]
---
# Non-functional requirements

Each requirement states a measurable target and how QA verifies it. "Public pages" means every page reachable without signing in. "Staff pages" means every page behind the staff sign-in. "Story trace" lists the stories whose ACs must respect the requirement. "All public stories" means STORY-001 to STORY-018 and STORY-036 to STORY-037; "all staff stories" means STORY-019 to STORY-035 and STORY-038 to STORY-039.

Numbers marked (AS) are labelled assumptions chosen for the prototype; the PM or the CEO can change them.

## 1. Accessibility (G5)

| ID | Requirement | Measure and verification | Priority | Story trace |
|---|---|---|---|---|
| REQ-101 | Public and staff pages conform to **WCAG 2.2 Level AA** | 0 AA failures in an automated scan (an open-source checker such as axe-core) of every page template; plus a manual check of the report flow with keyboard only and with one screen reader (NVDA or VoiceOver) | MUST | All public stories, all staff stories |
| REQ-102 | Every function is usable with a keyboard alone, with a visible focus indicator, and no keyboard trap. This includes setting a map point (for example moving the map with arrow keys and placing the point at the centre) | Manual keyboard walkthrough of STORY-003 to STORY-010 and STORY-020 to STORY-024 | MUST | STORY-005, STORY-006, all public stories, all staff stories |
| REQ-103 | A report can be submitted **without using the map at all** (text location description, STORY-006). No action requires dragging (WCAG 2.5.7) or precise pointer gestures | Manual test: submit using only a screen reader and keyboard | MUST | STORY-005, STORY-006 |
| REQ-104 | Layout reflows to a **320 CSS px** wide viewport without horizontal scrolling of text and without loss of function; text resizes to 200% | Manual test at 320 px and 200% zoom | MUST | All public stories |
| REQ-105 | No CAPTCHA puzzle, image challenge or time limit blocks submission (abuse protection must be invisible to the user, REQ-010). Any session or form time-out gives a warning and a way to extend | Review of STORY-011 behaviour; manual test | MUST | STORY-010, STORY-011 |
| REQ-106 | Form errors are listed in text, linked to their fields, announced to screen readers, and do not rely on colour alone. Input is kept after an error. Status values are shown as text, not only colour or map-marker colour | Manual and automated test of every form | MUST | STORY-004 to STORY-012, STORY-014, STORY-021, STORY-024 |

## 2. Security

Scope: the prototype runs locally, but it must be built as if it could later face the internet. The security-engineer refines this in step 3.

| ID | Requirement | Measure and verification | Priority | Story trace |
|---|---|---|---|---|
| REQ-110 | Staff pages and staff actions require a signed-in staff account. Public users can never call a staff action, even directly | Automated tests: each staff action returns "not authorised" without a session and with a moderator session for admin-only actions | MUST | All staff stories |
| REQ-111 | Role checks: administrators only for staff accounts, categories and settings (STORY-031 to STORY-033); moderators for everything else in the staff area | Automated permission tests | MUST | STORY-019, STORY-031, STORY-032, STORY-033 |
| REQ-112 | Staff passwords: at least 12 characters, checked against a list of common passwords, stored only as a salted slow hash. Sign-in errors **and lockout behaviour** do not reveal whether the account exists: an unknown email gets exactly the same messages and refusals as a known one (SEC-003) | Unit tests; integration test comparing 6 attempts with a known and an unknown email; code review | MUST | STORY-019, STORY-031 |
| REQ-113 | Sign-in lockout per **email and network** (PM decision 2026-12-08, SEC-004): after **5** failed sign-ins for one email from one network within 15 minutes, further attempts for that email from that network are refused for **15 minutes**, even with the correct password (AS values). Attempts for the same email from another network are not locked. Idle session timeout **30 minutes**; absolute session lifetime **12 hours** (AS) | Automated tests (the other-network case at unit or integration level, because local Docker clients share one network) | MUST | STORY-019 |
| REQ-114 | Uploads: only JPEG, PNG and WebP accepted, checked by file content and not only by name; at most 10 MB each and 3 per report; images are re-processed so that no embedded metadata survives; uploads are never executed or served from a location that could run code | Tests with renamed files, oversized files, and photos containing GPS EXIF | MUST | STORY-008, STORY-022 |
| REQ-115 | Protection against the OWASP Top 10 basics: injection, cross-site scripting (all user text is escaped when shown), cross-site request forgery on every state-changing form, security headers, no stack traces shown to users | Security review in step 6 (security-engineer); automated tests for XSS in description and notes | MUST | All public stories, all staff stories |
| REQ-116 | Reference numbers are not guessable: at least 1 in 1,000,000,000 chance of hitting a valid reference with one random guess at 100,000 stored reports, combined with the lookup rate limit (AS-05) | Design review; test that references are not sequential | MUST | STORY-010, STORY-012 |
| REQ-117 | No secrets, passwords or keys in the repository or documentation. Demo staff passwords are generated per install on first start (PM decision 2026-12-08, SEC-008) and shown only by the documented credentials command; they never appear in console output or logs. Any value supplied through environment configuration uses placeholders in `.env.example` | Repository and documentation scan; log capture after a fresh start | MUST | STORY-035 |
| REQ-118 | Every staff action that changes a report or an account is recorded with actor and date-time (the history of STORY-025 plus account events) and cannot be edited through the product | Automated test | MUST | STORY-025, STORY-031 |

## 3. Privacy and data protection (G6)

Not legal advice. The legal position is deferred (D9, ISS-003, OQ-06). These are product rules that follow the CEO's decisions D4, D5 and D8.

| ID | Requirement | Measure and verification | Priority | Story trace |
|---|---|---|---|---|
| REQ-120 | **Data minimisation.** The only personal data the product may collect from reporters is: the optional email, the optional photos, and the free text and location they choose to enter. No name, phone, address, account or device identifier fields. Adding a field needs CEO approval (M4) | Review of every form and stored record | MUST | STORY-007, STORY-008, STORY-009 |
| REQ-121 | **Public data never contains personal data.** No public page, map, list, lookup result, export or public data response contains: the email, photo metadata, the exact location, internal notes, staff identities, or the assignee | Automated tests that inspect public responses for these fields; manual review | MUST | STORY-012, STORY-014, STORY-015, STORY-016, STORY-038 |
| REQ-122 | Network addresses and similar technical identifiers are never stored with a report. They may be held transiently for rate limiting for at most 24 hours (AS-06) | Design review; data inspection | MUST | STORY-010, STORY-011 |
| REQ-123 | **Location rounding.** Public coordinates are derived from the exact location by rounding to a grid of about 100 m. The public point is always within 150 m of the exact point and is the same every time it is shown | Automated test with known points | MUST | STORY-014, STORY-016 |
| REQ-124 | **Photo metadata.** No stored or served photo contains EXIF, GPS, XMP or IPTC metadata | Automated test with a GPS-tagged sample | MUST | STORY-008, STORY-022 |
| REQ-125 | **Retention.** Personal data is removed on the schedule in AS-07 / STORY-034, including the location description of published reports (PM decision 2026-12-08). The retention period is a setting, default 12 months | Automated test with back-dated reports | MUST | STORY-034, STORY-033 |
| REQ-126 | **Privacy notice** in English and Spanish (STORY-018), reachable from every public page and from the report form, stating that the product is a prototype | Content check | MUST | STORY-018 |
| REQ-127 | Email addresses are used only for updates about the report they were given with. No marketing, no sharing. Every email has a working unsubscribe link | Content check; test | SHOULD | STORY-009, STORY-013 |

## 4. Performance and capacity (prototype)

Measured on the local Docker Compose demo with **1,000 seeded reports** on a typical developer laptop. These are prototype targets, not production SLAs.

| ID | Requirement | Measure and verification | Priority | Story trace |
|---|---|---|---|---|
| REQ-130 | Public pages: Largest Contentful Paint **at most 2.5 s** under browser throttling for a mid-range phone on "Fast 4G", excluding map tile download time | Browser performance audit (for example Lighthouse) on home, report form, map/list and detail pages | SHOULD | STORY-003, STORY-010, STORY-014, STORY-016 |
| REQ-131 | Server responses for page and data requests (excluding photo upload): 95th percentile **at most 500 ms** at **20 concurrent users** | Simple load test script in step 6 | SHOULD | All public stories, all staff stories |
| REQ-132 | A submission with 3 photos of 10 MB each completes or fails with a clear message; it never hangs without feedback. Upload progress is shown | Manual test with throttled network | MUST | STORY-008, STORY-010 |
| REQ-133 | The public map stays responsive with 1,000 published reports: it shows **capped markers** (at most a configurable number, newest first; the cap value is set in design) and says when the cap applies. **The list is complete**: every published report that matches is reachable in the list, never capped. Markers are not clustered (PM decision 2026-12-08, ui-spec DEC-13) | Manual test with 1,000 published reports: the map shows the cap number of markers and the capped notice; the list count equals the number of published reports | SHOULD | STORY-014 |

## 5. Internationalisation (G5)

| ID | Requirement | Measure and verification | Priority | Story trace |
|---|---|---|---|---|
| REQ-140 | The public interface is complete in **English and Spanish**: pages, buttons, errors, emails, category names and hints, status labels, notices, and the privacy notice. The staff interface is English in this release (AS-09) | Translation-key coverage check: 0 missing keys for EN and ES on public pages | MUST | STORY-017, STORY-013, STORY-018, STORY-004 |
| REQ-141 | Spanish texts are reviewed by a native speaker before any demo outside the team (AS-13). Until then they are marked "draft" in the translation source | Review sign-off recorded by the PM | SHOULD | STORY-017 |
| REQ-142 | No user-facing text is hard-coded. Dates, times and numbers are formatted for the selected language; times are shown in the America/New_York time zone | Code review; test | MUST | All public stories |
| REQ-143 | Adding a language (Haitian Creole next) needs only new translation files and a configuration entry, with no code change | Demonstration in step 6: add a test language with one translated key | MUST | STORY-017 |
| REQ-144 | Configurable texts (STORY-033), category names and category hints are stored per language | Test | MUST | STORY-032, STORY-033, STORY-004 |

## 6. Operability, platform and licensing

| ID | Requirement | Measure and verification | Priority | Story trace |
|---|---|---|---|---|
| REQ-150 | The prototype starts with **one documented command** (Docker Compose) on Linux, macOS or Windows with Docker installed, and is usable within 5 minutes of the start on a machine that already has the images | Fresh-clone test by QA | MUST | STORY-035 |
| REQ-151 | $0: no paid services, no API keys needed to run the demo. All components are free and open source with licences recorded in the design | Licence list review in step 3 | MUST | STORY-035, STORY-005 |
| REQ-152 | No real email is sent by the prototype. Emails are captured by a local test mailbox that a tester can open (AS-08) | Test | SHOULD | STORY-013 |
| REQ-153 | Maps follow the OpenStreetMap tile policy (visible attribution "© OpenStreetMap contributors", no bulk download or pre-seeding) and the tile source is configurable. Any geocoding follows the Nominatim policy (at most 1 request per second, no search-as-you-type, cached) | Review; visual check of attribution; the privacy notice names OpenStreetMap as a recipient of tile requests (SEC-012) | MUST | STORY-005, STORY-014, STORY-016, STORY-018, STORY-036 |
| REQ-154 | Supported browsers: current and previous major versions of Chrome, Edge, Firefox and Safari on desktop; Safari on iOS 17 or later; Chrome on Android 12 or later | Smoke test on at least one desktop and one mobile browser | MUST | All public stories |
| REQ-155 | Without JavaScript-based map support (for example map tiles not loading), a report can still be submitted using the text location description | Manual test with tiles blocked | SHOULD | STORY-006 |
| REQ-156 | Application errors are logged locally without personal data (no emails, no exact locations, no description text in logs) | Log inspection during QA | MUST | All public stories, all staff stories |
