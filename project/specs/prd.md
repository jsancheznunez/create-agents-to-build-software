---
id: PRD-001
title: Community incident reporting prototype (Miami-Dade area) - Product requirements
status: IN_REVIEW
owner: business-analyst
updated: 2026-12-08
links: [BRIEF-001, RES-001, ISS-001, ISS-002, ISS-003, SEC-001, SEC-002, SEC-003, SEC-004, SEC-008, SEC-011, SEC-012, SEC-016]
---
# Product requirements document (PRD)

Companion files:
- `project/specs/stories.md`: user stories STORY-001 to STORY-039, with Given/When/Then ACs
- `project/specs/nfr.md`: non-functional requirements REQ-101 and up
- `project/specs/process.md`: report lifecycle, submission and moderation flows (Mermaid)

This document says **what** the product does and **why**. It does not choose technology. That is step 3 (software-architect).

## 1. Overview and problem statement

**Request (verbatim, BRIEF-001):** "create an application to manage incidents in Miami Dade County accesible for the public to enter incidents".

**Problem.** People in Miami-Dade County see non-emergency problems in public spaces every day: potholes, broken streetlights, illegal dumping, flooding. They often don't know where to report them, don't want to give personal details, or can't easily follow up. Some people also report emergencies in the wrong place, which costs time.

**Product.** An **independent community tool**, delivered as a **local prototype**. Members of the public (anonymous allowed) report a non-emergency issue with a category, a location, a description and up to 3 photos. A small team of **moderators** reviews each report, removes personal data, publishes it with a rounded location, and tracks it to resolution. Reporters follow progress with a reference number. The product **does not send reports to Miami-Dade County**. It always points people to 911 for emergencies and to the county's official non-emergency channel (311) for official service requests.

**Fixed decisions (CEO, BRIEF-001 section 9; not reopened here):**

| # | Decision |
|---|---|
| D1 | Independent community tool. No county name, seal or logo as product branding. A visible "not an official Miami-Dade County service" notice |
| D2 | Stand-alone. Permanent pointers to 911 and to the county's official non-emergency channel. No county integration |
| D3 | Non-emergency community issues only, 8-12 categories. A small group of moderators with a staff login, plus an administrator |
| D4 | Anonymous reports allowed. Optional email. Up to 3 optional photos, with EXIF/GPS stripped, hidden until moderated |
| D5 | Reports are public only after moderation, with the location rounded to about 100 m and no personal data |
| D6 | English and Spanish at launch. Haitian Creole later. The UI is i18n-ready |
| D7 | $0 budget. Free and open-source components only. OpenStreetMap |
| D8 | Retention 12 months, then personal data is deleted or anonymised |
| D9 | Legal: prototype only (accepted risk, ISS-003) |
| D10 | Release: local Docker Compose prototype with seeded demo data. No public deployment |
| D11 | WCAG 2.2 AA |
| D12 | Emergency-misuse safeguards (ISS-002) are requirements: a permanent 911 banner, an "is this an emergency?" check, no emergency categories, no response-time promises |

## 2. Users and personas

| Role | Access | Description |
|---|---|---|
| Reporter | Public, no account | Submits a report and follows it by reference number |
| Viewer | Public, no account | Browses published reports on a map or list |
| Moderator | Staff login | Reviews, publishes or rejects, redacts, categorises, assigns and updates reports |
| Administrator | Staff login | Everything a moderator can do, plus staff accounts, categories and settings |

### Personas (illustrative, fictional)

| Persona | Who | Context and needs | Frustrations | Key stories |
|---|---|---|---|---|
| **P1 Marisol, 58, Hialeah resident** | Spanish is her first language. Uses a mid-range Android phone. Moderate digital skills | Wants to report flooding on her street in Spanish in a few taps, without creating an account or giving her name | Long forms, English-only sites, being asked for personal details | STORY-003 to STORY-010, STORY-017 |
| **P2 Dev, 31, commuter and visitor** | Cycles through Miami daily. English. iPhone | Reports a pothole on the spot with a photo and his phone location. Wants an email when something changes | Not knowing whether anyone saw the report | STORY-005, STORY-008, STORY-009, STORY-012, STORY-013 |
| **P3 Rose, 44, blind screen-reader user** | Uses a screen reader and keyboard on a laptop. English, also speaks Haitian Creole | Reports a blocked sidewalk near home. Can't use a map by dragging a pin. Needs a non-map way to give the location | Inaccessible maps, CAPTCHAs, time limits | STORY-006, STORY-017, REQ-101 to REQ-106 |
| **P4 Luis, 39, volunteer moderator** | Part-time, bilingual (English and Spanish). Laptop | Clears the queue quickly, removes personal data and faces before publishing, keeps the status honest | Spam, duplicates, unclear reports, no history of who did what | STORY-019 to STORY-030 |
| **P5 Grace, 50, administrator** | Runs the community tool. Laptop | Adds or removes moderators, maintains categories and the official-channel text, trusts that old personal data is deleted | Stale official contact details, accounts of people who left | STORY-031 to STORY-035 |

