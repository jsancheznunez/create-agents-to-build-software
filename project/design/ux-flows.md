---
id: UX-001
title: User journeys, information architecture and flows
status: IN_REVIEW
owner: ux-ui-designer
updated: 2026-12-06
links: [PRD-001, STORIES-001, NFR-001, PROC-001, RES-001, WIRE-001, UISPEC-001]
---
# UX flows: journeys, information architecture, flows

Companion files: `project/design/wireframes.md` (WIRE-001, screens and states) and `project/design/ui-spec.md` (UISPEC-001, tokens, components, copy, a11y checklists).

## 0. Design principles (apply to every screen)

| # | Principle | Consequence |
|---|---|---|
| DP1 | Safety first, always visible | 911 banner and the "independent, not an official County service" notice are in the page shell, not in page content. No page can omit them |
| DP2 | Server-rendered first, enhanced second | Every public flow works with plain HTML forms and links. JavaScript only adds: the map, "Use my location", photo thumbnails and progress, copy button, character counters, session-timeout warning |
| DP3 | Mobile-first, one thing per screen | 320 px is the baseline. Thumb-reachable primary actions. Reflow at 400% zoom |
| DP4 | The map is never required | Every location function has a typed alternative (STORY-006). The map is supplementary in Browse (the list is the full equivalent) |
| DP5 | No promises | No copy states or implies a response time, a repair or that the County receives the report (REQ-028). Status labels describe moderator follow-up only |
| DP6 | Never lose input | Back, forward, language switch, validation error and a failed submit keep everything the person entered, photos included |
| DP7 | Plain language, short sentences | Aim for reading age about 12. Same copy rules in English and Spanish. Buttons are verbs |
| DP8 | Staff UI is plainer | English only (AS-09), tables and forms, same tokens and a11y rules, no extra polish |

## 1. Personas and journeys

Personas P1 to P5 are from PRD-001 section 2.

### 1.1 P1 Marisol, Spanish speaker on an Android phone (STORY-003 to 010, 017)

| Step | Action | Thinking and feeling | Pain point | Design response |
|---|---|---|---|---|
| 1 | Opens the site, browser is in Spanish | "Is this the County?" | Fear of official forms and of giving a name | Opens in Spanish (STORY-017 AC1). Independence notice and "no account needed" on the home page |
| 2 | Taps "Reportar un problema" | Wants to start | Unsure whether this is for emergencies | Emergency check first, three big buttons, examples in plain words |
| 3 | Answers "No" | Relieved, a bit slow | Long lists | Category as 12 large radio choices with one-line descriptions, no free typing |
| 4 | Picks "Inundación o drenaje", reads the 911 hint | Water is not in her house | Might panic at the hint | Hint is calm and conditional ("Si entra agua a una vivienda...") |
| 5 | Taps "Usar mi ubicación" and allows it | Pleased | Permission prompt in English from the OS | The point appears on the map with a text confirmation. The error path offers a typed location |
| 6 | Types two sentences in Spanish, no photo | OK | Worry about personal details | Hint: "No incluya nombres..." and no name or phone field exists |
| 7 | Reviews, taps "Enviar reporte" | Wants to be done | Fear it was lost | Clear confirmation with reference number, "Copy", and honest next-step text. No time promise |
| 8 | Days later, looks up the reference | Wants an answer | Does not know if anyone saw it | Status in plain words with history. "En espera de revisión" is honest about no promise |

### 1.2 P2 Dev, commuter with an iPhone, wants updates (STORY-005, 008, 009, 012, 013)

| Step | Action | Pain point | Design response |
|---|---|---|---|
| 1 | Stops at a pothole, opens the site, answers "No" | Wants speed | Check, then What and where, then Details, then Review. Four steps and a confirmation |
| 2 | Chooses the category, taps "Use my location", moves the point by tapping the map | Imprecise GPS | Tap anywhere to move the point. Text confirms it |
| 3 | Adds a photo from the camera, enters email | Large file on mobile data | Upload at the details step, progress shown, clear size and type errors. The email field says what it is used for |
| 4 | Gets the confirmation and the email in the test mailbox | Is the email safe? | Link to the privacy notice next to the field. Email has an unsubscribe link |
| 5 | Checks the status later | Same worry as P1 | Lookup page, history with public notes |

### 1.3 P3 Rose, blind, keyboard and screen reader (STORY-006, 017, REQ-101 to 106)

