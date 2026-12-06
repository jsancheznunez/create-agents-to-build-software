---
id: BRIEF-001
title: Public incident reporting application for Miami-Dade County
status: DRAFT
owner: project-manager
updated: 2026-12-06
links: [ISS-001, ISS-002, ISS-003]
---
# Project brief

## 1. CEO request (verbatim)

> "create an application to manage incidents in Miami Dade County accesible for the public to enter incidents"

Received 2026-12-06 through the main session. The request is recorded exactly as given, including its spelling.

## 2. PM interpretation (to be confirmed by the CEO)

A web application where **members of the public** can submit reports of **non-emergency local incidents** in Miami-Dade County (for example a pothole, a broken streetlight, illegal dumping or flooding). It also lets **some group of operators** review, categorise and track those reports to resolution ("manage incidents"). Who those operators are is open (Q3).

Not meant: an emergency or 911 dispatch system, or IT incident management (ITIL). Q3 confirms this.

## 3. Goals (draft, to be sharpened in step 2)

| # | Goal | Draft measure (confirmed in step 2) |
|---|---|---|
| G1 | Any resident or visitor can report an incident quickly from a phone or desktop | A report can be submitted in under 3 minutes, with no account if anonymous reports are allowed (Q4) |
| G2 | Each report captures what happened, where and when, in a usable form | 100% of reports have a category, a location and a description |
| G3 | Reports can be managed: triaged, assigned, given a status and closed | Every report has a status and a history |
| G4 | Reporters can follow what happened to their report | A reference number and a status lookup |
| G5 | The service is usable by everyone in the county | WCAG 2.2 AA, plus the languages chosen in Q6 |
| G6 | The service is safe: no emergency misuse, no impersonation, minimal personal data | The 911 notice is always visible, the ownership notice matches Q1, and data handling follows Q4 |

## 4. Users (draft)

| User | Need |
|---|---|
| Public reporter (resident or visitor, any skill level, mostly on a mobile phone) | Submit a report, get a reference, check its status |
| Public viewer (if reports are visible, Q5) | Browse or map the reports in their area |
| Moderator or triager (identity open, Q3) | Review new reports, reject spam, categorise, set the status |
| Administrator | Manage categories, users and settings |

## 5. Constraints

| # | Constraint | Source |
|---|---|---|
| C1 | Geographic scope: Miami-Dade County, Florida, USA | CEO request |
| C2 | Accessible to the public: an internet-facing web UI usable without special software | CEO request |
| C3 | Python is the default for the backend, APIs, scripts and tests. Any other language (for example TypeScript for the browser UI) needs an ADR | Company rule (CLAUDE.md) |
| C4 | The solution design needs CEO approval (APR, type M1) before step 4. Personal data (M4), external services such as maps, geocoding, email or SMS (M3) and any cost (M6) also need CEO approval | management-and-approval |
| C5 | Nothing is merged to `main`, published, deployed or made public without a separate APPROVED M7 request | management-and-approval |
| C6 | Accessibility target: WCAG 2.2 AA | Proposed (Q6) |

## 6. Non-goals (proposed; the CEO confirms them with the answers)

- Not an emergency service: no 911 dispatch, no life-safety alerts, no real-time response promises.
- No claim to be an official Miami-Dade County service, and no county seal, logo or naming, unless the CEO confirms authorisation (Q1).
- No integration with county systems (311, GIS, work-order systems) in v1, unless chosen in Q2.
- No native iOS or Android apps in v1. A mobile-first responsive web app instead.
- No production deployment within this delivery, unless an M7 request is approved (Q8).
- No legal advice: the team does not decide public-records, retention or privacy-law questions. They go to the CEO and counsel (Q7).

## 7. Assumptions (labelled; each will be replaced by the CEO's answer)

| ID | Assumption | Linked question |
|---|---|---|
| A1 | The app is an **independent community tool**, not an official county service, and shows a "not an official Miami-Dade County service" notice | Q1 |
| A2 | It is **stand-alone**, with clear pointers to 911 for emergencies and to the county's official non-emergency channel. That the county runs a 311 service is **not verified** and will be checked in step 2 (technical-researcher) | Q2 |
| A3 | "Incidents" means **non-emergency community issues** in a starter set of about 8-12 categories, which the BA proposes in step 2 | Q3 |
| A4 | Reports are triaged by **a small group of moderators chosen by the CEO**, who log in to a staff area | Q3 |
| A5 | **Anonymous reports are allowed**. Contact details (email) are optional and only used for status updates | Q4 |
| A6 | Optional photo upload (up to 3 images, up to 10 MB each). EXIF and GPS metadata are stripped, and photos are hidden until moderated | Q4 |
| A7 | Reports become **public after moderation**, with the location rounded to about 100 m and no personal data | Q5 |
| A8 | English at launch, with the UI built for translation. Spanish and Haitian Creole follow when the CEO chooses them | Q6 |
| A9 | The first release target is a **local prototype or demo** (runs on a laptop or in Docker), with no hosting cost | Q7, Q8 |
| A10 | Free or open-source components only (for example OpenStreetMap-based maps), with no paid services, unless an M3 or M6 request is approved | Q7 |

## 8. Questions for the CEO (one batch, blocking step 2)

The full text, options and recommendations are in `project/status.md` under "Questions for the CEO". Answers are recorded verbatim in section 9.

## 9. Clarifications from the CEO

**2026-12-06, CEO answer to Q1-Q8, verbatim:**

> "Please proceed with a solution wiotut asking me any question"

**Mapping applied (main session's reading, shown to the CEO; the CEO's sentence is the only CEO statement):** take the PM's recommended option (*) for every question.

| Q | Applied option |
|---|---|
| Q1 | A: independent community tool, no county name/seal/logo, "not an official Miami-Dade County service" notice |
| Q2 | A: stand-alone, permanent pointers to 911 and to the county's official non-emergency channel |
| Q3 | A / A: non-emergency community issues (8-12 categories); a small group of moderators with a staff login |
| Q4 | A: anonymous allowed, optional email, up to 3 optional photos, EXIF/GPS stripped, hidden until moderated |
| Q5 | A: public after moderation, location rounded to about 100 m, no personal data |
| Q6 | B: English and Spanish at launch; Haitian Creole later |
| Q7 | Budget A ($0, local/Docker, free/open-source, OpenStreetMap); retention A (12 months); legal: "Later" (so prototype only, accepted risk) |
| Q8 | A: local prototype with Docker Compose and a seeded demo dataset; no public deployment |

**Standing delegation (2026-12-06):** decisions inside this scope are taken by the PM and recorded as "APPROVED (CEO delegation)", and the CEO reviews them at step 9. Not delegated: merge to main, push, tag, publish, deploy, paid or external services, real county integration, extra personal data beyond Q4 A, anything legal. Anything outside the scope is resolved with the lowest-risk local-prototype option, logged in issues.md as an assumption, and listed in the final report.