## 3. Goals and success metrics

The goals come from BRIEF-001 section 3. The measures are sharpened for a **local prototype**: each one is checkable by QA or by a short moderated usability test on the demo.

| # | Goal | Success measure (prototype) | How it is checked | Stories |
|---|---|---|---|---|
| G1 | Anyone can report an incident quickly from a phone or desktop, without an account | (a) A first-time user submits a report with category, device location and description in **under 3 minutes** (median of at least 5 moderated test runs). (b) The happy path needs **at most 5 screens after the home page** (Home is not counted): emergency check, what and where, details, review, confirmation. (c) No account or personal data is needed to submit | QA timing script plus usability test | STORY-003 to STORY-011, STORY-017 |
| G2 | Each report captures what, where and when in a usable form | **100%** of submitted reports have a category, a description and a location (map point or text location description). **100%** of published reports have a map point. Every report has a submitted date-time | Validation ACs; database check on demo data | STORY-004 to STORY-008, STORY-023 |
| G3 | Reports can be triaged, assigned, given a status and closed | **100%** of reports have exactly one current status and a complete, time-stamped history of every status change, with the actor. Moderators can carry a report from SUBMITTED to RESOLVED or CLOSED without leaving the staff area | Process ACs; audit-trail check | STORY-019 to STORY-031 |
| G4 | Reporters can follow what happened to their report | **100%** of submissions return a reference number on screen. Looking up a valid reference shows the current status and the public history. If STORY-009 and STORY-013 are built: with an email given, every status change sends a notification (to the local test mailbox in the prototype) | Lookup and notification ACs | STORY-010, STORY-012, STORY-013, STORY-016 |
| G5 | The service is usable by everyone in the county | **WCAG 2.2 AA**: 0 open AA failures in the automated scan and in the manual keyboard and screen-reader check of the public pages. **100%** of public UI text is available in English and Spanish. A report can be submitted without using a map | Accessibility audit; translation-key coverage check | STORY-006, STORY-017, REQ-101 to REQ-106, REQ-140 to REQ-144 |
| G6 | The service is safe: no emergency misuse, no impersonation, minimal personal data | The 911 banner and the "not an official service" notice are on **100%** of public pages. The emergency check is shown before **100%** of new reports. **0** emergency categories. **0** public pages or responses contain an email, a photo's metadata or an exact location. Personal data older than the retention period: **0** records after the retention job runs | Content checks; privacy test cases; retention test | STORY-001 to STORY-004, STORY-011, STORY-014, STORY-018, STORY-022, STORY-023, STORY-034 |

## 4. Scope: MVP and later (MoSCoW)

Full story list and ACs: `project/specs/stories.md`.

**MVP cut = all MUST stories (25).** The prototype cannot be demonstrated as decided without them. **Plan target = MUST + SHOULD (35)** if the step 4 plan has capacity. COULD stories are built only if time remains. WON'T items are listed in section 8.

| Priority | Stories |
|---|---|
| MUST (P0) | STORY-001, 002, 003, 004, 005, 006, 007, 008, 010, 011, 012, 014, 016, 017, 018, 019, 020, 021, 022, 023, 024, 025, 031, 034, 035 |
| SHOULD (P1) | STORY-009, 013, 015, 026, 027, 028, 029, 030, 032, 033 |
| COULD (P2) | STORY-036, 037, 038, 039 |

Counts: **MUST 25, SHOULD 10, COULD 4, total 39.**

**Coupling rules for the plan:**
- STORY-009 (optional email) and STORY-013 (email notifications) ship together or not at all. If they slip, the email field is **not shown**: collecting an email that is never used would break data minimisation (REQ-120).
- STORY-008 (photo upload) must not ship without STORY-022 (photo moderation).
- STORY-036 (address search) needs confirmation that the CEO's "OpenStreetMap" decision covers the public Nominatim service, or an M3 approval (OQ-03). The MUST location path does not depend on it.

## 5. Functional requirements

Each requirement traces to at least one story, and each story traces back (section 5.1). Non-functional requirements (REQ-101 and up) are in `project/specs/nfr.md`.

