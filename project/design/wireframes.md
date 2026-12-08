---
id: WIRE-001
title: Text wireframes for every screen
status: IN_REVIEW
owner: ux-ui-designer
updated: 2026-12-06
links: [UX-001, UISPEC-001, PRD-001, STORIES-001]
---
# Wireframes

Text wireframes, mobile first. Routes are suggestions for the architect, not a contract. Copy shown is English. Spanish for all safety-critical and key strings is in `project/design/ui-spec.md` section 6, keyed by the same screen id. Component names (for example `EmergencyBanner`, `StatusChip`) are defined in `ui-spec.md` section 3.

Conventions: `[Button]`, `(o)` radio, `[x]` checkbox, `____` text input, `<link>`, `{...}` conditional or dynamic content. `h1` and `h2` mark heading levels.

## 0. Screen index and story coverage

| Screen id | Screen | Route (suggested) | Stories |
|---|---|---|---|
| SHELL | Public page shell (banner, notice, header, footer) | every public page | STORY-001, 002, 017 |
| PUB-01 | Home | `/` | STORY-002, 003 (entry), 017 |
| PUB-02 | Step 1: Emergency check | `/report/check` | STORY-003 |
| PUB-03 | 911 guidance (result of Yes or Not sure) | `/report/check` (response) | STORY-001, 003 |
| PUB-04 | Step 2: What and where (category + location) | `/report/where` | STORY-004, 005, 006 |
| PUB-05 | Step 3: Details (description, date, photos, email) | `/report/details` | STORY-007, 008, 009, 018 AC3 |
| PUB-06 | Step 4: Review and submit | `/report/review` | STORY-010, 011 |
| PUB-07 | Confirmation | `/report/done` | STORY-002 AC3, 010 |
| PUB-08 | Look up a report | `/lookup` | STORY-012, 011 AC4 |
| PUB-09 | Browse reports (map + list + filters) | `/reports` | STORY-014, 015 |
| PUB-10 | Public report page | `/reports/{public-id}` | STORY-016 |
| PUB-11 | About | `/about` | STORY-002, 018 |
| PUB-12 | Privacy | `/privacy` | STORY-018 |
| PUB-13 | Error and not-found pages | 404, 500 | REQ-115 |
| STF-01 | Staff sign in | `/staff/sign-in` | STORY-019 |
| STF-02 | Queue (home of staff area) | `/staff/queue` | STORY-020, 039 (counts, COULD) |
| STF-03 | Staff report detail and actions | `/staff/reports/{id}` | STORY-021, 022, 023, 024, 025; SHOULD: 026, 027, 028, 030 |
| STF-04 | All reports (search and filter) | `/staff/reports` | STORY-029 (SHOULD) |
| STF-05 | Staff accounts | `/staff/accounts` | STORY-031 |
| STF-06 | Change my password | `/staff/password` | STORY-031 AC6 |
| STF-07 | Categories | `/staff/categories` | STORY-032 (SHOULD) |
| STF-08 | Settings, texts and retention | `/staff/settings` | STORY-033 (SHOULD), 034 AC4 (MUST: manual run) |

### 0.1 MUST story to screen matrix (definition of done check)

| MUST story | Screen(s) | MUST story | Screen(s) |
|---|---|---|---|
| STORY-001 | SHELL, PUB-03 | STORY-019 | STF-01, STF-02 (session) |
| STORY-002 | SHELL, PUB-01, PUB-07, PUB-11 | STORY-020 | STF-02 |
| STORY-003 | PUB-01, PUB-02, PUB-03 | STORY-021 | STF-03 |
| STORY-004 | PUB-04 | STORY-022 | STF-03 (photos), PUB-10 |
| STORY-005 | PUB-04 | STORY-023 | STF-03 (edit forms) |
| STORY-006 | PUB-04 | STORY-024 | STF-03 (status panel), PUB-08, PUB-10 |
| STORY-007 | PUB-05 | STORY-025 | STF-03 (history) |
| STORY-008 | PUB-05, PUB-06 | STORY-031 | STF-05, STF-06 |
| STORY-010 | PUB-06, PUB-07 | STORY-034 | STF-08 (manual run, result); automatic run has no screen; PUB-10 (anonymised note) |
| STORY-011 | PUB-06 (rate-limit and honeypot), PUB-08 | STORY-035 | No dedicated screen. See note 0.2 |
| STORY-012 | PUB-08 | | |
| STORY-014 | PUB-09 | | |
| STORY-016 | PUB-10 | | |
| STORY-017 | SHELL (language switch), all public screens | | |
| STORY-018 | PUB-11, PUB-12, PUB-05 (link) | | |

All 25 MUST stories map to at least one screen. SHOULD and COULD screens are designed so they can be dropped without redesign (section 0.3).

### 0.2 STORY-035 (demo data) note

No screen. Design needs from the seed data: (a) all seeded text exists in English and Spanish where the public sees it, (b) every seeded photo has a meaningful, neutral description for its text alternative, (c) staff credentials are never shown in the UI (they come from environment configuration), (d) at least one report per state so every state below can be demonstrated. Story suggestion to the business-analyst (not added to scope): a small "Prototype: fictional demo data" label in the footer so demo viewers are never confused about whether reports are real (see ui-spec section 9, UQ-09).

### 0.3 If SHOULD stories slip

| Dropped story | UI change |
|---|---|
| STORY-009 and 013 (email) | Remove the email field in PUB-05 and its row in PUB-06. Remove email text on PUB-07 |
| STORY-015 (filters) | Remove the filter panel in PUB-09. Keep the list and map |
| STORY-026 to 030 | Remove the matching panels in STF-03 (assign, notes, duplicate link, reopen, reverse rejection). STF-04 not built |
| STORY-032 and 033 | STF-07 not built. STF-08 keeps only "Run retention now" (MUST, STORY-034 AC4) |