| Step | Action | Pain point | Design response |
|---|---|---|---|
| 1 | Lands on the page, hears the emergency region first | Repeated banner on each page | The region is short and has one link. A "Skip to main content" link follows it |
| 2 | Uses headings to reach "Report an issue" | Poor heading structure | One `h1` per page, ordered headings, landmarks |
| 3 | At the check step, answers with a button | CAPTCHA, puzzles | None. The honeypot is removed from the accessibility tree |
| 4 | At the location step, jumps past the map with "Skip the map" and types the location | Maps that trap focus | The location text field is first-class. The map is a labelled region with documented keys and a "Place point here" button, no dragging |
| 5 | Submits with errors, hears the error summary | Errors not announced | Error summary is the first element in `main`, has focus on load, each link goes to its field |
| 6 | Reads the confirmation | Needs the reference as text | Reference in a normal text element, not an image. "Copy" has an accessible name and announces "Copied" |

### 1.4 P4 Luis, moderator on a laptop (STORY-019 to 030)

| Step | Action | Pain point | Design response |
|---|---|---|---|
| 1 | Signs in | Lockouts are confusing | Same error for any bad credential. Separate lockout message with duration |
| 2 | Opens the Queue (oldest first, age shown) | Forgetting old reports | Age column, count in the nav, empty state |
| 3 | Opens a report: sees exact location, description, photos, history | Switching pages to compare | One detail page with everything and a sticky in-page contents list on desktop |
| 4 | Redacts a phone number, hides a face photo, sets a map point | Redaction mistakes are permanent | Redaction form warns "The old text is not kept". Photo decisions have explicit state chips |
| 5 | Approves, later sets "Being followed up" with a public note | Writing notes that promise things | Reminder next to the note: "Do not include personal details or promise dates" |
| 6 | Rejects spam with a reason | Wrong click | Reject needs a chosen reason. A rejection can be reversed (STORY-030, SHOULD) |

### 1.5 P5 Grace, administrator (STORY-031 to 035)

Accounts (create, deactivate, last-admin protection), categories (EN and ES names required), settings (official-channel text with "last verified" date, retention months) and a manual "Run retention now" with a result count. Design response: plain tables and forms, each field with its limit and the exact error text from the AC, and no destructive action without a visible reason or confirmation step.

## 2. Information architecture

### 2.1 Public site map

```mermaid
flowchart TD
  H["Home"] --> C["Report flow: 1 Emergency check"]
  H --> L["Look up a report"]
  H --> B["Browse reports (map + list)"]
  H --> A["About"]
  H --> P["Privacy"]
  C -- "Yes or Not sure" --> G["911 guidance (form not opened)"]
  G -- "Go back" --> C
  C -- "No" --> W["2 What and where"]
  W --> D["3 Details"]
  D --> R["4 Review"]
  R --> K["Confirmation with reference"]
  K --> L
  L --> V["Public report page"]
  B --> V
  V --> V2["Original report (if duplicate)"]
  B --> V
```

Caption: the public site has five top-level destinations (Report, Look up, Browse, About, Privacy). The report flow is a linear sequence of four steps and a confirmation. Browse and Look up both end at the public report page.

### 2.2 Navigation model

| Area | Pattern | Items |
|---|---|---|
| Public header | Product name (link to Home), language switch (`English | Español`), primary links in one row that wraps on mobile: Report an issue, Look up a report, Browse reports | The independence notice sits under the header on every page |
| Public footer | Links: About, Privacy, Look up a report. Text: the 911 line repeated, "Independent community tool, not an official Miami-Dade County service" repeated. Map pages: OSM attribution (map control) | Repeats safety copy for short viewports (landscape phones) |
| Report flow | A progress label "Step 2 of 4: What and where" (text, not colour), Back link (never loses data), and a "Cancel and start over" link to Home with a confirmation page if data entered | No global nav inside the flow except the language switch and footer |
| Staff header | Product name + "Staff", links: Queue (count), All reports, Staff accounts*, Categories*, Settings*, user name and role, Change password, Sign out. (* administrator only, hidden for moderators and refused if opened directly) | One compact line "Emergency? Call 911" and the independence notice stay on the staff pages |

### 2.3 Staff site map

```mermaid
flowchart TD
  SI["Sign in"] --> Q["Queue (SUBMITTED, oldest first)"]
  Q --> RD["Report detail"]
  Q --> AR["All reports (search, filter)"]
  AR --> RD
  RD --> RD
  Q --> AC["Staff accounts (admin)"]
  Q --> CA["Categories (admin)"]
  Q --> SE["Settings and retention (admin)"]
  Q --> PW["Change my password"]
  Q --> SO["Sign out"]
```

Caption: staff move between the queue, the all-reports list and the report detail. Administrators additionally see Staff accounts, Categories and Settings. There is no public link to the staff area, and direct visits without a session go to Sign in.