| ID | Requirement | Priority | Goal | Stories |
|---|---|---|---|---|
| REQ-001 | Every public page shows a permanent emergency notice: call 911, the text-to-911 option, and "this app is not monitored for emergencies" | MUST | G6 | STORY-001, STORY-033 |
| REQ-002 | Every public page shows that the product is an independent community tool, not an official Miami-Dade County service, with a pointer to the county's official non-emergency channel. The product uses no county name, seal or logo as its own branding | MUST | G6 | STORY-002, STORY-018 |
| REQ-003 | Before a new report starts, the reporter answers an "is this an emergency?" check. A "yes" leads to 911 guidance and does not open the form | MUST | G6 | STORY-003 |
| REQ-004 | Reports use a fixed set of 8-12 non-emergency categories (section 7.2). No category describes an emergency. Each category has a short description and, where relevant, an emergency hint | MUST | G2, G6 | STORY-004, STORY-032 |
| REQ-005 | A report has a location: a map point (set by tapping or clicking the map, by keyboard, or from the device location) or, as an accessible alternative, a text location description. Map points must be inside the service area | MUST | G2, G5 | STORY-005, STORY-006, STORY-036 |
| REQ-006 | A report has a description (10-2000 characters) and an optional "noticed on" date that is not in the future | MUST | G2 | STORY-007 |
| REQ-007 | A reporter may attach 0-3 photos (JPEG, PNG or WebP, at most 10 MB each). All embedded metadata (EXIF, GPS) is removed before storage. Photos are never public until a moderator approves each one | MUST | G2, G6 | STORY-008, STORY-022 |
| REQ-008 | A reporter may give an email address, used only to send updates about that report. Each email offers a one-click unsubscribe | SHOULD | G4, G6 | STORY-009, STORY-013 |
| REQ-009 | On submission the reporter gets a reference number that is unique, not sequential and not guessable | MUST | G4 | STORY-010 |
| REQ-010 | The submission and lookup functions are protected against automated abuse without third-party CAPTCHA services | MUST | G6 | STORY-011 |
| REQ-011 | Anyone with a reference number can see that report's current status, its public status history, and the rejection reason if it was rejected. Nothing personal is shown | MUST | G4 | STORY-012 |
| REQ-012 | Published reports are browsable on a map and in a list, with a detail page. Only moderated reports appear. Public locations are rounded to about 100 m. No personal data is shown | MUST | G4, G6 | STORY-014, STORY-015, STORY-016, STORY-037 |
| REQ-013 | The public interface is available in English and Spanish, switchable on every page | MUST | G5 | STORY-017 |
| REQ-014 | A privacy notice and an "about this service" page explain what data is collected, why, who sees it, the retention period, and the prototype status | MUST | G6 | STORY-018 |
| REQ-015 | Staff sign in with individual accounts. There are two roles, moderator and administrator. Administrators manage staff accounts | MUST | G3 | STORY-019, STORY-031 |
| REQ-016 | Moderators work from a queue of reports awaiting review and approve (publish) or reject each one with a reason | MUST | G3 | STORY-020, STORY-021 |
| REQ-017 | Before publishing, moderators can redact the description, correct the category and location, and approve or hide each photo | MUST | G3, G6 | STORY-022, STORY-023 |
| REQ-018 | Published reports move through the lifecycle statuses in `project/specs/process.md`, with an optional public note on each change. Reopening is possible | MUST | G3, G4 | STORY-024, STORY-030 |
| REQ-019 | Every change to a report (status, category, location, redaction, photo decision, assignment) is recorded with date-time and actor, and shown to staff | MUST | G3 | STORY-025 |
| REQ-020 | Staff can assign a report to a moderator and add internal notes that are never public | SHOULD | G3 | STORY-026, STORY-027 |
| REQ-021 | Duplicates can be linked to an original report | SHOULD | G3 | STORY-028, STORY-037 |
| REQ-022 | Staff can search and filter all reports and see summary counts | SHOULD | G3 | STORY-029, STORY-039 |
| REQ-023 | Administrators maintain categories and the configurable texts and settings (official-channel text, retention period) without code changes | SHOULD | G3, G6 | STORY-032, STORY-033 |
| REQ-024 | Personal data is deleted or anonymised automatically when a report is older than the retention period (default 12 months) | MUST | G6 | STORY-034, STORY-033 |
| REQ-025 | The prototype starts with a seeded, fictional demo dataset and demo staff accounts | MUST | all | STORY-035 |
| REQ-026 | Staff can export published, non-personal report data as CSV | COULD | G3 | STORY-038 |
| REQ-027 | A reporter can search for an address to place the map point (submit-on-demand, not search-as-you-type) | COULD | G1, G5 | STORY-036 |
| REQ-028 | No product text promises or implies a response time, a repair, or that the report reaches the county. Wherever the public status labels "Open" or "Being followed up" are shown (lookup result, public report page, browse page, status emails), the same view shows the status disclaimer (section 7.3) saying that status describes follow-up by community moderators and that no response time or repair is promised | MUST | G6 | STORY-002, STORY-010, STORY-012, STORY-013, STORY-014, STORY-016, STORY-024 |
| REQ-029 | While the prototype runs with the seeded demo dataset (REQ-025), every page, public and staff, shows a footer label "Prototype with fictional demo data" (Spanish: "Prototipo con datos de demostración ficticios") so that no viewer mistakes demo reports for real ones | MUST | G6 | STORY-035 |