---

## SHELL: Public page shell (every public page)

Stories: STORY-001, 002, 017. Components: `EmergencyBanner`, `SkipLink`, `SiteHeader`, `LanguageSwitch`, `IndependenceNotice`, `SiteFooter`.

Mobile (320 px) layout and reading order:

```
+------------------------------------------+
| EMERGENCY INFORMATION (region)  [sticky]  |  dark red band, white text
| Emergency, or a crime or fire in         |
| progress? Call 911.   [ Call 911 ]       |
| Cannot speak safely? Text 911. This app  |
| is not monitored for emergencies.        |
+------------------------------------------+
| <Skip to main content>   (visible on focus)
+------------------------------------------+
| Neighborhood Reports (link to Home)      |
| [English] [Espanol]       (lang switch)  |
| Independent community tool - not an      |
| official Miami-Dade County service.      |
| <About>                                  |
| Report an issue | Look up | Browse       |  (wraps to 2 lines if needed)
+------------------------------------------+
| <main id="main"> page content </main>    |
+------------------------------------------+
| <About> <Privacy> <Look up a report>     |
| Emergency? Call 911. Text 911 if you     |
| cannot speak. Not monitored.             |
| Independent community tool, not an       |
| official Miami-Dade County service.      |
| Prototype with fictional demo data       |  <- footer.demo, REQUIRED
+------------------------------------------+
```

Rules:
1. The emergency region is the first thing in the page source and reading order (STORY-001 AC1). It has no close, dismiss or collapse control (AC4). The "Call 911" control is a link `tel:911` styled as a button (AC3). It never dials by itself.
2. The region is `position: sticky; top: 0` at all widths, so the 911 message stays reachable on scroll (AC2). Maximum height at 320 px is 5.5 rem (88 px). Anchors and focus must not land behind it: `scroll-padding-top` equals the banner height (WCAG 2.4.11).
3. In a short viewport (height under 500 px, for example a phone in landscape) the banner becomes non-sticky, because it would cover too much. The footer repeats the 911 line (AC2 "repeated link").
4. Skip link goes second, after the emergency region, so the emergency text is first in reading order. The focus order is: Call 911, Skip link, product name, language switch, About link, primary links, main content, footer.
5. Product name is a plain text wordmark. No logo, no seal, no County name as the product name (STORY-002 AC2). Working name "Neighborhood Reports" / "Reportes del Vecindario". Needs human confirmation (UQ-02).
6. Independence notice is the text on its own line under the header, on every page (STORY-002 AC1), 14 px minimum, normal contrast. Not hidden at small sizes.
7. Language switch: two links or buttons. The current language is marked with `aria-current="true"` and also visibly (bold with underline) and the other has `lang="es"` or `lang="en"`. On form pages the switch is a submit button that carries the entered values (UX-001 section 3.2).
8. The `<html lang>` is `en` or `es`. Reporter-written text carries `lang` only if known (not detected), so it is left unmarked.
9. Demo label (REQ-029, STORY-035 AC7 and AC8, ui-spec DEC-12): the footer ends with the text "Prototype with fictional demo data" (Spanish: "Prototipo con datos de demostración ficticios"). It is required on every public page and every staff page, including 404, 500, sign in and confirm pages, while the seeded demo dataset is in use. It has no link, no dismiss control and is visible at all widths.

Desktop (from 768 px): one row header: wordmark left, primary links centre, language switch right. Notice below the header, full width. Content max width 960 px, centred. Banner text on one line, "Call 911" button right.

States: no loading state (server-rendered). If JavaScript is disabled: nothing in the shell changes. No-permission: not applicable.

---

## PUB-01 Home

Stories: STORY-002 AC3, STORY-003 (entry), STORY-017.

```
h1  Report a non-emergency problem in Miami-Dade County
p   Potholes, broken streetlights, illegal dumping, flooding and
    similar issues in public places. No account needed.
[ Report an issue ]                      (primary, full width on mobile)
[ Look up a report ]  [ Browse reports ] (secondary)
-----------------------------------------------------------------
h2  Before you start
ul  - A moderator reviews each report before it is published.
    - Your location is shown to the public only to about 100 m.
    - Do not include names or phone numbers.
-----------------------------------------------------------------
h2  Who receives your report?  (OfficialChannelBox)
p   This is an independent community tool. It is not an official
    Miami-Dade County service and does not send your report to the
    County. To request County service, call 311 (or 305-468-5900) or
    visit miamidade.gov/311. Some cities, such as Miami Beach, have
    their own channels.
```

Notes: the official-channel text is the configurable text (STORY-033, PRD 7.3), shown in full (STORY-002 AC3). "Report an issue" is the only primary button on the page. No "response time", no counts of resolved reports.

States:

| State | Design |
|---|---|
| Loading | Not applicable (static) |
| Empty | Not applicable |
| Error | Generic error page (PUB-13) |
| Success | Not applicable |
| No-permission | Not applicable |

Desktop: the three buttons in one row, "Before you start" and "Who receives your report?" side by side (two columns from 768 px).

---

## PUB-02 Step 1: Emergency check

Stories: STORY-003 AC1, AC3, AC4, AC5. Route `/report/check`. Title: "Step 1 of 4: Is this an emergency? - Neighborhood Reports".

```
Step 1 of 4                       (progress text, not colour only)
h1  Is anyone in danger, or is this happening right now?
p   Examples: a fire, a crime in progress, an injury, downed power
    lines, a gas smell, or water entering a home.
[ Yes ]                          3 equal buttons, full width on mobile,
[ Not sure ]                     same size, same weight, stacked,
[ No, it is not an emergency ]   in this order
<Cancel>
```