## 3. Flows (with error, empty and permission paths)

### 3.1 Report flow (STORY-003 to 011, 017, 018)

```mermaid
flowchart TD
  S([Any page]) --> H["Select Report an issue"]
  H --> E{"Step 1: Is anyone in danger, or is this happening right now?"}
  E -- "Yes" --> G["911 guidance: call 911, text 911 if you cannot speak. Form stays closed"]
  E -- "Not sure" --> G
  G -- "Go back" --> E
  E -- "No, it is not an emergency" --> W
  DIRECT["Open a later step directly (bookmark)"] --> E2["Redirect to step 1 with: Answer this first"]
  E2 --> E
  W["Step 2: What and where. Choose category, see 911 hint"] --> WV{"Category chosen and location valid?"}
  WV -- "No category" --> WE1["Error summary: Choose a category"] --> W
  WV -- "Point outside county" --> WE2["Error: outside Miami-Dade County"] --> W
  WV -- "No point and text under 5 chars" --> WE3["Error: describe the location or place a point"] --> W
  WV -- "Geolocation denied or failed" --> WE4["Message with typed or map alternative, input kept"] --> W
  WV -- "Map tiles fail" --> WE5["Map message. Typed location stays available"] --> W
  WV -- "Yes" --> D["Step 3: Details. Description, date, up to 3 photos, optional email"]
  D --> DV{"Valid?"}
  DV -- "No" --> DE["Error summary, input and accepted photos kept"] --> D
  DV -- "Yes" --> R["Step 4: Review. Edit links back to earlier steps"]
  R --> SB["Submit report"]
  SB --> SV{"Result"}
  SV -- "Rate limited" --> RL["Too many reports from your connection. Data kept"] --> R
  SV -- "Server error" --> SE["Your report was not sent. Try again. Data kept"] --> R
  SV -- "Honeypot filled (bot)" --> FAKE["Looks like a normal confirmation, no valid reference"]
  SV -- "Double submit" --> ONE["Exactly one report created, same confirmation"]
  SV -- "OK" --> DONE["Confirmation: reference, Copy, lookup link, official channel text"]
```

Caption: the complete report flow with every error and edge path. Validation errors return the person to the same step with input kept. The honeypot path is invisible to real people and to assistive technology.

Screen count for STORY-010 AC6: after the home page, the happy path is four screens plus the confirmation (check, what and where, details, review, confirmation = 5). See open question UQ-01.

### 3.2 Language switch in the middle of a report (STORY-017)

```mermaid
flowchart LR
  A["Any step with unsaved typing"] --> B["Select Español or English"]
  B --> C["The switch submits the current form fields, keeps the draft, and reloads the same step in the other language"]
  C --> D["Everything entered is still there. Reporter text is not translated"]
```

Caption: on form pages the language switch is a button inside the form (progressive: a plain link elsewhere). Without that, typed but unsaved text would be lost.

### 3.3 Look up a report (STORY-012)

```mermaid
flowchart TD
  L["Look up page: Reference number field"] --> N["Normalise: ignore case, spaces, dashes"]
  N --> RL{"Rate limit exceeded?"}
  RL -- "Yes" --> RLM["Too many lookups. Try again in a few minutes"]
  RL -- "No" --> F{"Reference found?"}
  F -- "No, malformed or deleted" --> NF["We could not find a report with this reference. Nothing else shown"]
  F -- "Yes, SUBMITTED" --> S1["Awaiting review: category and submitted date only"]
  F -- "Yes, REJECTED" --> S2["Not published, with the reason"]
  F -- "Yes, published" --> S3["Public status, history with public notes, link to the public page"]
```

### 3.4 Browse and view published reports (STORY-014 to 016)

```mermaid
flowchart TD
  B["Browse: map and list, default filter Open or being followed up"] --> Q{"Any reports?"}
  Q -- "None published" --> E1["No published reports yet. Map still shows the county"]
  Q -- "Filters match nothing" --> E2["No reports match these filters. Clear filters"]
  Q -- "Yes" --> LST["List 20 per page, markers on map"]
  LST --> V["Open a report"]
  V --> VA{"Available?"}
  VA -- "No (submitted, rejected, missing)" --> NA["This report is not available"]
  VA -- "Yes" --> VD["Details, approved photos, rounded location, status history"]
  VD --> DUP["If duplicate: Duplicate of link to the original"]
```

### 3.5 Staff: sign in and moderate (STORY-019 to 025)