### 5.1 Traceability: story to requirements

| Story | Requirements | Story | Requirements |
|---|---|---|---|
| STORY-001 | REQ-001 | STORY-021 | REQ-016 |
| STORY-002 | REQ-002, REQ-028 | STORY-022 | REQ-007, REQ-017 |
| STORY-003 | REQ-003 | STORY-023 | REQ-017 |
| STORY-004 | REQ-004 | STORY-024 | REQ-018, REQ-028 |
| STORY-005 | REQ-005 | STORY-025 | REQ-019 |
| STORY-006 | REQ-005 | STORY-026 | REQ-020 |
| STORY-007 | REQ-006 | STORY-027 | REQ-020 |
| STORY-008 | REQ-007 | STORY-028 | REQ-021 |
| STORY-009 | REQ-008 | STORY-029 | REQ-022 |
| STORY-010 | REQ-009, REQ-028 | STORY-030 | REQ-018 |
| STORY-011 | REQ-010 | STORY-031 | REQ-015 |
| STORY-012 | REQ-011, REQ-028 | STORY-032 | REQ-004, REQ-023 |
| STORY-013 | REQ-008, REQ-028 | STORY-033 | REQ-023, REQ-024, REQ-001 |
| STORY-014 | REQ-012, REQ-028 | STORY-034 | REQ-024 |
| STORY-015 | REQ-012 | STORY-035 | REQ-025, REQ-029 |
| STORY-016 | REQ-012, REQ-028 | STORY-036 | REQ-027, REQ-005 |
| STORY-017 | REQ-013 | STORY-037 | REQ-021, REQ-012 |
| STORY-018 | REQ-014, REQ-002 | STORY-038 | REQ-026 |
| STORY-019 | REQ-015 | STORY-039 | REQ-022 |
| STORY-020 | REQ-016 | | |

Every REQ-001 to REQ-029 appears in this table, and every story appears in section 5. The NFR-to-story trace is in `project/specs/nfr.md`.

## 6. Non-functional requirements (summary)

Full text, measures and verification methods: `project/specs/nfr.md`.

| Area | IDs | Headline |
|---|---|---|
| Accessibility | REQ-101 to REQ-106 | WCAG 2.2 AA, keyboard and screen-reader use, a non-map location path, 320 px reflow, no CAPTCHA puzzles |
| Security | REQ-110 to REQ-118 | Staff auth with lockout and session timeout, role checks on every staff action, upload validation, OWASP Top 10 basics, no secrets in the repo |
| Privacy | REQ-120 to REQ-127 | Data minimisation, no IP addresses stored with reports, rounded public location, metadata stripping, retention, privacy notice |
| Performance | REQ-130 to REQ-133 | Page and API response targets on the local demo with 1,000 seeded reports |
| Internationalisation | REQ-140 to REQ-144 | English and Spanish, no hard-coded text, a new language by adding translations only |
| Operability and platform | REQ-150 to REQ-156 | One-command Docker Compose start, $0, open-source licences, OSM usage policy, supported browsers |

## 7. Constraints, business rules and reference data

### 7.1 Constraints

| # | Constraint | Source |
|---|---|---|
| C1 | Geographic scope: Miami-Dade County, Florida | BRIEF-001 |
| C2 | Public web UI, mobile-first, no app install | BRIEF-001 |
| C3 | Python by default. Another language (for example browser TypeScript) needs an ADR | CLAUDE.md |
| C4 | $0. Free or open-source components. No paid services. External services need approval unless covered by D7 | D7, BRIEF-001 standing delegation |
| C5 | Local Docker Compose prototype. Nothing is deployed or made public without an M7 approval | D10 |
| C6 | No personal data beyond D4 (optional email, optional photos). Adding any other personal field needs CEO approval (M4) | D4, BRIEF-001 standing delegation |
| C7 | OSM tile usage policy: visible attribution, no bulk download or pre-seeding of tiles. Public Nominatim: at most 1 request per second, no autocomplete | RES-001 section 5 (VERIFIED) |