Behaviour:
1. Each answer is a submit button (`name="answer"`, `value="yes|unsure|no"`) in one form. No JavaScript is needed. No default selection, no pre-focus on any answer.
2. "Yes" and "Not sure" lead to PUB-03. "No" opens PUB-04 and marks the draft as "check passed".
3. Opening any later step (`/report/where` and so on) without a passed check redirects here with an info message: "Please answer this question first." (STORY-003 AC4). Starting a new report always shows this step (AC5).
4. The three answers are equal in visual weight on purpose: no choice is nudged.

States:

| State | Design |
|---|---|
| Loading | Not applicable (buttons submit a form). While the server responds the clicked button shows "Please wait" text and the others are disabled (JavaScript enhancement only) |
| Empty | Not applicable |
| Error | Server error: error page PUB-13 with the 911 line. Draft is not created |
| Success | Not applicable |
| No-permission | Not applicable |

Desktop: content column 640 px. Buttons stay stacked (a deliberate choice: avoids a left-to-right preference).

---

## PUB-03 911 guidance

Stories: STORY-001, STORY-003 AC2. Shown in place of the form for "Yes" or "Not sure". Title: "Call 911 - Neighborhood Reports".

```
h1  Call 911 now
p   {Yes}       Call 911. If you cannot speak safely, you can text 911.
    {Not sure}  If you are not sure, call 911. They can help you decide.
[ Call 911 ]    (tel:911, danger style, full width, 56 px high)
p   Do not use this site for emergencies. It is not monitored.
    Stay safe.
<I answered by mistake - go back>      (returns to PUB-02)
```

Notes: the report form never opens from here. There is no "continue anyway" link: only "go back", which returns to the question, not to the form. Large 911 button repeats the banner on purpose. The page has the same shell as every page. Focus moves to the `h1` on load (the page is a new full page, so the natural start of `main`).

States: all states not applicable. If the device cannot place calls, the number remains readable text: "911".

---

## PUB-04 Step 2: What and where

Stories: STORY-004, 005, 006. Route `/report/where`. Title: "Step 2 of 4: What and where - Neighborhood Reports".

```
Step 2 of 4
h1  What and where
{ErrorSummary when invalid}
-----------------------------------------------------------------
fieldset  legend (h2 look): What is the issue?    [required]
  (o) Pothole or road damage
      Holes, cracks, sunken pavement on a public road
  (o) Streetlight or traffic signal
      Light out or flickering, signal fault
  ...12 choices, description under each name...
  {hint block under the selected choice, class "hint":
   "If the damage has just caused a crash or someone is hurt,
    call 911"}
  {inline error: Choose a category}
-----------------------------------------------------------------
fieldset  legend (h2 look): Where is it?          [required: map point OR words]
  <Skip the map and describe the location in words>   -> #location-text
  [ Use my location ]   [ Place point here ]          (JS only)
  +------------------------------------------+
  |  MAP region (label "Map. Arrow keys move |
  |  the map. + and - keys zoom.")           |
  |        (+)  crosshair at centre          |
  |  [+][-]   (c) OpenStreetMap contributors |
  +------------------------------------------+
  p#point-status  role="status": "Point set on the map." / "No point set yet."
  details#location-text {open when no JS, when map fails, or on error}
    summary: "Describe the location in words instead"
    label  "Where is it? (street, cross street, landmark)"
    ____ (textarea 2 rows, max 300)   "0 of 300"
-----------------------------------------------------------------
[ Continue ]                            <Back>
```

Behaviour:
1. Category choice: one radio group, all 12 active categories in the selected language, name in bold, description under it, each radio at least 44 px high with the whole row clickable. Each radio has `aria-describedby` pointing to its description and its emergency hint. The hint of the checked choice is displayed in a bordered "hint" block (CSS `:checked` works without JavaScript). Hints for unselected choices are hidden visually but stay in the accessible description (STORY-004 AC2). Hint text never names an emergency type as a category (AC4). Deactivated categories are not rendered (AC5).
2. Map (JavaScript enhancement, Leaflet and OpenStreetMap tiles): tap or click places one point. Tapping elsewhere moves it. Dragging the marker is optional, never required (2.5.7).
3. Keyboard: the map container is focusable (`tabindex="0"`), with an accessible name and instructions via `aria-describedby`. Arrow keys pan, `+` and `-` zoom (Leaflet defaults). "Place point here" puts the point at the map centre. A crosshair at the centre shows what will be placed. Focus never gets trapped: Tab moves on from the map container.
4. "Use my location": on success places the point, centres the map, and announces "Point set on the map from your device location." On denial or failure shows, in the status area, "We could not get your location. Place the point on the map or describe the location instead." Nothing else changes (STORY-005 AC3).
5. Point status is a text line (`role="status"`) so the state is never only a marker on a map. After placement it reads "Point set on the map." and shows a "Remove point" link.
6. Outside the service area: the server rejects the point (and JavaScript may check a simplified boundary first): "This location is outside Miami-Dade County. This tool only accepts reports inside the county." The point is shown as not accepted and Continue is refused (AC5).
7. Without a point, the location text must be 5 to 300 characters. With both, both are kept (STORY-006 AC4). Error: "Describe the location (at least 5 characters) or place a point on the map."
8. Hidden fields `lat` and `lng` carry the point. Without JavaScript the map is not rendered and the details block is open: the person types the location and continues. With tiles blocked the map region shows "The map could not load." and the text option opens (STORY-006 AC5).
9. OSM attribution "© OpenStreetMap contributors" is always visible on the map (STORY-005 AC6).
10. Back goes to step 1 and keeps the draft. The category is never lost on a validation error.