```mermaid
flowchart TD
  U["Open any staff page"] --> A{"Session valid?"}
  A -- "No" --> SI["Sign in, then return to the page"]
  SI --> SV{"Credentials OK?"}
  SV -- "No" --> E1["Email or password is incorrect"]
  SV -- "Locked (5 failures in 15 min)" --> E2["Too many attempts. Try again later"]
  SV -- "Yes" --> Q
  A -- "Yes" --> Q["Queue, oldest first"]
  Q --> QE{"Any waiting?"}
  QE -- "No" --> EMP["No reports waiting for review"]
  QE -- "Yes" --> RD["Report detail"]
  RD --> ED["Optional: redact text, change category, set map point"]
  ED --> PH["Decide each photo: Approve photo or Hide photo"]
  PH --> DEC{"Decision"}
  DEC -- "Approve and publish" --> CHK{"Map point set and every photo decided?"}
  CHK -- "No point" --> V1["Set a map point before publishing"]
  CHK -- "Photo undecided" --> V2["Approve or hide every photo before publishing"]
  CHK -- "Yes" --> PUB["Status APPROVED, public, history entry"]
  DEC -- "Reject with reason" --> RJ{"Reason chosen?"}
  RJ -- "No" --> V3["Choose a reason"]
  RJ -- "Yes" --> REJ["Status REJECTED, reason visible to reporter by lookup"]
  RD --> CONC{"Already reviewed by someone else?"}
  CONC -- "Yes" --> CE["This report was already reviewed by name at time. The first decision stands"]
```

Caption: the moderation path with all validation and concurrency errors. Every state change writes a history entry.

### 3.6 Staff: status update (STORY-024, 030)

```mermaid
flowchart TD
  P["Published report detail"] --> T["Status panel lists only allowed next statuses"]
  T --> C{"Chosen status"}
  C -- "Being followed up" --> N["Optional public note up to 500 chars"]
  C -- "Resolved" --> N
  C -- "Closed" --> R{"Closure reason chosen?"}
  R -- "No" --> RE["Choose a reason"]
  R -- "Duplicate" --> DU["Enter reference of another published report"]
  R -- "Other reason" --> N
  DU --> DV{"Valid reference?"}
  DV -- "No" --> DE["Enter the reference of another published report"]
  DV -- "Yes" --> N
  N --> SV["Save: history entry, public page and lookup update, email if the reporter gave one"]
  T --> X["Direct attempt at a disallowed transition: This status change is not allowed"]
```

### 3.7 Staff: administration (STORY-031 to 034)

```mermaid
flowchart TD
  M{"Role"} -- "Moderator" --> NP["Admin links hidden. Direct URL shows: You do not have access to this page"]
  M -- "Administrator" --> AD["Staff accounts, Categories, Settings"]
  AD --> A1["Create or deactivate account"]
  A1 --> A2{"Last active administrator?"}
  A2 -- "Yes" --> A3["There must be at least one active administrator"]
  AD --> C1["Add or edit category, EN and ES names required"]
  C1 --> C2{"Only one active left?"}
  C2 -- "Yes" --> C3["At least one category must stay active"]
  AD --> S1["Edit texts and retention months 1 to 12"]
  S1 --> S2["Run retention now: shows counts anonymised and deleted"]
```

### 3.8 Session timeout (REQ-105, STORY-019 AC5)

Staff session idles at 30 minutes. With JavaScript, a dialog appears 2 minutes before: "Your session will end in 2 minutes. Stay signed in?" with the buttons "Stay signed in" and "Sign out". Without JavaScript, or after expiry, the next action goes to Sign in with the message "You were signed out because you were inactive. Sign in to continue." and returns to the page. Public reporting has no time limit and no session expiry that discards a draft within a visit.

## 4. Cross-cutting rules for flows

| Rule | Detail |
|---|---|
| Entry to the report flow from anywhere | Always lands on step 1 (emergency check). The answer is never remembered for a new report (STORY-003 AC5) |
| Back | The "Back" link and the browser back button both work and keep data. Steps are real pages with their own addresses |
| Cancel | "Cancel and start over" goes to Home. If the draft has content, it first asks: "Discard this report?" with "Discard" and "Keep editing" on a plain page, not a modal |
| Language | Switching keeps the draft. Language is stored with the draft, and the confirmation email uses the language used to submit |
| Confirmation page refresh | Reload does not submit again (post-redirect-get). The reference stays visible on that page for the visit |
| Errors | Always: error summary at the top of `main` with links, inline message under each field, input kept, `<title>` prefixed with "Error:" |
| Status messages | After a successful staff action: a success message at the top of the next page (`role="status"`). Never a toast that disappears |
| Empty states | Always say what is empty and what to do next |
