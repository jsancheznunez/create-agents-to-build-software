---
id: PROC-001
title: Report lifecycle, submission and moderation processes
status: IN_REVIEW
owner: business-analyst
updated: 2026-12-08
links: [PRD-001, REQ-003, REQ-016, REQ-017, REQ-018, REQ-024, REQ-028, STORY-003, STORY-012, STORY-016, STORY-010, STORY-021, STORY-024, STORY-030, STORY-034]
---
# Business processes

These diagrams describe business behaviour only. They do not prescribe a technical design.

## 1. Report lifecycle (statuses)

```mermaid
stateDiagram-v2
  [*] --> SUBMITTED: reporter submits
  SUBMITTED --> APPROVED: moderator approves (publish)
  SUBMITTED --> REJECTED: moderator rejects with reason
  APPROVED --> IN_PROGRESS: moderator starts follow-up
  APPROVED --> RESOLVED: moderator marks resolved
  APPROVED --> CLOSED: moderator closes with reason
  IN_PROGRESS --> RESOLVED: moderator marks resolved
  IN_PROGRESS --> CLOSED: moderator closes with reason
  RESOLVED --> IN_PROGRESS: reopen (STORY-030)
  CLOSED --> IN_PROGRESS: reopen (STORY-030)
  REJECTED --> APPROVED: reverse rejection (STORY-030)
  REJECTED --> [*]: deleted at retention
  SUBMITTED --> [*]: deleted at retention if never moderated
```

Caption: the six report statuses and every allowed transition. Only staff change statuses. Any transition not drawn here is refused (BR-06).

### 1.1 Status definitions

| Status | Meaning | Public? | Public label EN / ES (draft, needs native review) |
|---|---|---|---|
| SUBMITTED | Received, waiting for moderation | No (reporter sees the status by reference only) | Awaiting review / En espera de revisión |
| APPROVED | Moderated and published. No follow-up recorded yet | Yes | Open / Abierto |
| REJECTED | Not published. Has a rejection reason (BR-04) | No (reporter sees the status and reason by reference only) | Not published / No publicado |
| IN_PROGRESS | A moderator is following up, for example by checking the site or pointing the reporter to the official channel. **Does not mean that a repair is scheduled** (AS-10) | Yes | Being followed up / En seguimiento |
| RESOLVED | A moderator has a reasonable indication that the issue no longer exists | Yes | Resolved / Resuelto |
| CLOSED | No further follow-up. Has a closure reason (BR-05) | Yes | Closed / Cerrado |

Rules for the public labels (REQ-028):
- Wherever "Open" or "Being followed up" is shown publicly (lookup result, public report page, browse page, status emails), the same view shows the status disclaimer (PRD 7.3): status describes follow-up by community moderators, not by the County, and no response time or repair is promised.
- Closure reasons (BR-05) are: duplicate; please use the official County channel (311); could not be verified; no longer relevant. The official-channel reason is shown publicly as "Closed: please use the official County channel (311)". It is never worded as "referred", "forwarded" or "sent" to the County.

Design input (RES-001, not a requirement): if the data model mirrors Open311, APPROVED and IN_PROGRESS map to `open`, and RESOLVED and CLOSED map to `closed`.

### 1.2 Transition rules

| From | To | Who | Required input | Optional input | Email to reporter (if given, STORY-013) |
|---|---|---|---|---|---|
| (new) | SUBMITTED | Reporter | Category, location, description; emergency check answered "no" | Photos, email, noticed-on date | Confirmation with the reference |
| SUBMITTED | APPROVED | Moderator | A map point inside the service area; a decision on every photo (approve or hide) | Redaction, category or location correction, public note | Yes |
| SUBMITTED | REJECTED | Moderator | Rejection reason (BR-04); for "duplicate", the original's reference | Public note | Yes |
| APPROVED | IN_PROGRESS | Moderator | none | Public note | Yes |
| APPROVED or IN_PROGRESS | RESOLVED | Moderator | none | Public note | Yes |
| APPROVED or IN_PROGRESS | CLOSED | Moderator | Closure reason (BR-05); for "duplicate", the original's reference | Public note | Yes |
| RESOLVED or CLOSED | IN_PROGRESS | Moderator | Public note explaining the reopening | none | Yes |
| REJECTED | APPROVED | Moderator | Internal note explaining the reversal; a decision on every photo | Public note | Yes |

Administrators can do everything a moderator can. Every transition is written to the report history (STORY-025).

## 2. Submission journey (reporter)

```mermaid
flowchart TD
  A([Reporter opens the site]) --> B[Home: 911 banner and independence notice]
  B --> C{"Emergency check: is anyone in danger or is it happening now?"}
  C -- Yes or not sure --> D["911 guidance: call 911, text 911 if you cannot speak. Form not opened"]
  D --> C
  C -- No --> E["What and where: category (emergency hint shown) and location"]
  E --> F{"How to give the location?"}
  F -- Map tap or keyboard --> G[Map point inside the service area]
  F -- Device location --> G
  F -- No map --> H[Text location description]
  G --> I[Details: description, noticed-on date, 0-3 photos, optional email]
  H --> I
  I --> J{"Valid and within limits?"}
  J -- No --> K["Errors listed, input kept"] --> I
  J -- Yes --> R[Review: check entries, Edit links, Submit]
  R --> L[Confirmation: reference number, not sent to the County, 311 pointer]
```

Caption: after Home, the happy path has 5 screens: emergency check, what and where (category and location on one screen), details, review, confirmation (G1, STORY-010 AC6; Home is not counted). The "not sure" answer is treated like "yes" and shows the 911 guidance, from which the reporter can go back.

## 3. Moderation (staff)

```mermaid
flowchart TD
  Q[Moderation queue: SUBMITTED, oldest first] --> R[Open report: exact location, photos, description]
  R --> S{Acceptable public-space issue?}
  S -- "No: spam, emergency, out of area, offensive, private matter, duplicate" --> T[Reject with reason]
  S -- Yes --> U["Redact text, fix category or location, set a map point if only text was given"]
  U --> V[Approve or hide each photo]
  V --> W[Approve: published with rounded location]
  W --> X{Follow-up}
  X --> Y[IN_PROGRESS with public note]
  Y --> Z["RESOLVED, or CLOSED with reason (BR-05)"]
  X --> Z
```

Caption: a moderator's path from the queue to a final status. A report with only a text location must get a map point before approval (STORY-023).

## 4. Retention (automatic)

```mermaid
flowchart TD
  A([Daily retention run]) --> B{Submitted more than the retention period ago?}
  B -- No --> Z([Nothing changes])
  B -- Yes --> C{Status}
  C -- "REJECTED or SUBMITTED" --> D[Delete the report, its photos and history]
  C -- "APPROVED, IN_PROGRESS, RESOLVED or CLOSED" --> E["Delete email, all photos, exact location and location description. Keep the rounded location, moderated description, category, dates and status history"]
  E --> F[Record 'anonymised by retention' in history]
```

Caption: what happens to a report when it passes the retention period (default 12 months, AS-07). An administrator can also start the run by hand for the demo (STORY-034). The location description is deleted because it can hold an exact address (PM decision 2026-12-08, PRD 10.2).