States:

| State | Design |
|---|---|
| Loading | Map area shows a grey box with the text "Loading map..." (visible text, `aria-busy`). The rest of the form is usable meanwhile |
| Empty | Initial: no category selected, "No point set yet." |
| Error | ErrorSummary at the top of `main`: "Choose a category", "This location is outside...", "Describe the location (at least 5 characters)...". Inline errors under each fieldset. Input kept. Geolocation error and tile error are inline messages inside the map block (not blocking) |
| Success | Point set and category chosen. No separate success message, Continue proceeds |
| No-permission | Browser denies geolocation: covered by the Error row |

Mobile: category list at full width (about 64 px per choice, so about 770 px), then the map at 60 vh minimum height 320 px, with the buttons above the map (44 px tall each). Desktop (from 768): same single column, 640 px wide. The map is 640 x 400 px. The buttons sit in one row.

---

## PUB-05 Step 3: Details

Stories: STORY-007, 008, 009 (SHOULD), 018 AC3. Route `/report/details`.

```
Step 3 of 4
h1  Details
{ErrorSummary}
label  Describe the issue                        [required]
hint   Do not include names, phone numbers or other personal details.
____ (textarea 6 rows, maxlength 2000)           "0 of 2000 characters"
{error: Describe the issue in at least 10 characters.}
-----------------------------------------------------------------
label  When did you notice it? (optional)
____ (date input, max = today, format shown: MM/DD/YYYY or DD/MM/YYYY by language)
{error: The date cannot be in the future.}
-----------------------------------------------------------------
h2 Photos (optional)
hint   Up to 3 photos, JPEG, PNG or WebP, up to 10 MB each.
       Avoid photos of people's faces or licence plates.
       Location data in photos is removed.
{existing photos: thumbnail, file name, [Remove photo 1: name]}
label "Add a photo" [ Choose file ]   (up to 3 inputs without JS;
                                       one multi-select with JS)
{progress: "Uploading 2 of 3... 45%" role="progressbar" and text}
{per-file error: "photo.pdf is not a JPEG, PNG or WebP image."}
-----------------------------------------------------------------
{only if STORY-009 and 013 are built}
label  Email (optional, only for updates on this report)
hint   We use it only to tell you when this report changes.
       <How we use your data> (privacy link, opens same tab, keeps draft)
____ (type email, autocomplete="email")
{error: Enter a valid email address or leave it empty.}
-----------------------------------------------------------------
[ Continue ]                           <Back>
```

Behaviour:
1. Photos are uploaded when this step is submitted, and stay in the draft (shown as thumbnails with names and a Remove button) so that later errors or a failed submit never lose them (STORY-010 AC4). A thumbnail's `alt` is "Preview of {file name}". Remove is a button named "Remove photo {n}: {file name}".
2. A fourth photo is refused with "You can add up to 3 photos." A file over 10 MB or of the wrong content type is refused with a message naming the file and the reason (STORY-008 AC2, AC3). Other files in the same upload are still accepted.
3. Progress: with JavaScript, per-upload progress as text and a progress bar. Without it, the browser's own indicator, plus a notice under the button "Uploading photos can take a minute on a slow connection." (REQ-132). The Continue button is disabled and relabelled "Uploading..." during an upload, with `aria-disabled` rather than hiding it.
4. Counter: `maxlength` stops input at 2000. The visible counter updates as the person types. The screen-reader announcement is separate and only at 90% and at the limit ("200 characters left", "Limit reached"), so each keystroke is not announced.
5. The date field uses the native control with a visible label and hint on format. The "future" check is also done on the server.
6. The email field is shown only if the email stories ship (PRD coupling rule).
7. "How we use your data" opens the privacy notice without losing input: it is a link to PUB-12 that first saves the draft fields by submitting the form to a "save and go" action, then returns here via Back (STORY-018 AC3). If that is too heavy for the architect, the alternative is `target="_blank"` with the visible text "(opens in a new tab)"; both are acceptable.
8. No name, phone or address field exists (STORY-007 AC6).

States:

| State | Design |
|---|---|
| Loading | Upload in progress as in 3. Continue is disabled with text "Uploading..." |
| Empty | Initial state: fields empty, no photos, "0 of 2000 characters" |
| Error | ErrorSummary and inline messages. All typed text and accepted photos kept. A file that failed shows its own error line next to the file input |
| Success | Thumbnails of accepted photos with names |
| No-permission | Not applicable |

Mobile: single column, "Choose file" uses the device camera or gallery (native). Desktop: single column 640 px, the date field and the email field half width.

---

## PUB-06 Step 4: Review and submit

Stories: STORY-010, 011, 008. Route `/report/review`.

```
Step 4 of 4
h1  Review your report
{ErrorSummary or SubmitError alert}
dl (summary list, each row has "Change" link with hidden context)
  Category        Pothole or road damage          <Change category>
  Location        Point set on the map            <Change location>
                  [small map, not interactive, with text equivalent]
                  Described as: "Corner of NW 7th St..."
  Description     "..."                           <Change description>
  Noticed on      Dec 4, 2026  (or "Not given")   <Change date>
  Photos          [thumb] name  [thumb] name      <Change photos>
                  (or "None")
  Email           {m***@example.org or "Not given"}  <Change email>
p   Your report will be reviewed before it is published.
    Submitting does not send it to Miami-Dade County.
    <How we use your data>
[ Submit report ]                         <Back>
```

