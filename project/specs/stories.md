---
id: STORIES-001
title: User stories and acceptance criteria
status: IN_REVIEW
owner: business-analyst
updated: 2026-12-08
links: [PRD-001, NFR-001, PROC-001, RES-001, SEC-001, SEC-002, SEC-003, SEC-004, SEC-008, SEC-011, SEC-012, SEC-016]
---
# User stories

One file holds every story (the PM's delivery format). Each story has a priority (MUST = P0, SHOULD = P1, COULD = P2), the goals (G1-G6, PRD section 3) and requirements it serves, and Given/When/Then acceptance criteria. Values marked (AS-xx) come from the assumptions in `project/specs/prd.md` section 9. Statuses and transitions are defined in `project/specs/process.md`. The cross-cutting NFRs in `project/specs/nfr.md` (accessibility, privacy, i18n) apply to every story even where an AC does not repeat them.

## Index

| ID | Title | Priority | Goals | REQs |
|---|---|---|---|---|
| STORY-001 | Permanent emergency banner | MUST | G6 | REQ-001 |
| STORY-002 | Independence notice and official-channel pointer | MUST | G6 | REQ-002, REQ-028 |
| STORY-003 | "Is this an emergency?" check | MUST | G6, G1 | REQ-003 |
| STORY-004 | Choose a non-emergency category | MUST | G2, G6, G1 | REQ-004 |
| STORY-005 | Set the location on the map or from my device | MUST | G2, G1 | REQ-005 |
| STORY-006 | Describe the location without a map | MUST | G2, G5 | REQ-005 |
| STORY-007 | Describe the issue | MUST | G2 | REQ-006 |
| STORY-008 | Attach up to 3 photos | MUST | G2, G6 | REQ-007 |
| STORY-009 | Optionally give an email for updates | SHOULD | G4 | REQ-008 |
| STORY-010 | Review, submit and get a reference number | MUST | G1, G4 | REQ-009, REQ-028 |
| STORY-011 | Abuse protection on submission and lookup | MUST | G6 | REQ-010 |
| STORY-012 | Look up a report's status by reference | MUST | G4 | REQ-011, REQ-028 |
| STORY-013 | Email updates on status changes | SHOULD | G4 | REQ-008, REQ-028 |
| STORY-014 | Browse published reports on a map and list | MUST | G4, G6 | REQ-012, REQ-028 |
| STORY-015 | Filter published reports | SHOULD | G4 | REQ-012 |
| STORY-016 | View a published report | MUST | G4, G6 | REQ-012, REQ-028 |
| STORY-017 | Use the site in English or Spanish | MUST | G5 | REQ-013 |
| STORY-018 | Privacy notice and About page | MUST | G6 | REQ-014, REQ-002 |
| STORY-019 | Staff sign-in and sign-out | MUST | G3 | REQ-015 |
| STORY-020 | Moderation queue | MUST | G3 | REQ-016 |
| STORY-021 | Approve or reject a report | MUST | G3, G6 | REQ-016 |
| STORY-022 | Moderate each photo | MUST | G6, G3 | REQ-007, REQ-017 |
| STORY-023 | Redact and correct a report before publishing | MUST | G6, G2, G3 | REQ-017 |
| STORY-024 | Update the status with a public note | MUST | G3, G4 | REQ-018, REQ-028 |
| STORY-025 | Report history (audit trail) | MUST | G3 | REQ-019 |
| STORY-026 | Assign a report to a moderator | SHOULD | G3 | REQ-020 |
| STORY-027 | Internal notes | SHOULD | G3 | REQ-020 |
| STORY-028 | Link a duplicate to the original | SHOULD | G3 | REQ-021 |
| STORY-029 | Search and filter all reports (staff) | SHOULD | G3 | REQ-022 |
| STORY-030 | Reopen a report or reverse a rejection | SHOULD | G3 | REQ-018 |
| STORY-031 | Manage staff accounts | MUST | G3 | REQ-015 |
| STORY-032 | Manage categories | SHOULD | G2, G3 | REQ-004, REQ-023 |
| STORY-033 | Manage official-channel texts and retention setting | SHOULD | G6 | REQ-023, REQ-024, REQ-001 |
| STORY-034 | Automatic retention: delete or anonymise personal data | MUST | G6 | REQ-024 |
| STORY-035 | Seeded demo data, demo accounts and demo label | MUST | all | REQ-025, REQ-029 |
| STORY-036 | Search for an address to place the point | COULD | G1, G5 | REQ-027, REQ-005 |
| STORY-037 | See nearby published reports before submitting | COULD | G3 | REQ-021, REQ-012 |
| STORY-038 | Export published reports as CSV | COULD | G3 | REQ-026 |
| STORY-039 | Staff dashboard counts | COULD | G3 | REQ-022 |

### Goal coverage

| Goal | Stories |
|---|---|
| G1 Quick reporting | STORY-003, 004, 005, 007, 010, 017, 036 |
| G2 Complete what/where/when | STORY-004, 005, 006, 007, 008, 023, 032 |
| G3 Manage: triage, assign, status, close | STORY-019 to STORY-031, 032, 037, 038, 039 |
| G4 Follow my report | STORY-009, 010, 012, 013, 014, 015, 016, 024 |
| G5 Usable by everyone | STORY-006, 017, 036, plus REQ-101 to REQ-106 and REQ-140 to REQ-144 on every story |
| G6 Safe | STORY-001, 002, 003, 004, 008, 011, 014, 016, 018, 021, 022, 023, 033, 034 |

Every goal has at least one MUST story.

---

## A. Safety and framing

### STORY-001 - Permanent emergency banner
- **Priority:** MUST · **Goals:** G6 · **REQs:** REQ-001, REQ-101, REQ-140

As a member of the public, I want to see at once that emergencies go to 911, so that I never wait on this site when someone is in danger.

**Acceptance criteria**
- AC1: Given any public page in English or Spanish, when it loads, then a banner at the top states the emergency text (PRD 7.3: call 911, text 911 if you cannot speak, not monitored for emergencies) before any other content in reading order.
- AC2: Given a phone-sized screen (320 px wide), when I scroll down the page, then the 911 message stays reachable without scrolling back up (for example a sticky banner or a repeated link), and the banner does not cover form fields or buttons.
- AC3: Given a device that can place calls, when I activate "Call 911" in the banner, then the device's call screen opens with 911 pre-filled (a `tel:` link); the site never dials on its own.
- AC4 (edge): Given the banner, when I try to close or dismiss it, then no dismiss control exists.

### STORY-002 - Independence notice and official-channel pointer
- **Priority:** MUST · **Goals:** G6 · **REQs:** REQ-002, REQ-028

As a resident, I want to know that this is not a County service and where the official channel is, so that I am not misled about who receives my report.

**Acceptance criteria**
- AC1: Given any public page, when it loads, then the header or footer shows "Independent community tool - not an official Miami-Dade County service" (or the Spanish equivalent) with a link to the About page (STORY-018).
- AC2: Given any public page, when I look at the logo, product name and imagery, then none of them uses the Miami-Dade County name as the product name, or any county seal, logo or emblem.
- AC3: Given the home page and the report confirmation page, when they load, then the official-channel text (PRD 7.3) is shown, including that the report is **not** sent to the County.
- AC4 (negative): Given all public page texts and email templates in both languages, when they are reviewed, then none states or implies a response time, a repair, or that the County receives the report (REQ-028).

### STORY-003 - "Is this an emergency?" check
- **Priority:** MUST · **Goals:** G6, G1 · **REQs:** REQ-003

As a reporter, I want to be asked whether my issue is an emergency before I start, so that I am sent to 911 if I should be.

**Acceptance criteria**
- AC1: Given I select "Report an issue" from any page, when the report flow starts, then the first step asks "Is anyone in danger, or is this happening right now?" with examples (fire, crime in progress, injury, downed power lines, gas smell, water entering a home) and three answers: "Yes", "Not sure", "No, it is not an emergency".
- AC2: Given the check, when I answer "Yes" or "Not sure", then I see the 911 guidance (call 911, text 911 if you cannot speak) and the report form does not open; a "Go back" control returns me to the check.
- AC3: Given the check, when I answer "No", then the category step opens.
- AC4 (edge): Given I open the report form's address directly without answering the check (for example from a bookmark), when the page loads, then I am shown the emergency check first.
- AC5 (edge): Given I answer "No" and later restart a new report, when the new flow starts, then the check is asked again (the answer is not remembered between reports).

### STORY-004 - Choose a non-emergency category
- **Priority:** MUST · **Goals:** G2, G6, G1 · **REQs:** REQ-004, REQ-144

As a reporter, I want to pick the type of issue from a short list, so that my report is understood and routed by the moderators.

**Acceptance criteria**
- AC1: Given the category step, when it loads, then the active categories (PRD 7.2, 12 at launch) are listed with name and short description in the selected language, as one single-choice group operable by keyboard.
- AC2: Given I select a category that has an emergency hint, when it is selected, then the hint is shown next to the choice and announced to screen readers.
- AC3 (validation): Given no category is selected, when I try to continue, then I see "Choose a category" and stay on the step.
- AC4 (negative): Given the category list, when it is reviewed, then no category name or description names an emergency type (fire, crime, medical, accident with injury).
- AC5 (edge): Given a category was deactivated by an administrator (STORY-032), when the step loads, then it is not offered.

### STORY-005 - Set the location on the map or from my device
- **Priority:** MUST · **Goals:** G2, G1 · **REQs:** REQ-005, REQ-102, REQ-153

As a reporter on my phone, I want to place the issue on a map or use my current position, so that the moderators know exactly where it is.

**Acceptance criteria**
- AC1: Given the location step, when I tap or click on the map, then a single point is placed there and a text confirmation says the point is set; tapping elsewhere moves the point.
- AC2: Given the location step, when I select "Use my location" and allow it in the browser, then the point is placed at the device position and the map centres on it.
- AC3 (error): Given I select "Use my location" and the browser denies or fails, when the error occurs, then I see "We could not get your location. Place the point on the map or describe the location instead." and can continue with either option.
- AC4 (keyboard): Given I use only the keyboard, when I move the map with the arrow keys and press the "Place point here" button, then the point is placed at the map centre (no dragging needed).
- AC5 (validation): Given I place a point outside the service area (AS-02), when I try to continue, then I see "This location is outside Miami-Dade County. This tool only accepts reports inside the county." and cannot continue with that point.
- AC6: Given the map is shown, when it loads, then the attribution "© OpenStreetMap contributors" is visible.

### STORY-006 - Describe the location without a map
- **Priority:** MUST · **Goals:** G2, G5 · **REQs:** REQ-005, REQ-103, REQ-155

As a screen-reader user, I want to type where the issue is instead of using a map, so that I can report without seeing the map.

**Acceptance criteria**
- AC1: Given the location step, when I choose "Describe the location instead", then a text field "Where is it? (street, cross street, landmark)" appears, and I can continue without a map point.
- AC2 (validation): Given no map point and a location description shorter than 5 characters (AS-03), when I try to continue, then I see "Describe the location (at least 5 characters) or place a point on the map."
- AC3 (validation): Given a location description longer than 300 characters, when I type, then I cannot enter more than 300 characters and a counter tells me the limit.
- AC4: Given both a map point and a description, when I submit, then both are stored and the description is shown to the moderator.
- AC5 (edge): Given map tiles fail to load, when I reach the location step, then the text option is still available and the report can be submitted.

### STORY-007 - Describe the issue
- **Priority:** MUST · **Goals:** G2 · **REQs:** REQ-006, REQ-120

As a reporter, I want to describe what I see and when I noticed it, so that the issue is clear.

**Acceptance criteria**
- AC1: Given the details step, when I enter a description of 10-2000 characters (AS-03), then I can continue.
- AC2 (validation): Given a description that is empty, or under 10 characters after trimming spaces, when I try to continue, then I see "Describe the issue in at least 10 characters."
- AC3 (validation): Given more than 2000 characters, when I type, then input stops at 2000 and a counter shows the remaining characters.
- AC4: Given the optional "When did you notice it?" date, when I leave it empty, then the report has no noticed-on date and the submitted date-time is still recorded.
- AC5 (validation): Given a noticed-on date in the future, when I try to continue, then I see "The date cannot be in the future."
- AC6: Given the details step, when it is shown, then a hint says "Do not include names, phone numbers or other personal details." and no name or phone field exists.

### STORY-008 - Attach up to 3 photos
- **Priority:** MUST · **Goals:** G2, G6 · **REQs:** REQ-007, REQ-114, REQ-124, REQ-132 · **Ships with:** STORY-022

As a reporter, I want to add photos, so that moderators can see the problem.

**Acceptance criteria**
- AC1: Given the details step, when I add 1 to 3 JPEG, PNG or WebP images of at most 10 MB each, then each shows as a thumbnail with a "Remove" control and a text name.
- AC2 (validation): Given 3 photos already added, when I try to add a fourth, then it is refused with "You can add up to 3 photos."
- AC3 (validation): Given a file over 10 MB, or a file that is not a JPEG, PNG or WebP image by content (for example a PDF renamed to .jpg), when I add it, then it is refused with a message naming the file and the reason.
- AC4 (privacy): Given a photo with GPS and camera EXIF data, when the report is stored, then the stored photo, and every version of it the product serves, contains no EXIF, GPS, XMP or IPTC metadata.
- AC5 (privacy): Given a submitted report with photos, when anyone without a staff session requests any of its photos (by page or direct address) before a moderator approves that photo, then the photo is not returned.
- AC6: Given the details step, when it is shown, then a hint says "Avoid photos of people's faces or licence plates."
- AC7 (security, SEC-001): Given an upload whose total size is larger than the total limit for one step (32 MiB, set in design, SR-090), when it is sent, then it is refused with the "upload is too large" page ("The upload is too large. Go back and add fewer or smaller photos.") before anything is stored, and my draft is kept.
- AC8 (security, SEC-002): Given 30 photo files have been uploaded from one network within one hour (configurable, `UPLOAD_LIMIT_PER_HOUR`), when a further photo is uploaded from that network, then it is refused with a message (UX key `details.photos.limit`, wording by ux-ui-designer), and my draft and the photos already added are kept.

### STORY-009 - Optionally give an email for updates
- **Priority:** SHOULD · **Goals:** G4 · **REQs:** REQ-008, REQ-120, REQ-127 · **Ships with:** STORY-013

As a reporter, I want to leave my email if I wish, so that I hear about changes without checking the site.

**Acceptance criteria**
- AC1: Given the details step, when it is shown, then an optional "Email (optional, only for updates on this report)" field is shown with a link to the privacy notice.
- AC2: Given I leave the email empty, when I submit, then the report is accepted with no email stored.
- AC3 (validation): Given an email that is not in a valid format (for example "maria@"), when I try to continue, then I see "Enter a valid email address or leave it empty."
- AC4 (privacy): Given a report with an email, when staff open the report, then the email is shown as "provided" but not displayed in full (for example "m•••@example.org"), and it never appears on any public page or lookup result.

### STORY-010 - Review, submit and get a reference number
- **Priority:** MUST · **Goals:** G1, G4 · **REQs:** REQ-009, REQ-028, REQ-116, REQ-122, REQ-132

As a reporter, I want to check my report, send it and get a reference number, so that I can follow it later.

**Acceptance criteria**
- AC1: Given all required steps are complete, when I reach the review step, then I see the category, the location (map point and/or description), the description, the noticed-on date, photo thumbnails and the email (if given), each with an "Edit" link.
- AC2: Given the review step, when I select "Submit report", then the report is stored with status SUBMITTED and I see a confirmation with the reference number, a "Copy" control, the lookup link, the text "Your report will be reviewed before it is published", and the official-channel text (STORY-002 AC3).
- AC3: Given two reports submitted one after the other, when their references are compared, then they are different and not consecutive (REQ-116).
- AC4 (error): Given the submission fails (for example the server is unavailable), when I submit, then I see "Your report was not sent. Please try again." and everything I entered, including photos, is still on the page.
- AC5 (edge): Given I double-click or press "Submit report" twice, when the requests are processed, then exactly one report is created.
- AC6 (G1): Given a first-time user on a phone, when they report with the device location and no photos, then the flow after the home page has at most 5 screens up to and including the confirmation: emergency check, what and where, details, review, confirmation. The home page is not counted.

### STORY-011 - Abuse protection on submission and lookup
- **Priority:** MUST · **Goals:** G6 · **REQs:** REQ-010, REQ-105, REQ-122

As a moderator, I want automated spam to be blocked before it reaches the queue, so that I can spend my time on real reports.

**Acceptance criteria**
- AC1: Given 5 reports have been submitted from the same network address within the last hour (AS-05), when a sixth is submitted, then it is refused with "Too many reports from your connection. Please try again later." and the entered data stays on the page.
- AC2: Given an automated submission that fills a field hidden from people (a honeypot), when it is submitted, then no report is created, and the response looks like a normal confirmation without a valid reference.
- AC3 (accessibility): Given a person using a screen reader, when they submit a report, then they meet no CAPTCHA, puzzle or hidden field announced to them.
- AC4: Given 20 lookups from the same network address in 10 minutes (AS-05), when a 21st lookup is made, then it is refused with "Too many lookups. Please try again in a few minutes."
- AC5 (privacy): Given any report, when the stored record is inspected, then it contains no network address or device identifier (REQ-122).

---

## B. Following and viewing reports

### STORY-012 - Look up a report's status by reference
- **Priority:** MUST · **Goals:** G4 · **REQs:** REQ-011, REQ-028, REQ-121

As a reporter, I want to enter my reference number and see what happened, so that I know whether my report was published and followed up.

**Acceptance criteria**
- AC1: Given a valid reference of a SUBMITTED report, when I look it up, then I see the category, the submitted date, and the status "Awaiting review"; I do not see photos, the email or the exact location.
- AC2: Given a valid reference of a published report, when I look it up, then I see the public status label, the status history (date, status, public note) and a link to the public report page.
- AC3: Given a valid reference of a REJECTED report, when I look it up, then I see "Not published" and the rejection reason in the selected language.
- AC4 (error): Given an unknown or malformed reference, when I look it up, then I see "We could not find a report with this reference. Check it and try again." and nothing else.
- AC5 (edge): Given a reference typed in lower case or with extra spaces or dashes, when I look it up, then it is matched as if typed exactly.
- AC6 (edge): Given a report deleted by retention (STORY-034), when its reference is looked up, then the "could not find" message of AC4 is shown.
- AC7 (REQ-028): Given a report whose public status is "Open" or "Being followed up", when I look it up, then the result shows the status disclaimer (PRD 7.3) in the selected language: status describes follow-up by community moderators, not by the County, and no response time or repair is promised.

### STORY-013 - Email updates on status changes
- **Priority:** SHOULD · **Goals:** G4 · **REQs:** REQ-008, REQ-028, REQ-127, REQ-152, REQ-140 · **Ships with:** STORY-009

As a reporter who left an email, I want to be told when my report changes, so that I don't have to keep checking.

**Acceptance criteria**
- AC1: Given a report submitted with an email, when it is submitted, then one confirmation email is delivered (to the local test mailbox, AS-08) with the reference number, the lookup link and the official-channel text, in the language used to submit.
- AC2: Given a report with an email, when its status changes (any transition in process.md 1.2), then one email is sent with the new public status label and the public note, if any; when the label is "Open" or "Being followed up", the email also contains the status disclaimer (PRD 7.3, REQ-028).
- AC3: Given any email, when I open it, then it contains an unsubscribe link; when I follow it, then no further emails are sent for that report and the stored email is deleted.
- AC4 (negative): Given a report without an email, when its status changes, then no email is sent.
- AC5 (privacy): Given any email, when it is read, then it contains no internal note, staff name or exact location.
- AC6 (error): Given the mail service is unavailable, when an email cannot be sent, then the status change still succeeds and the failure is logged without the email address.

### STORY-014 - Browse published reports on a map and list
- **Priority:** MUST · **Goals:** G4, G6 · **REQs:** REQ-012, REQ-028, REQ-121, REQ-123, REQ-133, REQ-153

As a viewer, I want to see published reports near me, so that I know what has been reported already.

**Acceptance criteria**
- AC1: Given published reports exist, when I open "Browse reports", then I see a map with one marker per report, capped at a configurable maximum number of markers (newest reports first; the cap value is set in design), and a text list that is always complete (every published report that matches, never capped) showing category, public status label, short description (first 140 characters) and submitted date, newest first, 20 per page. Markers are not grouped or clustered.- AC2 (privacy): Given reports in SUBMITTED or REJECTED status, when I browse, then they appear in neither the map nor the list nor any public data response.
- AC3 (privacy): Given a published report, when its marker and any public data response are inspected, then the coordinates are the rounded public location (REQ-123), never the exact location, and no email or staff data appears.
- AC4 (accessibility): Given I cannot use the map, when I use the list, then I can reach every report that the map shows.
- AC5 (edge): Given no published reports, when I open "Browse reports", then I see "No published reports yet." and the map still shows the county.
- AC6 (REQ-028): Given the list shows at least one report labelled "Open" or "Being followed up", when the page loads, then the status disclaimer (PRD 7.3) is shown once on the page in the selected language.
- AC7 (edge, marker cap): Given more published reports than the marker cap, when I open "Browse reports", then the map shows only the newest reports up to the cap, a text above the map says "The map shows the {shown} newest of {total} reports. The list has all of them." (ui-spec `browse.map.capped`, DEC-13), and the list still contains all {total} reports. Given the number of reports is at or below the cap, then that text is not shown.

### STORY-015 - Filter published reports
- **Priority:** SHOULD · **Goals:** G4 · **REQs:** REQ-012

As a viewer, I want to filter reports, so that I can find the ones I care about.

**Acceptance criteria**
- AC1: Given published reports, when I filter by one or more categories, then only reports in those categories appear on the map and in the list.
- AC2: Given published reports, when I filter by status "Open or being followed up" (APPROVED, IN_PROGRESS) or "Resolved or closed", then only matching reports appear; the default is "Open or being followed up".
- AC3: Given filters that match nothing, when applied, then I see "No reports match these filters." and a "Clear filters" control.
- AC4: Given I applied filters, when I copy the page address and open it elsewhere, then the same filters are applied.

### STORY-016 - View a published report
- **Priority:** MUST · **Goals:** G4, G6 · **REQs:** REQ-012, REQ-028, REQ-121, REQ-123

As a viewer, I want to open a report and see its details and progress, so that I understand what was reported and what happened.

**Acceptance criteria**
- AC1: Given a published report, when I open it, then I see the category, the (moderated) description, the location description if any, the rounded location on a small map, the submitted and noticed-on dates, the approved photos with text alternatives, the current public status and its history with public notes.
- AC2 (privacy): Given a report with hidden photos, an email or internal notes, when I open its page, then none of them is shown or included in the page or its data.
- AC3 (edge): Given a report closed as a duplicate, when I open it, then I see "Duplicate of" with a link to the original report.
- AC4 (error): Given the address of a SUBMITTED, REJECTED or non-existent report, when I open it, then I see "This report is not available." with no other detail.
- AC5 (edge): Given a report anonymised by retention, when I open it, then the page shows no photos and no location description (only the rounded location), and a note "Photos removed after the retention period."
- AC6 (REQ-028): Given a report whose public status is "Open" or "Being followed up", when I open its page, then the status disclaimer (PRD 7.3) is shown next to the status in the selected language.
- AC7 (edge, BR-05): Given a report closed with the official-channel reason, when I open its page, then the status reads "Closed: please use the official County channel (311)" and the page contains no wording such as "referred", "forwarded" or "sent to the County".

### STORY-017 - Use the site in English or Spanish
- **Priority:** MUST · **Goals:** G5 · **REQs:** REQ-013, REQ-140, REQ-142, REQ-143

As a Spanish-speaking resident, I want the whole public site in Spanish, so that I can report with confidence.

**Acceptance criteria**
- AC1: Given my browser prefers Spanish, when I first open the site, then it is shown in Spanish; otherwise it is shown in English.
- AC2: Given any public page, when I select "English" or "Español" in the language switch, then the same page reloads in that language and the choice is kept for later pages and visits.
- AC3: Given I switch language in the middle of a report, when the page changes language, then everything I entered is kept.
- AC4: Given Spanish is selected, when I go through the whole report flow, lookup, browse and privacy pages, then no English interface text remains (reporter-written text is shown as written, BR-08), and the page's language attribute is Spanish.
- AC5 (edge): Given a translation key missing in Spanish, when the page renders, then the English text is shown rather than a raw key, and the gap is logged.

### STORY-018 - Privacy notice and About page
- **Priority:** MUST · **Goals:** G6 · **REQs:** REQ-014, REQ-002, REQ-126, REQ-153

As a reporter, I want to know what happens to my data and who runs this tool, so that I can decide what to share.

**Acceptance criteria**
- AC1: Given any public page, when I select "Privacy" in the footer, then the privacy notice says: what is collected (category, location, description, optional photos, optional email), why, who can see what (public vs staff), that photo metadata is removed and public locations are rounded, the retention period (from the setting, default 12 months), how to unsubscribe, and that this is a prototype.
- AC2: Given any public page, when I select "About", then the page explains that this is an independent community tool, not a Miami-Dade County service, does not forward reports, and gives the official-channel and 911 texts with their "last verified" date.
- AC3: Given the report flow, when I am on the details step, then a "How we use your data" link opens the privacy notice without losing my input.
- AC4 (edge): Given an administrator changed the retention period (STORY-033), when I open the privacy notice, then the new period is shown.
- AC5 (privacy, SEC-012): Given the privacy notice in English or Spanish, when I read it, then it states that map images are loaded from OpenStreetMap, which receives the visitor's network address and the map area viewed, and that a report can be made without the map (text location, STORY-006).

---

## C. Staff: moderation and management

### STORY-019 - Staff sign-in and sign-out
- **Priority:** MUST · **Goals:** G3 · **REQs:** REQ-015, REQ-110, REQ-112, REQ-113

As a moderator, I want to sign in with my own account, so that only staff can manage reports and my actions are attributed to me.

**Acceptance criteria**
- AC1: Given an active staff account, when I sign in with the correct email and password, then I reach the staff area and see my name and role.
- AC2 (error): Given a wrong password or an unknown email, when I sign in, then I see "Email or password is incorrect." (the same message in both cases).
- AC3 (security, SEC-004): Given 5 failed sign-ins for one email from one network within 15 minutes, when a sixth attempt is made from that network, even with the correct password, then it is refused for 15 minutes with "Too many attempts. Try again later."
- AC4: Given I am signed in, when I select "Sign out", then my session ends and the staff area asks me to sign in again.
- AC5 (security): Given I am signed in and inactive for 30 minutes, when I next act, then I am asked to sign in again and returned to the page I was on.
- AC6 (security): Given no session, when I open any staff page or action directly, then I am sent to sign in and nothing is changed.
- AC7 (edge): Given a deactivated account (STORY-031), when it signs in with the correct password, then the AC2 message is shown.
- AC8 (security, SEC-003): Given an email that has no account, when 6 sign-ins fail within 15 minutes from one network, then the messages and refusals are exactly the same as for an existing account (AC2 for attempts 1 to 5, the AC3 refusal for the sixth).
- AC9 (security, SEC-004): Given an account locked from one network (AC3), when its owner signs in with the correct password from a different network, then sign-in succeeds. (Verified at unit or integration level: in the local Docker prototype all clients share one network.)
- Note (PM decision 2026-12-08): the lockout is per email and network, not per account alone, so that an attacker cannot lock a moderator out from elsewhere; the response is identical for known and unknown emails.

### STORY-020 - Moderation queue
- **Priority:** MUST · **Goals:** G3 · **REQs:** REQ-016

As a moderator, I want a queue of reports waiting for review, so that I handle them in order and none is forgotten.

**Acceptance criteria**
- AC1: Given SUBMITTED reports exist, when I open "Queue", then I see them oldest first, each with reference, category, submitted date-time, age (for example "3 days"), number of photos and assignee (if STORY-026 is built).
- AC2: Given an empty queue, when I open it, then I see "No reports waiting for review."
- AC3: Given I approve or reject a report, when I return to the queue, then that report is no longer listed and the queue count has gone down by one.
- AC4 (concurrency): Given two moderators open the same report, when one approves it and the other then tries to reject it, then the second action is refused with "This report was already reviewed by <name> at <time>." and the report keeps the first decision.

### STORY-021 - Approve or reject a report
- **Priority:** MUST · **Goals:** G3, G6 · **REQs:** REQ-016, BR-04

As a moderator, I want to publish good reports and reject unsuitable ones with a reason, so that only appropriate content is public.

**Acceptance criteria**
- AC1: Given a SUBMITTED report with a map point and a decision on every photo, when I select "Approve and publish", then its status becomes APPROVED, it appears on the public map and list with its rounded location, and the history records the change.
- AC2: Given a SUBMITTED report, when I select "Reject" and choose a reason from the fixed list (BR-04), then its status becomes REJECTED, it does not appear publicly, and the reporter's lookup shows the reason.
- AC3 (validation): Given I select "Reject" without a reason, when I confirm, then I see "Choose a reason." and nothing changes.
- AC4 (validation): Given a report with only a text location (no map point), when I try to approve it, then I see "Set a map point before publishing." (STORY-023 AC3) and it is not published.
- AC5 (validation): Given a report with at least one photo without a decision, when I try to approve it, then I see "Approve or hide every photo before publishing." and it is not published.
- AC6 (edge): Given reason "Duplicate of another report", when I reject, then I must enter the original's reference, which must exist, and the lookup shows "Duplicate" with a link to the original if the original is published.

### STORY-022 - Moderate each photo
- **Priority:** MUST · **Goals:** G6, G3 · **REQs:** REQ-007, REQ-017, REQ-124 · **Ships with:** STORY-008

As a moderator, I want to approve or hide each photo separately, so that I can publish a report without exposing faces, plates or unsuitable images.

**Acceptance criteria**
- AC1: Given a report with photos, when I open it, then each photo is shown to me full size with "Approve photo" and "Hide photo" controls.
- AC2: Given I hide a photo, when the report is published, then that photo is never shown publicly or returned by any public request, while approved photos are.
- AC3: Given a published report, when I hide a previously approved photo, then it disappears from public views at once and the history records it.
- AC4 (edge): Given a report with 0 photos, when I approve it, then no photo decision is asked for.
- AC5 (privacy): Given a photo I approve, when it is served publicly, then it has no metadata (REQ-124) and has a text alternative of the form "Photo 1 of 2 for <category> report".

### STORY-023 - Redact and correct a report before publishing
- **Priority:** MUST · **Goals:** G6, G2, G3 · **REQs:** REQ-017, REQ-019

As a moderator, I want to remove personal details and fix the category or location, so that published reports are accurate and safe.

**Acceptance criteria**
- AC1: Given a report in any status except REJECTED, when I edit the description or the location description and save, then the new text replaces the old one, the old text is not kept anywhere in the product, and the history records "Description redacted by <name>" without the old text.
- AC2: Given a report, when I change the category to another active category, then the change is saved and recorded in the history with the old and new category.
- AC3: Given a report with only a text location, when I place a map point inside the service area and save, then the report has an exact location and can be approved.
- AC4 (validation): Given I set a point outside the service area or an empty description, when I save, then the same validation messages as STORY-005 AC5 and STORY-007 AC2 are shown and nothing is saved.
- AC5: Given a published report, when I change its location, then its public rounded location updates accordingly.

### STORY-024 - Update the status with a public note
- **Priority:** MUST · **Goals:** G3, G4 · **REQs:** REQ-018, REQ-028, BR-05, BR-09

As a moderator, I want to move a published report through its statuses with an optional public note, so that reporters and viewers see honest progress.

**Acceptance criteria**
- AC1: Given an APPROVED report, when I set it to IN_PROGRESS, RESOLVED or CLOSED, then the new status is shown publicly and in the lookup, and the history records the change, date-time and actor.
- AC2: Given an IN_PROGRESS report, when I set it to RESOLVED or CLOSED, then the same happens.
- AC3 (validation): Given I choose CLOSED, when I confirm without a closure reason (BR-05), then I see "Choose a reason." and nothing changes.
- AC4: Given I add a public note of up to 500 characters, when I save the change, then the note appears with that status in the public history; a reminder "Do not include personal details or promise dates" is shown next to the note field.
- AC5 (validation): Given a public note longer than 500 characters, when I type, then input stops at 500.
- AC6 (negative): Given any status, when I look for a transition not in process.md 1.2 (for example SUBMITTED to RESOLVED), then it is not offered, and a direct attempt is refused with "This status change is not allowed."
- AC7: Given I choose CLOSED, when the closure reasons are listed, then they are exactly the BR-05 list (duplicate; please use the official County channel (311); could not be verified; no longer relevant), and choosing the official-channel reason shows the report publicly as "Closed: please use the official County channel (311)".

### STORY-025 - Report history (audit trail)
- **Priority:** MUST · **Goals:** G3 · **REQs:** REQ-019, REQ-118

As a moderator, I want to see everything that happened to a report, so that I understand its state and who did what.

**Acceptance criteria**
- AC1: Given a report, when I open its staff page, then I see a chronological history with one entry per event: submission, every status change, category or location change, redaction, photo decision, assignment, internal note added, reopening, retention anonymisation; each with date-time (America/New_York), actor (staff name, "Reporter" or "System") and the change.
- AC2 (negative): Given the history, when I look for an edit or delete control, then none exists for any staff role.
- AC3: Given the submission entry, when it is shown, then it says "Submitted by reporter" with no identifying detail.
- AC4 (edge): Given a staff account was later deactivated, when I view an entry it created, then the actor's name is still shown.

### STORY-026 - Assign a report to a moderator
- **Priority:** SHOULD · **Goals:** G3 · **REQs:** REQ-020

As a moderator, I want to assign a report to myself or a colleague, so that we don't duplicate work.

**Acceptance criteria**
- AC1: Given a report in any status except REJECTED, when I select an active staff member (or "Unassigned") as assignee, then the assignee is saved, shown in the queue and staff lists, and recorded in the history.
- AC2: Given reports assigned to me, when I select the "Assigned to me" view, then only those reports are listed.
- AC3 (edge): Given an assignee whose account is deactivated, when their reports are listed, then they show as "Unassigned (former staff: <name>)" and can be reassigned.
- AC4 (privacy): Given a published report, when its public page is viewed, then no assignee is shown.

### STORY-027 - Internal notes
- **Priority:** SHOULD · **Goals:** G3 · **REQs:** REQ-020, REQ-121

As a moderator, I want to leave notes for other staff on a report, so that context is shared without being public.

**Acceptance criteria**
- AC1: Given a report, when I add an internal note of 1-2000 characters (AS-03), then it is shown on the staff page with my name and the date-time, newest first.
- AC2 (validation): Given an empty note, when I save, then I see "Write a note first." and nothing is saved.
- AC3 (privacy): Given a report with internal notes, when its public page, lookup result, emails, export and public data responses are inspected, then no internal note text appears.
- AC4 (negative): Given a saved note, when I look for an edit or delete control, then none exists (notes are part of the history).

### STORY-028 - Link a duplicate to the original
- **Priority:** SHOULD · **Goals:** G3 · **REQs:** REQ-021

As a moderator, I want to mark a published report as a duplicate of an earlier one, so that people follow a single report.

**Acceptance criteria**
- AC1: Given a published report, when I close it with reason "Duplicate" and enter the reference of another published report, then the report becomes CLOSED, its public page shows "Duplicate of" with a link, and the original shows "1 duplicate report linked".
- AC2 (validation): Given I enter a reference that does not exist, is not published, or is the report itself, when I confirm, then I see "Enter the reference of another published report." and nothing changes.
- AC3 (edge): Given the original is later reopened or resolved, when the duplicate's public page is viewed, then it still links to the original and shows the original's current status.

### STORY-029 - Search and filter all reports (staff)
- **Priority:** SHOULD · **Goals:** G3 · **REQs:** REQ-022

As a moderator, I want to find any report, so that I can follow up on reports outside the queue.

**Acceptance criteria**
- AC1: Given reports in all statuses, when I open "All reports", then I see a list of 25 per page, newest first, with reference, category, status, submitted date and assignee.
- AC2: Given the list, when I filter by status, category, assignee and submitted-date range, or search by reference or words in the description, then only matching reports are listed and the filters can be combined.
- AC3: Given a search with no matches, when I run it, then I see "No reports match." with a "Clear filters" control.

### STORY-030 - Reopen a report or reverse a rejection
- **Priority:** SHOULD · **Goals:** G3 · **REQs:** REQ-018

As a moderator, I want to reopen a resolved or closed report, or correct a wrong rejection, so that mistakes and recurring issues can be handled.

**Acceptance criteria**
- AC1: Given a RESOLVED or CLOSED report, when I select "Reopen" and enter a public note, then the status becomes IN_PROGRESS, it shows publicly as "Being followed up", and the history records the reopening.
- AC2 (validation): Given I select "Reopen" without a public note, when I confirm, then I see "Explain why the report is reopened." and nothing changes.
- AC3: Given a REJECTED report, when I select "Reverse rejection", enter an internal note and decide every photo, then the status becomes APPROVED and the report is published.
- AC4 (edge): Given a REJECTED report that has only a text location, when I reverse the rejection, then I must first set a map point (STORY-021 AC4).

### STORY-031 - Manage staff accounts
- **Priority:** MUST · **Goals:** G3 · **REQs:** REQ-015, REQ-111, REQ-112, REQ-118

As an administrator, I want to add, change and deactivate staff accounts, so that only current moderators have access.

**Acceptance criteria**
- AC1: Given I am an administrator, when I create an account with name, email, role (moderator or administrator) and an initial password that meets REQ-112, then the person can sign in, and the event is recorded with my name.
- AC2 (validation): Given an email already used by another account, or a password under 12 characters or on the common-password list, when I save, then I see the specific error and no account is created.
- AC3: Given an active account, when I deactivate it, then that person can no longer sign in and any open session ends at its next action; their past actions stay attributed to them.
- AC4 (edge): Given I am the only active administrator, when I try to deactivate my own account or change my role to moderator, then it is refused with "There must be at least one active administrator."
- AC5 (permission): Given I am a moderator, when I open staff account management or call its actions directly, then access is refused.
- AC6: Given I am signed in, when I change my own password with my current password, then the new password works and the old one does not.

### STORY-032 - Manage categories
- **Priority:** SHOULD · **Goals:** G2, G3 · **REQs:** REQ-004, REQ-023, REQ-144

As an administrator, I want to add, edit and deactivate categories, so that the list fits the issues people report.

**Acceptance criteria**
- AC1: Given I am an administrator, when I add a category with an English and a Spanish name (required), descriptions and optional emergency hints, then it appears in the reporter's category step in both languages.
- AC2: Given a category used by existing reports, when I deactivate it, then it is no longer offered to reporters, while existing reports keep it.
- AC3 (validation): Given a name already used by another active category in the same language, or a missing Spanish name, when I save, then I see the error and nothing is saved.
- AC4 (edge): Given only one active category remains, when I try to deactivate it, then it is refused with "At least one category must stay active."
- AC5 (permission): Given I am a moderator, when I try to manage categories, then access is refused.

### STORY-033 - Manage official-channel texts and the retention setting
- **Priority:** SHOULD · **Goals:** G6 · **REQs:** REQ-023, REQ-024, REQ-001, REQ-144

As an administrator, I want to update the official-channel and 911 texts and the retention period without a developer, so that the information stays correct.

**Acceptance criteria**
- AC1: Given I am an administrator, when I edit the emergency banner text, the official-channel text or the 311 hours text in English or Spanish and enter a "last verified" date, then the new text appears on all public pages and in new emails.
- AC2 (validation): Given I empty the emergency banner or official-channel text, when I save, then it is refused with "This text is required."
- AC3: Given I set the retention period in whole months between 1 and 12, when I save, then the next retention run (STORY-034) and the privacy notice use the new value.
- AC4 (validation): Given a retention period outside 1-12 months, when I save, then it is refused with "Enter a number of months from 1 to 12." (Longer periods would exceed the CEO decision D8.)
- AC5 (permission): Given I am a moderator, when I try to change settings, then access is refused.
- AC6 (validation, SEC-011): Given I edit the first line of the emergency banner text in either language, when I save a first line that does not contain "911", then it is refused with a message (draft: "The emergency text must contain 911."; wording by ux-ui-designer) and nothing is saved.
- AC7 (negative, SEC-011): Given the settings screen, when I look for a way to change the banner's "Call 911" link, then none exists: the link always opens the call screen with 911 (STORY-001 AC3), whatever text is saved.
- Note: if this story slips, the texts and the period are still configuration values changeable without code changes (REQ-023), only without an admin screen.

### STORY-034 - Automatic retention: delete or anonymise personal data
- **Priority:** MUST · **Goals:** G6 · **REQs:** REQ-024, REQ-125

As the operator, I want personal data removed automatically after the retention period, so that we keep nothing longer than decided.

**Acceptance criteria**
- AC1: Given a published report submitted more than the retention period ago (default 12 months), when the retention run happens, then its email, all its photos, its exact location and its location description are deleted; the rounded location, moderated description, category, dates and status history remain; and the history records "Anonymised by retention".
- AC2: Given a REJECTED or SUBMITTED report submitted more than the retention period ago, when the retention run happens, then the report, its photos and its history are deleted.
- AC3 (edge): Given a report submitted 1 day less than the retention period ago, when the run happens, then nothing about it changes.
- AC4: Given the system runs, when a day passes, then the retention run happens at least once automatically; an administrator can also start it by hand and sees how many reports were anonymised and deleted.
- AC5 (edge): Given the run is started twice, when it finishes, then the result is the same as running it once.
- AC6 (edge): Given an anonymised report is linked as a duplicate original, when its duplicates are viewed, then the link still works.

### STORY-035 - Seeded demo data, demo accounts and demo label
- **Priority:** MUST · **Goals:** all · **REQs:** REQ-025, REQ-029, REQ-117, REQ-150

As the CEO reviewing the prototype, I want it to start with realistic demo data, so that I can see every feature without typing reports first.

**Acceptance criteria**
- AC1: Given a fresh start of the prototype, when it is ready, then it contains at least 40 fictional reports covering every category, every status (including at least 5 SUBMITTED in the queue and 2 REJECTED), both languages in the descriptions, and locations spread across the county.
- AC2 (privacy): Given the demo data, when it is reviewed, then it contains no real person's name, email, phone, or photo of a person or licence plate; demo emails use reserved example domains (for example example.org).
- AC3: Given a fresh start, when it is ready, then one administrator and two moderator accounts exist, with emails on a reserved example domain (example.org) and passwords that meet REQ-112.
- AC4: Given the demo is reset with the documented command, when it restarts, then the data returns to the seeded state.
- AC5 (edge): Given seeded reports with back-dated submission dates, when the dataset is built, then at least 2 reports are older than 12 months so the retention run can be demonstrated.
- AC6: Given seeded reports with photos, when they are inspected, then the photos are openly licensed or generated, and contain no metadata.
- AC7 (REQ-029): Given the prototype runs with the seeded demo dataset, when any public or staff page loads, then its footer shows "Prototype with fictional demo data" (Spanish: "Prototipo con datos de demostración ficticios") in the page's language; staff pages, which are English-only (AS-09), show the English text.
- AC8 (edge): Given a page at 320 px width, or an error page (for example "This report is not available."), when it loads with seed data, then the demo label is still shown as text in the footer and has no dismiss control.
- AC9 (security, SEC-008): Given a fresh install, when it starts, then the demo staff passwords are generated for that install and shown only by the documented credentials command (`make credentials`); no fixed demo password exists in the repository or documentation, and the passwords do not appear in the application's console output or logs (REQ-117, PM decision 2026-12-08).
- AC10 (edge): Given an install that already generated its demo passwords, when it is restarted, then the same passwords still work; when the demo is reset (AC4), then new passwords are generated.

---

## D. Could-have stories

### STORY-036 - Search for an address to place the point
- **Priority:** COULD · **Goals:** G1, G5 · **REQs:** REQ-027, REQ-005, REQ-153 · **Precondition:** OQ-03 confirmed (Nominatim covered by the OSM decision, or M3 approved)

As a reporter who knows the address, I want to type it and find it on the map, so that I don't have to pan the map.

**Acceptance criteria**
- AC1: Given the location step, when I type an address and select "Search" (no search while typing), then up to 5 matches inside the service area are listed as text, and selecting one places the point there.
- AC2 (error): Given no match, or the search service is unavailable, when I search, then I see "No address found. Place the point on the map or describe the location instead." and the other options keep working.
- AC3 (policy): Given many searches, when they are sent, then at most 1 request per second reaches the external service and repeated identical searches are answered from a cache.

### STORY-037 - See nearby published reports before submitting
- **Priority:** COULD · **Goals:** G3 · **REQs:** REQ-021, REQ-012

As a reporter, I want to see if the issue was already reported near my point, so that I don't send a duplicate.

**Acceptance criteria**
- AC1: Given I place a point and choose a category, when published reports of the same category that are open (APPROVED or IN_PROGRESS) exist within 200 m, then up to 3 are listed with their public status and a link, plus "Report anyway".
- AC2: Given none exist, when I continue, then no list is shown and the flow is unchanged.
- AC3 (privacy): Given the list, when it is shown, then it uses only public data (rounded locations, moderated text).

### STORY-038 - Export published reports as CSV
- **Priority:** COULD · **Goals:** G3 · **REQs:** REQ-026, REQ-121

As an administrator, I want to export published reports, so that I can share figures or pass them to the official channel by hand.

**Acceptance criteria**
- AC1: Given I am staff, when I export with the current staff filters, then I get a CSV file with the public report id (the id in the public report page address, never the reporter's reference number, SEC-016), category, public status, submitted date, rounded latitude and longitude, location description and moderated description, UTF-8 encoded so Spanish characters display correctly.
- AC2 (privacy): Given the export, when it is inspected, then it contains no reference number, email, exact location, internal note, photo or staff name, and no SUBMITTED or REJECTED report.
- AC3 (security): Given a description starting with "=", "+", "-", "@", a tab or a carriage return, when it is exported, then it is written so that spreadsheet programs do not run it as a formula.

### STORY-039 - Staff dashboard counts
- **Priority:** COULD · **Goals:** G3 · **REQs:** REQ-022

As a moderator, I want to see summary counts, so that I know the workload at a glance.

**Acceptance criteria**
- AC1: Given reports exist, when I open the staff home page, then I see counts by status and the age of the oldest SUBMITTED report.
- AC2 (edge): Given no reports, when I open the page, then all counts show 0 and the oldest age shows "none".

---

## INVEST check

| Check | Result |
|---|---|
| Independent | Each story can be built and tested alone, except the declared pairs (STORY-008 with STORY-022, STORY-009 with STORY-013) and data prerequisites (staff stories need STORY-019; publishing needs STORY-021). These are ordering dependencies for step 4, not merged scope |
| Negotiable | ACs fix behaviour, not UI layout or technology. The exact wording of texts is a draft for UX and native-speaker review |
| Valuable | Each story names a persona-level benefit |
| Estimable | Concrete limits are given (lengths, counts, sizes, rates, time-outs) |
| Small | The largest stories (STORY-005, STORY-010, STORY-034) are each expected to fit one or two tasks. The architect may split them further in `work-packages.md` |
| Testable | Every story has at least 2 ACs, and every story has at least one error, validation, permission, privacy or edge-case AC |