### 7.2 Category set (proposal, 12 categories)

Based on RES-001 section 4 (researcher's proposal, built from PARTLY verified 311 service types). Seeded at first start. Administrators can edit them later (STORY-032). The emergency-hint texts are drafts for UX and native-speaker review.

| # | Category (EN) | Short description | Emergency hint (shown when selected) |
|---|---|---|---|
| 1 | Pothole or road damage | Holes, cracks, sunken pavement on a public road | If the damage has just caused a crash or someone is hurt, call 911 |
| 2 | Streetlight or traffic signal | Light out or flickering, signal fault | If a traffic signal is out and the intersection is dangerous now, call 911 |
| 3 | Sidewalk or curb damage | Broken, raised or blocked sidewalk, trip hazard | (none) |
| 4 | Flooding or drainage | Standing water on a street, blocked storm drain | If water is entering a home or a vehicle is trapped, call 911 |
| 5 | Illegal dumping or litter | Dumped waste, trash piles in public places | If you see dumping happening right now, call 911 |
| 6 | Missed pickup or bulky waste | Missed garbage, recycling or bulky-waste pickup | (none) |
| 7 | Fallen tree or debris | A tree, branch or debris on a road or sidewalk | If power lines are down or the road is blocked dangerously, stay away and call 911 |
| 8 | Abandoned vehicle | A vehicle that appears abandoned on a public street | (none) |
| 9 | Overgrown lot or property condition | Overgrown vacant lot, derelict property | (none) |
| 10 | Mosquitoes or standing water | Breeding sites such as standing water in containers or pools | (none) |
| 11 | Animal concern | Stray or dead animal | If an animal is injured, dangerous or attacking, call 911 |
| 12 | Other non-emergency issue | Anything else that is not an emergency | If anyone is in danger, call 911 |

Routing to specific county or city departments is **not** part of the product (D2), and RES-001 marks category owners as UNVERIFIED.

### 7.3 Official-channel and 911 texts (configurable, draft)

These texts are configuration, not code (STORY-033), and carry a "last verified" date. The facts are from RES-001 and are **PARTLY verified**: the official miamidade.gov page could not be fetched. **A human must re-check them before any demo to outside people (OQ-01).**

| Text | Draft (EN) | Basis |
|---|---|---|
| Emergency banner | "Emergency, or a crime or fire in progress? Call 911. If you cannot speak safely, you can text 911. This app is not monitored for emergencies." | RES-001 section 2 (text-to-911 VERIFIED) |
| Official channel | "This is an independent community tool. It is not an official Miami-Dade County service and does not send your report to the County. To request County service, call 311 (or 305-468-5900) or visit miamidade.gov/311. Some cities, such as Miami Beach, have their own channels." | RES-001 section 1 (PARTLY) |
| Hours | "311 hours: Mon-Fri 7am-7pm, Sat 8am-5pm (may change)" | RES-001 1.2 (PARTLY). Shown only on the About page, with the "last verified" date |
| Status disclaimer | "Status describes follow-up by community moderators, not by the County. No response time or repair is promised." (Spanish draft: "El estado describe el seguimiento de los moderadores comunitarios, no del Condado. No se promete ningún plazo de respuesta ni reparación.") | REQ-028, AS-10, ui-spec UQ-04. Shown wherever "Open" or "Being followed up" is shown publicly |
| Demo label | "Prototype with fictional demo data" (Spanish: "Prototipo con datos de demostración ficticios") | REQ-029, ui-spec UQ-09. Footer of every page while running with seed data |

### 7.4 Business rules

| # | Rule |
|---|---|
| BR-01 | Nothing a reporter submits is public until a moderator approves it. Photos need their own approval |
| BR-02 | Public views never show the reporter's email, photo metadata, the exact location, internal notes, staff identities or the assignee |
| BR-03 | The public location is the exact location rounded to about 100 m. The same report always shows the same public point |
| BR-04 | A rejection always has a reason from a fixed list: spam or advertising; emergency (call 911); outside the service area; offensive or abusive; personal or private matter (not a public-space issue); duplicate of another report; cannot be published (unremovable personal data) |
| BR-05 | A closure (CLOSED) always has a reason: duplicate; please use the official County channel (311); could not be verified; no longer relevant. The official-channel reason is shown publicly as "Closed: please use the official County channel (311)" (Spanish draft: "Cerrado: use el canal oficial del Condado (311)"). It must never be worded as "referred", "forwarded" or "sent" to the County, because the product does not send reports anywhere (REQ-028, D2) |
| BR-06 | Report statuses and allowed transitions are only those in `project/specs/process.md` |
| BR-07 | The retention clock starts at the submission date-time. Default 12 months |
| BR-08 | Reporter-entered text (descriptions, location descriptions) is shown in the language it was written in. It is not machine-translated |
| BR-09 | A public status note may be at most 500 characters and must not contain personal data (moderator guidance; the product warns but cannot enforce) |

## 8. Out of scope (WON'T in this release)

| Item | Why |
|---|---|
| Sending, forwarding or exporting reports to Miami-Dade County, 311, Open311 or any city system | D2. RES-001 recommends mirroring Open311 field names in the data model to keep this cheap later (design input) |
| Emergency handling, dispatch, alerts, or keyword detection that triggers 911 prompts | D12 chose the checklist approach (ISS-002 option 1) |
| Public user accounts, logins, "my reports" | D4: anonymous with optional email |
| Comments, upvotes, "me too", social sharing | Abuse and moderation load. Duplicate linking (STORY-028) covers repeats |
| Haitian Creole | D6: a later release. REQ-143 keeps the UI ready for it |
| Native iOS and Android apps | BRIEF-001 non-goals |
| SMS, push notifications, real outbound email | D7 ($0, no external services). The prototype delivers email to a local test mailbox |
| Automatic face or licence-plate blurring | Effort. Moderators hide photos instead (STORY-022) |
| Machine translation of reports | Cost and accuracy (BR-08) |
| Multi-factor authentication for staff | Prototype scope. Recommended before any real use (OQ-07) |
| Public-records request handling, legal hold, redaction workflows for records law | D9 legal deferred. ISS-003 |
| Public deployment, hosting, monitoring, backups | D10 |

## 9. Assumptions

Each assumption is a labelled default chosen without asking the CEO (per the PM's instruction). The PM may log them in `project/issues.md`.

| ID | Assumption | Affects |
|---|---|---|
| AS-01 | The 12 categories in section 7.2 are the starting set. Administrators can change them | REQ-004 |
| AS-02 | The service area is Miami-Dade County. The prototype may validate against an approximate county boundary (source chosen in design). RES-001's bounding box is UNVERIFIED and must not be used as the boundary without checking | REQ-005, STORY-005 |
| AS-03 | Description length 10-2000 characters; location description 5-300 characters; public status note at most 500 characters; internal note at most 2000 characters | STORY-006, 007, 024, 027 |
| AS-04 | Photo formats JPEG, PNG and WebP. HEIC is not accepted in the prototype (most phone browsers convert it on upload; if not, the user sees a clear error) | STORY-008 |
| AS-05 | Submission limit: 5 reports per hour from the same network address. Lookup limit: 20 lookups per 10 minutes. Values are configurable | STORY-011, STORY-012 |
| AS-06 | Network addresses may be used transiently for rate limiting (kept no longer than 24 hours) and are never stored with a report | REQ-122 |
| AS-07 | Retention: at 12 months after submission, the email, photos, exact location and location description are deleted, and rejected or never-moderated reports are deleted completely. Published reports stay public in anonymised form (moderated description, category, rounded location, dates, status history). The location description is removed because it can hold an exact street address, which would defeat removing the exact point (PM decision 2026-12-08, database-review R-1) | STORY-034, STORY-016 |
| AS-08 | In the prototype, email is delivered to a local test mailbox (no real sending) | STORY-013, REQ-152 |
| AS-09 | The staff interface is English-only in this release, with all text externalised so it can be translated later. The public interface is English and Spanish | STORY-017, REQ-140 |
| AS-10 | Statuses IN_PROGRESS and RESOLVED describe the moderators' follow-up, not county work (glossary). Wording must not imply official action | REQ-028 |
| AS-11 | There is no automatic closing of stale reports in this release | process.md |
| AS-12 | ~~Demo staff credentials come from environment configuration~~ Superseded 2026-12-08 by a PM decision: demo staff passwords are generated per install on first start and shown only by the documented credentials command. No fixed demo password exists in the repository or documentation (SEC-008) | STORY-035, REQ-117 |
| AS-13 | Spanish texts are drafted by the team and are marked for review by a native speaker before any demo outside the team | REQ-141 |

## 10. Open questions

No question blocks step 3. Each has a working assumption, so design can proceed.

| ID | Question | Working assumption | Owner | Blocking? |
|---|---|---|---|---|
| OQ-01 | Are the 311 phone numbers, hours and URL correct today? (RES-001 could only read search summaries) | Use the RES-001 texts as configurable values with a "last verified" date. Re-check before any outside demo | PM (a human check) | No |
| OQ-02 | Which boundary source defines the service area? | Architect picks an open boundary dataset; until then, out-of-area reports can also be rejected by moderators (BR-04) | software-architect | No |
| OQ-03 | Does the CEO's "OpenStreetMap" decision cover the public Nominatim geocoder, or is it a new external service (M3)? | STORY-036 is COULD and stays unbuilt until the PM confirms. The MUST location paths (map, device location, text) need no geocoder | PM (M3 check) | No |
| OQ-04 | Are the 12 categories right for the CEO? | Use AS-01. The CEO reviews them at step 9 | PM / CEO at step 9 | No |
| OQ-05 | Who reviews the Spanish texts? | AS-13 | PM | No |
| OQ-06 | Does Chapter 119 or any privacy law apply if the tool is ever used for real? | Prototype only (D9, ISS-003). Not legal advice. Counsel before any real use | CEO with counsel | No (deferred) |
| OQ-07 | Is MFA needed for staff? | Not in the prototype. Recommended before any real use | security-engineer at step 3 | No |
| OQ-08 | Should anonymised published reports stay visible indefinitely after retention? | Yes (AS-07). Revisit with counsel. Partly resolved 2026-12-08: the location description is deleted at anonymisation (PM decision, database-review R-1); the moderated description stays | CEO at step 9 | No |

### 10.1 Clarifications applied (PM decisions, 2026-12-06)

| Source | Decision | Changed |
|---|---|---|
| ui-spec UQ-01 | The "at most 5 screens" count (G1b, STORY-010 AC6) excludes Home. The screens are: emergency check, what and where, details, review, confirmation | G1, STORY-010 AC6, process.md section 2 |
| ui-spec UQ-04 | Closure reason "Referred to the official channel" becomes "Closed: please use the official County channel (311)". Public labels "Open" and "Being followed up" carry a status disclaimer (no response time promised) | BR-05, REQ-028, section 7.3, glossary, process.md 1.1, STORY-012 AC7, STORY-013 AC2, STORY-014 AC6, STORY-016 AC6 and AC7, STORY-024 AC7 |
| ui-spec UQ-09 | Footer demo label on every page while running with seed data, MUST | REQ-029, section 7.3, glossary, STORY-035 AC7 and AC8 |

### 10.2 Change log

| Date | Source | Change | Artifacts changed |
|---|---|---|---|
| 2026-12-08 | PM decision; ui-spec UQ-05 and DEC-13 (change request 9.4) | Browse map: markers are **capped** (newest first, configurable cap set in design), not clustered or grouped. The list is always complete. A text says when the map is capped | REQ-133 (nfr.md), STORY-014 AC1, new STORY-014 AC7, glossary "Marker cap" |
| 2026-12-08 | PM decision; security-requirements section 16, SEC-003, SEC-004 | Sign-in lockout is per **email and network**: 5 failures in 15 minutes lock that email from that network for 15 minutes, even with the right password. Known and unknown emails get exactly the same responses. The owner can still sign in from another network | REQ-112, REQ-113 (nfr.md), STORY-019 AC3 replaced, new STORY-019 AC8 and AC9, glossary "Sign-in lockout" |
| 2026-12-08 | PM decision; security-requirements section 16, SEC-008 | Demo staff passwords are **generated on first start** per install and shown only by the credentials command. No fixed demo password anywhere in the repository or documentation | AS-12 superseded, REQ-117 (nfr.md), STORY-035 AC3 changed, new STORY-035 AC9 and AC10 |
| 2026-12-08 | PM decision; database-review R-1 (OQ-08) | At anonymisation the **location description is deleted** as well as the email, photos and exact location | AS-07, OQ-08, REQ-125 (nfr.md), STORY-034 AC1, STORY-016 AC5, process.md section 4, glossary "Anonymisation" |
| 2026-12-08 | security-requirements section 16, SEC-001, SEC-002 | Upload abuse: an oversized total upload is refused before storage; photo uploads per network per hour are limited (30, configurable). The draft is kept in both cases | STORY-008 new AC7 and AC8 |
| 2026-12-08 | security-requirements section 16, SEC-012 | The privacy notice names OpenStreetMap as receiving the visitor's network address and the map area viewed | STORY-018 new AC5; STORY-018 now also traces to REQ-153 (nfr.md trace updated) |
| 2026-12-08 | security-requirements section 16, SEC-011 | The emergency banner's first line must contain "911"; the `tel:911` link is not editable | STORY-033 new AC6 and AC7; STORY-033 now also traces to REQ-001 (section 5 and 5.1 updated) |
| 2026-12-08 | security-requirements section 16, SEC-016 (and SR-136) | The CSV export carries the public report id, never the reference number. Formula protection also covers a leading tab or carriage return | STORY-038 AC1, AC2, AC3; glossary "Public report id" |

## 11. Glossary

| Term | Meaning in this product |
|---|---|
| **Incident / issue / report** | A non-emergency problem in a public space in Miami-Dade County, as submitted by a member of the public. "Report" is the record in the product. The product never handles emergencies |
| **Reporter** | The person who submits a report. May be anonymous |
| **Viewer** | Anyone browsing published reports |
| **Staff** | Moderators and administrators, who sign in |
| **Moderator** | A staff member who reviews, publishes, rejects, redacts and updates reports |
| **Administrator** | A staff member with moderator rights plus management of staff accounts, categories and settings |
| **Category** | One of the non-emergency report types (section 7.2) |
| **Emergency hint** | A short text shown for a category that says when to call 911 instead |
| **Emergency check** | The question asked before every new report: is anyone in danger, or is this happening now? |
| **Emergency banner** | The permanent notice on every public page telling people to call or text 911 |
| **Official non-emergency channel** | The county's own service-request channel, Miami-Dade 311 (details PARTLY verified, RES-001). The product points to it but never sends anything to it |
| **Independence notice** | The text saying the product is not an official Miami-Dade County service |
| **Reference number** | The unique, non-guessable code a reporter receives after submitting, used to look up the status |
| **Status** | A report's current lifecycle state: SUBMITTED, APPROVED, REJECTED, IN_PROGRESS, RESOLVED, CLOSED. These are product values, not the document status vocabulary. Definitions: `project/specs/process.md` |
| **Moderation** | A moderator's review of a SUBMITTED report, ending in approval (publication) or rejection |
| **Publish / approve** | Making a report public. A report is "published" when its status is APPROVED, IN_PROGRESS, RESOLVED or CLOSED |
| **Rejection reason** | The fixed-list reason a report was not published (BR-04) |
| **Closure reason** | The fixed-list reason a published report was closed (BR-05). The official-channel reason reads "Closed: please use the official County channel (311)"; it never says the report was referred or sent to the County |
| **Public note** | A short text a moderator adds to a status change, visible to the public and to the reporter |
| **Internal note** | A staff-only note on a report. Never public |
| **Redaction** | A moderator editing the description to remove personal or inappropriate content. The removed text is not kept |
| **Exact location** | The map point the reporter set. Seen only by staff |
| **Public (rounded) location** | The exact location rounded to about 100 m, shown publicly |
| **Location description** | Free text describing where the issue is ("corner of X and Y, north side"). Used as the accessible alternative to the map |
| **Service area** | The geographic area where reports are accepted: Miami-Dade County |
| **Duplicate** | A report about the same issue as an earlier report, linked to that original |
| **Retention period** | How long personal data is kept: 12 months from submission by default |
| **Anonymisation** | Removing personal data (email, photos, exact location, location description) from a report so it no longer relates to an identifiable person |
| **Public report id** | The short id in a published report's public page address. It is not secret and is not the reference number. Used in exports and links |
| **Marker cap** | The maximum number of report markers drawn on the Browse map (newest first). The list below the map is never capped |
| **Sign-in lockout** | After 5 failed sign-ins for one email from one network within 15 minutes, further attempts for that email from that network are refused for 15 minutes. It behaves the same whether or not the email has an account |
| **EXIF** | Metadata embedded in photo files (camera, time, often GPS position). Always removed |
| **Demo dataset** | The fictional seeded reports and accounts that the prototype starts with |
| **Demo label** | The footer text "Prototype with fictional demo data" shown on every page while the demo dataset is in use (REQ-029) |
| **Status disclaimer** | The text shown next to the public labels "Open" and "Being followed up" saying that status is community moderators' follow-up and that no response time or repair is promised (REQ-028) |
| **Open311** | An open standard for civic issue reports. Not implemented. Its field names may be mirrored (RES-001) |
| **WCAG 2.2 AA** | The W3C Web Content Accessibility Guidelines, version 2.2, conformance level AA |