Behaviour:
1. "Change ..." links go to the relevant step (the accessible name includes the field: "Change category"). Return to Review after editing is automatic when started from Review.
2. "Submit report" is a single form POST. With JavaScript, the button is disabled after the first press and shows "Sending..." (STORY-010 AC5). The server also guarantees one report per submission token.
3. Failure: the same page returns, with an alert at the top of `main`: "Your report was not sent. Please try again." Everything stays (STORY-010 AC4). Rate limit: "Too many reports from your connection. Please try again later." (STORY-011 AC1). The button stays available.
4. Honeypot: one extra text input named in a neutral way (for example "website"), moved off-screen with CSS, `aria-hidden="true"`, `tabindex="-1"`, `autocomplete="off"`, with no label that a screen reader would find (STORY-011 AC3). Do not use `display: none` only. Bot submissions get the normal confirmation screen but no valid reference (AC2).
5. No CAPTCHA, no puzzle, no timer.
6. The email is shown here in full (the reporter typed it). Public pages never show it.

States:

| State | Design |
|---|---|
| Loading | "Sending..." on the button and `aria-busy` on the form. A visible line "Sending your report. Please wait." for slow uploads |
| Empty | If the draft is incomplete (a required field missing, for example after a restart), redirect to the first incomplete step with the matching error |
| Error | Alert as above. Separate wording for failure and rate limit |
| Success | Redirect to PUB-07 |
| No-permission | Not applicable |

---

## PUB-07 Confirmation

Stories: STORY-010 AC2, STORY-002 AC3, STORY-013 AC1. Route `/report/done`. Title: "Report received - Neighborhood Reports".

```
h1  Your report was received
p   Your reference number:
    +-------------------------------+
    |   K7QM-4TXP-9WDR              |   large, monospace, selectable text
    +-------------------------------+
    [ Copy reference number ]   {status after press: "Copied"}
p   Save this number. It is the only way to check your report.
    {if email given: We also sent it to your email.}
p   Your report will be reviewed before it is published.
[ Check your report's status ]  (link to /lookup with the reference filled in)
-----------------------------------------------------------------
h2  Who receives your report?  (OfficialChannelBox, same text as Home)
<Report another issue>   <Browse reports>
```

Behaviour:
1. The reference is real text in a normal element with a visible label. Format is decided by the architect. The design assumes 12 characters or fewer, upper case, grouped in fours, no look-alike characters (0, O, 1, I). Shown grouped, and the lookup accepts any case and dashes (STORY-012 AC5).
2. "Copy" is a JavaScript enhancement and is hidden when the clipboard API is not available. It announces "Copied" in a `role="status"` region. The reference stays selectable text.
3. The page does not promise a reply, a repair or a date (REQ-028). It does not say the County will see the report. It says "Does not send your report to the County" through the official-channel box.
4. Reloading the page does not create a second report. If the draft is gone (the person navigates here later), redirect to Home.
5. Bot path (honeypot): same layout, but the reference is a random non-valid string. The text is identical.

States: Success is the only state. Error: if no confirmation is available, redirect to Home. Loading, empty, no-permission: not applicable.

---

## PUB-08 Look up a report

Stories: STORY-012, STORY-011 AC4. Route `/lookup`.

```
h1  Look up a report
form
  label  Reference number
  hint   Letters and numbers. Capitals, spaces and dashes do not matter.
  ____ (text, autocomplete="off", spellcheck off, 20 chars)
  [ Check status ]
{result region, below the form, receives focus after submit (h2)}
```

Result variants (each in a `Panel`, with the `StatusChip` always including text):

| Case | Content |
|---|---|
| Initial | Only the form |
| Awaiting review | h2 "Report K7QM-4TXP-9WDR". Chip "Awaiting review". Category, submitted date. Text: "A moderator has not reviewed this report yet. It is not public." No photos, email or exact location |
| Published | Chip with the public status label. Directly under the chip: the status disclaimer "Status describes follow-up by community moderators, not by the County. No response time or repair is promised." (report.disclaimer). Category, submitted date. "Status history": a list (date, status, public note). Link "View public report page". A closed report with the reason "official channel" reads "Closed: please use the official County channel (311)" |
| Rejected | Chip "Not published". "Reason: {reason in the selected language}". For reason "emergency": plus "If this is an emergency, call 911." For "duplicate": plus link to the original if published |
| Not found, malformed or deleted | Error alert (not a chip): "We could not find a report with this reference. Check it and try again." Nothing else |
| Rate limited | "Too many lookups. Please try again in a few minutes." |
| Retention-anonymised | Same as Published (status history stays), no photos mentioned |

States:

| State | Design |
|---|---|
| Loading | Button text "Checking..." and disabled (JavaScript only). No spinner-only feedback |
| Empty | Initial form. Empty field submitted: "Enter your reference number." |
| Error | Not found and rate-limit alerts. Focus goes to the alert. Field value kept |
| Success | The result panel |
| No-permission | Not applicable |

Mobile and desktop: one column, 640 px max. Lookup by `GET` with the reference in the query is allowed for the "Check your report's status" link. The page sets `Referrer-Policy: no-referrer` (architect note).

---

## PUB-09 Browse reports

Stories: STORY-014, 015 (SHOULD). Route `/reports`. Query parameters carry filters and page (STORY-015 AC4).

Mobile layout:

```
h1  Browse reported issues
p   Only reports that a moderator has approved. Locations are
    approximate (about 100 m).
p   Status describes follow-up by community moderators, not by the
    County. No response time or repair is promised.   (report.disclaimer)
details "Filters (2 active)"     <- native disclosure, closed by default
  fieldset Status:  (o) Open or being followed up  ( ) Resolved or closed
  fieldset Category: [x] Pothole ... (12 checkboxes)
  [ Apply filters ]  <Clear filters>
p#count   "37 reports"  (role="status" updates on filter)
Skip links: <Skip map, go to the list>
+------------------------------------------+
| MAP region (aria-label "Map of reports.  |
| The list below has the same reports.")   |
| markers (capped), (c) OpenStreetMap      |
+------------------------------------------+
ol  list (20 per page, newest first)
  li  <Pothole or road damage>  [Open]
      First 140 characters of the description...
      Submitted Dec 1, 2026
  ...
nav "Pages":  <Previous>  Page 2 of 4  <Next>
```

Behaviour:
1. The map shows markers for the reports that match the filters, newest first, up to a server-side cap (no clustering plugin, ui-spec DEC-13, UQ-05 resolved). When the cap applies, a text line above the map says "The map shows the {shown} newest of {total} reports. The list has all of them." The list shows 20 per page and is the complete view. Every report on the map is in the list pages (STORY-014 AC4). The disclaimer under the intro is always shown (ui-spec DEC-14).
2. A marker opens a popup: category, status chip text, short text, link "View report". Popup is keyboard reachable when the marker has focus. Because the list is the complete keyboard equivalent, markers are not in the tab order (decision DEC-03 in ui-spec), and the map container is still focusable for pan and zoom.
3. Status is always text (chip or popup text), never marker colour alone (REQ-106). Markers all use the same shape and colour.
4. Filters are a normal `GET` form. Apply reloads the page with the query string, so the address can be shared (AC4). The status filter has exactly two values from AC2, default "Open or being followed up".
5. Public data contain only the rounded location (AC3). The page never shows or fetches an exact location, email or staff data.
6. The map's tile attribution is visible.

States:

| State | Design |
|---|---|
| Loading | Map: "Loading map..." box. List is server-rendered, so it is never "loading". Marker data failing shows "The map could not be loaded. The list below has all reports." |
| Empty | No published reports: "No published reports yet." The map still shows the county. Filtered to nothing: "No reports match these filters." and a "Clear filters" link (AC3). Count line says "0 reports" |
| Error | Server error: PUB-13. Map error as above (non-blocking) |
| Success | The list, the map and the count |
| No-permission | Not applicable. Submitted and rejected reports never appear |

Desktop (from 1024 px): two columns: list and filters left (40%, scrolls), map right (60%, sticky, full height under the shell). From 768 to 1023 px: map on top (320 px high), list below. Filters are open by default from 768 px.

---

## PUB-10 Public report page

Stories: STORY-016, STORY-022 AC5, STORY-034 AC1/AC5. Route `/reports/{public-id}`.

```
<Back to all reports>
h1  Pothole or road damage              [Being followed up]
dl  Submitted     Dec 1, 2026
    Noticed on    Nov 30, 2026 (or hidden if none)
    Location      Corner of NW 7th St... (if given)
h2  Description
p   (moderated text, shown as written, any language)
h2  Approximate location
[small map, centred on the rounded point, one marker, no zoom needed, (c) OSM]
p   Approximate position, rounded to about 100 m: 25.762, -80.192
{h2 Photos
 figure img alt="Photo 1 of 2 for Pothole or road damage report"
 figure ... }
{if anonymised: p "Photos removed after the retention period."}
{if duplicate: p "Duplicate of <K7QM-4TXP-9WDR>" (link, with its current status)}
{if originals have duplicates: "1 duplicate report linked"}
h2  Status history
ol  Dec 3, 2026  Being followed up. Note: "..."
    Dec 2, 2026  Open
p   Status describes follow-up by community moderators, not by the
    County. No response time or repair is promised.   (report.disclaimer)
```

The same disclaimer paragraph also appears directly under the `h1` and chip, so it is read with the status. Wording is the PRD 7.3 text.

Behaviour: no internal notes, assignee, email, exact location or hidden photos (STORY-016 AC2). Photo `alt` text is generated from category and position ("Photo 1 of 2 for <category> report"), since moderators describe nothing. The reference number is not shown on this page (not needed; see ui-spec DEC-06).

States:

| State | Design |
|---|---|
| Loading | Server-rendered. Map shows "Loading map..." box, with the text position under it as the always-available equivalent |
| Empty | Sections with no data are omitted (no photos, no noticed-on date) |
| Error | Not available (submitted, rejected, missing): "This report is not available." plus a link to Browse. No further detail. Returns HTTP 404 |
| Success | As above |
| No-permission | Same as "not available". No distinction is revealed |

Mobile: stacked. Desktop: two columns from 768 px (text left, map and photos right).

---

## PUB-11 About

Stories: STORY-002, 018 AC2. Route `/about`.

Content blocks (all `h2`s in order): "What this is" (independent community tool, not a County service, does not forward reports, a prototype with fictional demo data); "In an emergency" (911 text, text-to-911); "County services" (OfficialChannelBox text, 311 hours text with "Last verified: {date}", city channels); "How reports are handled" (moderators review before publishing; photos are approved one by one; locations are shown rounded; nothing promises a response); "Languages" (English, Spanish, Haitian Creole planned); "Contact" (placeholder text "Contact details are not set in this prototype", flagged UQ-08).

States: static page. Error PUB-13. Last-verified dates come from settings (STORY-033). If a date is missing, show "Not yet verified" in warning text.

## PUB-12 Privacy

Stories: STORY-018 AC1, AC4. Route `/privacy`.

`h2` sections: "What we collect" (table: Item, Why, Who can see it), "What the public sees" (rounded location, moderated description, approved photos, status history), "What staff see" (exact location, photos, description, email if given), "Photos" (metadata removed, hidden until approved), "How long we keep it" ({N} months, from the setting. After that email, photos and exact location are deleted. Rejected and unreviewed reports are deleted), "Email" (updates only, unsubscribe link in each email), "This is a prototype" (not for real personal data), "Your choices" (do not enter personal details; unsubscribe). Table with `<caption>`, header cells scoped. The retention number is dynamic (AC4). States: static, error PUB-13.

## PUB-13 Error and not-found pages

404: "Page not found." 500: "Something went wrong on our side." Both include the shell (so the 911 banner is present), a link to Home, and no stack trace or internal detail (REQ-115). Maintenance or offline: not designed (local prototype).

---

# Staff screens

Staff UI is simpler: English only, plain tables and forms, same tokens and accessibility rules. Shell: compact emergency line (one row "Emergency? Call 911" link), independence notice, staff nav (UX-001 section 2.2), main, a footer with only Sign out and the required demo label "Prototype with fictional demo data" (REQ-029, ui-spec DEC-12). Every staff screen below inherits that footer, including the 403, confirm and error pages.

## STF-01 Staff sign in

Stories: STORY-019 AC1 to AC7. Route `/staff/sign-in`. This page is reachable from the internet, so it uses the **full public shell** (emergency banner, independence notice).

```
h1  Staff sign in
{Alert: Email or password is incorrect.}
{Alert: Too many attempts. Try again later.}  (lockout, no countdown needed)
{Info: You were signed out because you were inactive. Sign in to continue.}
label Email      ____ (type email, autocomplete="username")
label Password   ____ (type password, autocomplete="current-password")
      [x] Show password   (JavaScript enhancement)
[ Sign in ]
```

States: Loading ("Signing in..." button, disabled, JavaScript only). Empty: initial. Error: same message for wrong password, unknown email and deactivated account (AC2, AC7). Lockout message separate (AC3). Success: redirect to the page the person came from, or Queue. No-permission: a signed-in user visiting the page is redirected to Queue. Paste into the password field is allowed (3.3.8).

## STF-02 Queue

Stories: STORY-020, 039 (COULD). Route `/staff/queue`.

```
h1  Queue  (14 waiting)
{COULD: counts row: Awaiting review 14 | Open 22 | Being followed up 9 |
        Resolved 17 | Closed 8 | Not published 5.  Oldest waiting: 6 days}
{SHOULD: view switch: <All waiting> <Assigned to me>}
table (caption "Reports waiting for review, oldest first")
  Reference | Category | Submitted | Age | Photos | Assigned to
  K7QM-...  | Pothole  | Dec 1, 3:12 PM | 5 days | 2 | Luis
  (reference is the link to STF-03)
```

States: Loading n/a. Empty: "No reports waiting for review." Error: PUB-13 style error page for staff. Success: after approve or reject, the queue shows a success message with the new count (AC3). Concurrency messages are on STF-03. No-permission: no session sends to STF-01 (AC6). Narrow screens: the table sits in a scrollable region (`role="region"`, `tabindex="0"`, `aria-label`), which meets reflow for two-dimensional data tables.

## STF-03 Staff report detail and actions

Stories: STORY-021, 022, 023, 024, 025; SHOULD 026, 027, 028, 030. Route `/staff/reports/{id}`.

Desktop (from 1024 px): two columns, main content left (about 65%), "Actions" panel right (sticky). Mobile: single column, in this order: summary, alerts, content, photos, actions, history.

```
<Back to queue>
h1  Report K7QM-4TXP-9WDR       [Awaiting review]  Assigned: Unassigned
{FlashMessage: success or error, e.g. "This report was already reviewed
  by Luis at Dec 5, 2026, 3:20 PM."}
{AlertInline: "Needs a map point before it can be published."}
-- On this page: <Report> <Photos> <Actions> <History> --

h2  Report
dl  Category      Pothole or road damage   [Change category v] [Save]
    Submitted     Dec 1, 2026, 3:12 PM ET (Reporter)
    Noticed on    Nov 30, 2026
    Email         Provided (m***@example.org)    (never in full)
    Language      Spanish
h3  Description  (as written)   <Edit description>
    form: textarea (2000), warning "The old text is not kept."  [Save]
h3  Exact location
    Map (staff, exact point, OSM)  + text "Point: 25.76170, -80.19180"
    "Location description: ..."   <Edit description>
    [Place point here] [Use map centre]   [Save location]
    {error: This location is outside Miami-Dade County...}

h2  Photos (2)
 figure img (full size, max 100%) alt "Photo 1 of 2 uploaded for this report"
   [Not decided]    [ Approve photo ]  [ Hide photo ]
 ...  (0 photos: "No photos." and no decision asked)

h2  Actions
 {Status SUBMITTED}
  [ Approve and publish ]    (primary)
  fieldset legend "Reject this report"
    (o) Spam or advertising ... 7 reasons (BR-04)
    label "Reference of the original (only for Duplicate)" ____
    label "Public note (optional, up to 500)" ____
    [ Reject report ]  (danger)
 {Status APPROVED or IN_PROGRESS}
  fieldset legend "Change status"
    only allowed targets as radios: Being followed up / Resolved / Closed
    {if Closed: closure reason radios (BR-05) + reference for Duplicate}
    label "Public note (optional, up to 500)" ____  "0 of 500"
    hint "Do not include personal details or promise dates."
    [ Save status ]
 {Status RESOLVED or CLOSED}  [ Reopen ]  needs public note
 {Status REJECTED}            [ Reverse rejection ] needs internal note
 {SHOULD} Assign to: [select staff / Unassigned] [Save]
 {SHOULD} Internal notes: textarea + [Add note] + list (newest first)

h2  History
ol  Dec 1, 3:12 PM  Reporter     Submitted by reporter
    Dec 2, 9:40 AM  Luis         Category changed: Other -> Pothole...
    ... (no edit or delete controls)
```

Behaviour:
1. Each action is its own small `<form>` with its own submit button and CSRF token. No modals. Errors return to this page with an ErrorSummary and the form values kept.
2. "Approve and publish" is refused with the messages from the ACs: "Set a map point before publishing." and "Approve or hide every photo before publishing." The inline alert at the top says what is missing before the person presses.
3. Photo decisions apply immediately and show the state chip text "Approved" or "Hidden" with date. For a published report, hiding takes effect at once and is recorded (STORY-022 AC3). A decision can be changed again.
4. Status panel offers only transitions allowed by the lifecycle. A forged request is refused with "This status change is not allowed." (STORY-024 AC6).
5. Reject without a reason: "Choose a reason." For "Duplicate": the reference is required.
6. Redaction: the description form warns "The old text is not kept. Only 'Description redacted by {name}' is recorded."
7. Email is displayed only masked (STORY-009 AC4). No control reveals it.
8. Dates are America/New_York with "ET".

States:

| State | Design |
|---|---|
| Loading | Server-rendered. Staff map shows "Loading map..." |
| Empty | No photos: "No photos." No history beyond submission: the submission entry only. No internal notes: "No internal notes." |
| Error | Per-form errors (validation) and top FlashMessage for conflicts (already reviewed) or "not allowed" |
| Success | FlashMessage "Report published." and similar, `role="status"` |
| No-permission | Report not found or no session: STF-01 or "Report not found." Moderator opening admin pages: see STF-05 |

## STF-04 All reports (SHOULD)

Story: STORY-029. Route `/staff/reports`.

```
h1  All reports
form (GET) fieldset "Filters": Search [____] Status [select] Category [select]
        Assignee [select] Submitted from [date] to [date]  [Apply] <Clear filters>
table (caption "All reports, newest first, 25 per page")
  Reference | Category | Status | Submitted | Assigned to
nav pagination
```

States: Empty (no matches): "No reports match." with a "Clear filters" link. Loading n/a. Error as STF-02.

## STF-05 Staff accounts (admin only)

Stories: STORY-031. Route `/staff/accounts`.

```
h1  Staff accounts
table (caption "Staff accounts")  Name | Email | Role | Status | Actions
  Grace | grace@example.org | Administrator | Active | [Edit] [Deactivate]
[ Add staff account ]  ->  form on the same page or /staff/accounts/new
form Add or edit:
  Name ____  Email ____  Role (o) Moderator (o) Administrator
  Initial password ____ hint "At least 12 characters. Common passwords are not accepted."  [x] Show password
  [ Save account ]  <Cancel>
```

Errors: "That email is already used by another account." / "Choose a password with at least 12 characters." / "That password is too common. Choose another." / "There must be at least one active administrator." (own deactivation or demotion as the last admin). Deactivation shows a confirmation page: "Deactivate {name}? They will no longer be able to sign in. Their past actions stay on record." [Deactivate] <Cancel>. Moderator access (nav hidden, direct URL): page "You do not have access to this page." (HTTP 403) with a link to the Queue. Empty: not possible (the signed-in admin exists). Success: "Account created." / "Account deactivated."

## STF-06 Change my password

Story: STORY-031 AC6. Route `/staff/password`. Fields: Current password, New password, Confirm new password (copy allowed), "Show passwords", [Change password]. Errors: "Current password is incorrect." / password rules as above. Success: "Your password was changed."

## STF-07 Categories (SHOULD, admin only)

Story: STORY-032. Route `/staff/categories`.

```
h1  Categories
table  Name (EN) | Name (ES) | Reports | Status | Actions [Edit] [Deactivate or Activate]
[ Add category ]
form  Name (English) ____  Name (Spanish) ____ (required, both)
      Description (EN) ____ Description (ES) ____
      Emergency hint (EN) ____ (optional) Emergency hint (ES) ____ (optional)
      hint "A hint says when to call 911. Do not name an emergency as a category."
      [ Save category ]
```

Errors: "Enter a name in English and in Spanish." / "A category with this name already exists." / "At least one category must stay active." Moderator: "You do not have access to this page."

## STF-08 Settings and retention (admin only)

Stories: STORY-033 (SHOULD), STORY-034 AC4 (MUST for the manual run). Route `/staff/settings`.

```
h1  Settings
h2  Safety and official-channel texts   (SHOULD)
    for each of: Emergency banner, Official-channel text, 311 hours text:
      English ____ (textarea)   Spanish ____ (textarea)   Last verified [date]
    hint under banner: "Must keep the 911 instruction. Check with a second person."
    [ Save texts ]
h2  Data retention
    Retention period (months, 1 to 12) [ 12 ]   [ Save ]  (SHOULD)
    [ Run retention now ]   (MUST)
    {result: "Retention run finished: 3 reports anonymised, 2 reports deleted."}
```

Errors: "This text is required." / "Enter a number of months from 1 to 12." The "Run retention now" button goes through a confirmation page: "Run the retention job now? Personal data older than {N} months will be deleted. This cannot be undone." [Run retention] <Cancel>. States: success shows the result in a `role="status"` region. Loading: "Running..." Error: "The retention run failed. Nothing was changed." (job must be safe to repeat, STORY-034 AC5).

---

## Responsive summary

| Width | Behaviour |
|---|---|
| 320 px (baseline) | Single column, 16 px side padding, no horizontal scroll (except labelled data tables), banner sticky with 3 text lines |
| 480 px | Banner text fits on 2 lines. Buttons can be inline in pairs |
| 768 px | Header in one row. Browse: map above list. Home: two columns |
| 1024 px | Browse: side by side. Staff detail: two columns with sticky actions |
| 1280 px and larger | Content max width 960 px (public), 1200 px (staff). No extra layout |
