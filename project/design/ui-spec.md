---
id: UISPEC-001
title: UI specification - tokens, components, states, copy (EN/ES), accessibility
status: IN_REVIEW
owner: ux-ui-designer
updated: 2026-12-06
links: [UX-001, WIRE-001, PRD-001, STORIES-001, NFR-001, PROC-001, RES-001]
---
# UI specification

This file is what the developer builds from. It is stack-neutral: it describes plain HTML, CSS custom properties and small progressive enhancements. The architect picks the actual stack (step 3). Developers use tokens, never raw values.

## 1. Design decisions and constraints

| Id | Decision | Reason |
|---|---|---|
| DEC-01 | Server-rendered pages with real links and forms. JavaScript only enhances (map, geolocation, thumbnails and progress, copy button, counters, session warning) | Robustness on low-end phones and for assistive technology, simple stack, REQ-155 |
| DEC-02 | The category and the location share one step ("What and where") | STORY-010 AC6 needs at most 5 screens. Home is not counted (UQ-01 resolved, PRD section 10). See UQ-11 |
| DEC-03 | On the Browse map, markers are not in the tab order. The list is the complete keyboard and screen-reader equivalent. The map container is focusable for pan and zoom | Avoids dozens of tab stops. WCAG 2.1.1 is met through the equivalent list |
| DEC-04 | No modal dialogs, except one: the staff session-timeout warning. Confirmations are separate pages | Simplicity, fewer focus-management risks |
| DEC-05 | The emergency check answers are three submit buttons of equal weight, not radios plus Continue | One tap, works without JavaScript, no nudging |
| DEC-06 | The public report page does not show the reference number | Not needed there. Keeps the lookup flow as the only place references are used |
| DEC-07 | The 911 banner is sticky at all widths (non-sticky in short landscape viewports, where the footer repeats it) | STORY-001 AC2 |
| DEC-08 | Skip link is the second focusable item, after the "Call 911" link | STORY-001 AC1 needs the emergency text first in reading order |
| DEC-09 | No dark mode, no custom web fonts, no icon fonts, no third-party CSS or scripts except Leaflet and OSM tiles | $0, privacy, performance. Inline SVG for the few icons |
| DEC-10 | Staff UI is English only and uses the same components and tokens | AS-09 |
| DEC-11 | Working product name "Neighborhood Reports" / "Reportes del Vecindario", text wordmark only | UQ-02. No logo and no County asset (STORY-002 AC2) |
| DEC-12 | The demo label (`footer.demo`) is REQUIRED in the footer of every public and staff page, including error pages, while the seeded demo dataset is in use. It is removed only by turning the demo flag off (the same setting that stops seeding) | REQ-029, PRD 7.3, UQ-09 resolved |
| DEC-13 | The Browse map uses plain Leaflet markers with no clustering plugin. The server caps the number of markers and the list stays the complete view. The map says when it is capped | UQ-05 resolved (PM decision): no new dependency (M3), $0 |
| DEC-14 | The status disclaimer (`report.disclaimer`) is shown on Browse, the public report page and Lookup (published result), wherever "Open" or "Being followed up" can appear, and is repeated in status emails | REQ-028, AS-10, PRD 7.3, UQ-04 resolved |

## 2. Design tokens

Token names are CSS custom properties. Contrast ratios were computed with the WCAG 2.2 relative-luminance formula (normal text needs 4.5:1, large text 3:1, UI components and focus indicators 3:1). Values are rounded down to one decimal.

### 2.1 Colour roles

| Token | Hex | Use |
|---|---|---|
| `--color-bg` | #FFFFFF | Page background |
| `--color-surface` | #F3F4F6 | Notice strip, panels, table header, zebra |
| `--color-text` | #1F2937 | Body text, headings |
| `--color-text-muted` | #4B5563 | Hints, captions, counters, metadata |
| `--color-link` and `--color-primary` | #1E40AF | Links, primary button background, focus ring, selected state |
| `--color-primary-hover` | #1E3A8A | Hover and pressed primary |
| `--color-link-visited` | #5B21B6 | Visited links in text |
| `--color-on-primary` | #FFFFFF | Text on primary and on danger |
| `--color-border-control` | #6B7280 | Input, radio, checkbox and select borders (3:1 needed) |
| `--color-border-subtle` | #D1D5DB | Dividers that carry no meaning |
| `--color-danger` | #991B1B | Emergency banner, 911 button, destructive buttons |
| `--color-danger-text` | #B91C1C | Error text and error borders |
| `--color-danger-bg` | #FEF2F2 | Error message background |
| `--color-success-text` | #166534 | Success text |
| `--color-success-bg` | #F0FDF4 | Success background |
| `--color-warning-text` | #78350F | Warning and emergency-hint text |
| `--color-warning-bg` | #FFFBEB | Warning and emergency-hint background |
| `--color-warning-border` | #B45309 | Warning border |
| `--color-info-bg` | #EFF6FF | Info background |
| `--color-neutral-chip` | #374151 | Neutral chip text and border |
| `--color-neutral-chip-bg` | #E5E7EB | Closed chip background |
| `--color-focus` | #1E40AF | Focus ring on light surfaces |
| `--color-focus-on-dark` | #FFFFFF | Focus ring on the danger band |

### 2.2 Contrast table (every pairing that is used)

| Foreground | Background | Ratio | Needed | Result | Used for |
|---|---|---|---|---|---|
| #1F2937 | #FFFFFF | 14.6:1 | 4.5 | Pass | Body text |
| #1F2937 | #F3F4F6 | 13.3:1 | 4.5 | Pass | Text on surface |
| #4B5563 | #FFFFFF | 7.5:1 | 4.5 | Pass | Muted text |
| #4B5563 | #F3F4F6 | 6.8:1 | 4.5 | Pass | Muted text on surface |
| #1E40AF | #FFFFFF | 8.7:1 | 4.5 | Pass | Links, secondary button text |
| #1E40AF | #F3F4F6 | 7.9:1 | 4.5 | Pass | Links on surface |
| #FFFFFF | #1E40AF | 8.7:1 | 4.5 | Pass | Primary button |
| #FFFFFF | #1E3A8A | 10.3:1 | 4.5 | Pass | Primary hover |
| #5B21B6 | #FFFFFF | 8.9:1 | 4.5 | Pass | Visited links |
| #FFFFFF | #991B1B | 8.3:1 | 4.5 | Pass | Emergency banner, danger button |
| #991B1B | #FFFFFF | 8.3:1 | 4.5 | Pass | "Call 911" button in the banner (white button, red text) |
| #B91C1C | #FFFFFF | 6.4:1 | 4.5 | Pass | Error text |
| #B91C1C | #FEF2F2 | 5.9:1 | 4.5 | Pass | Error text on error background |
| #166534 | #FFFFFF | 7.1:1 | 4.5 | Pass | Success text |
| #166534 | #F0FDF4 | 6.8:1 | 4.5 | Pass | Success chip and message |
| #78350F | #FFFBEB | 8.7:1 | 4.5 | Pass | Warning and 911 hint text |
| #1E40AF | #EFF6FF | 8.0:1 | 4.5 | Pass | Info and "Open" chip |
| #374151 | #E5E7EB | 8.3:1 | 4.5 | Pass | "Closed" chip |
| #374151 | #F3F4F6 | 9.4:1 | 4.5 | Pass | "Awaiting review" chip |
| #6B7280 | #FFFFFF | 4.8:1 | 4.5 | Pass | Placeholder text (never a label) |
| #6B7280 | #FFFFFF | 4.8:1 | 3.0 | Pass | Control borders (non-text) |
| #6B7280 | #F3F4F6 | 4.3:1 | 3.0 | Pass | Control borders on surface |
| #B45309 | #FFFFFF | 5.0:1 | 3.0 | Pass | Hint block border |
| #1E40AF | #FFFFFF | 8.7:1 | 3.0 | Pass | Focus ring on white |
| #1E40AF | #F3F4F6 | 7.9:1 | 3.0 | Pass | Focus ring on surface |
| #FFFFFF | #991B1B | 8.3:1 | 3.0 | Pass | Focus ring inside the emergency band |
| #6B7280 | #E5E7EB | 3.9:1 | none | Exempt | Disabled controls (exempt from 1.4.3). Still readable |

Rules:
1. Meaning is never carried by colour alone. Every status chip has text and a shape or icon. Errors have text and an icon. Required fields say "(required)" or "(optional)" in text. Map markers carry no meaning in their colour.
2. Anything not in the table must be checked with a contrast tool before use. Add it here.
3. Windows forced-colours mode: do not rely on background colours for state. Borders use `currentColor` or system colours, and focus uses `outline`.
4. Map markers: a #1E40AF fill with a 2 px white ring and a 1.5 px #111827 outer ring. One of the two rings contrasts at 3:1 or more with any tile colour.

### 2.3 Typography

| Token | Value |
|---|---|
| `--font-family` | `system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif` (no web fonts) |
| `--font-family-mono` | `ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace` (reference number) |
| `--text-sm` | 0.875rem (14 px): hints, counters, metadata. Nothing smaller |
| `--text-base` | 1rem (16 px): body, form controls (16 px prevents iOS zoom on focus) |
| `--text-md` | 1.125rem: lead text, buttons |
| `--text-lg` | 1.25rem: h3 |
| `--text-xl` | 1.5rem: h2, and h1 below 768 px |
| `--text-2xl` | 1.875rem: h1 from 768 px |
| `--text-ref` | 1.75rem mono: reference number |
| Weights | 400 text, 600 labels and buttons, 700 headings |
| Line height | 1.5 body, 1.25 headings. Paragraph max width 70 characters |

Sizes are in `rem` so that browser text-size settings and 200% zoom work. Letter and word spacing must not break when overridden (1.4.12). Spanish runs about 20 to 30% longer than English: no fixed-width buttons, labels wrap, no truncation of labels.

### 2.4 Spacing, shape, elevation, layout

| Token | Value |
|---|---|
| `--space-1` to `--space-8` | 4, 8, 12, 16, 24, 32, 48, 64 px |
| `--radius-sm`, `--radius-md`, `--radius-pill` | 4, 8, 999 px |
| `--shadow-sm` | `0 1px 2px rgba(17,24,39,.12)` (cards only) |
| `--border-width` | 1px normal, 2px for controls and focus-related borders |
| `--target-min` | 44 px height and width for all buttons, radios, checkboxes, links in navigation (WCAG 2.5.8 needs 24 px, we exceed it) |
| `--focus-ring` | `outline: 3px solid var(--color-focus); outline-offset: 2px;` plus a 2 px white inner offset gap. In the emergency band use `--color-focus-on-dark` |
| Breakpoints | `--bp-sm` 30em (480 px), `--bp-md` 48em (768 px), `--bp-lg` 64em (1024 px), `--bp-xl` 80em (1280 px). Mobile-first `min-width` queries |
| Layout widths | Forms and reading 640 px, public content 960 px, staff 1200 px. Side padding 16 px (24 px from 768 px) |
| Z-index | banner 1000, map controls 400, dialog 1100 |
| Motion | Only a 150 ms colour transition. Under `prefers-reduced-motion: reduce` there are no transitions, no map fly-to or animated zoom, no animated spinner (use the text "Please wait...") |

Sticky banner: set `scroll-padding-top` on `html` to the banner height plus 8 px, so focused elements and in-page anchors are never hidden behind it (2.4.11).

## 3. Components

Each component lists: anatomy, states, and accessibility behaviour. All components have focus, hover, active and disabled states unless noted. "Disabled" is used sparingly: prefer `aria-disabled="true"` with a message when the reason matters.

### 3.1 EmergencyBanner (shell)

| Item | Spec |
|---|---|
| Element | `<div role="region" aria-label="Emergency information">`, first element in `<body>`. `lang` follows the page |
| Content | Line 1 bold: "Emergency, or a crime or fire in progress? Call 911." Line 2: "If you cannot speak safely, you can text 911. This app is not monitored for emergencies." A link `<a href="tel:911">` styled as a button labelled "Call 911" |
| Style | `--color-danger` background, white text, "Call 911" button white background with `--color-danger` text, 44 px high. Text 14 px minimum on mobile |
| Behaviour | Sticky. No close or collapse control. No animation. Same markup in every language. Text comes from settings (STORY-033), with a built-in fallback so the page never renders without it |
| States | Default, link focus (white ring), link hover (light grey #F3F4F6 button background). No loading or error state: if settings fail, the fallback text is used |
| A11y | Not `role="alert"` (it must not interrupt). The link text is "Call 911", it is real text. No icon-only content |

### 3.2 SkipLink

Visually hidden until focused, then shown top-left with the primary style. Text "Skip to main content" / "Saltar al contenido principal". Target `<main id="main" tabindex="-1">`.

### 3.3 SiteHeader, LanguageSwitch, IndependenceNotice, SiteFooter

| Component | Spec |
|---|---|
| SiteHeader | `<header>` with the wordmark link, `<nav aria-label="Main">` (Report an issue, Look up a report, Browse reports) and the LanguageSwitch. Current page link has `aria-current="page"` and a visible underline |
| LanguageSwitch | `<nav aria-label="Language">` with two controls: "English" and "Español". The current one has `aria-current="true"` and is bold. Each has `lang` set to its own language so screen readers pronounce it correctly. Targets 44 px. On form pages the controls are submit buttons that carry the field values |
| IndependenceNotice | `<p>` in a `--color-surface` strip: "Independent community tool - not an official Miami-Dade County service." followed by the link "About". 14 px minimum, never hidden |
| SiteFooter | Links About, Privacy, Look up a report, then the 911 line and the independence line repeated as plain text, then the DemoLabel (below) |
| DemoLabel | REQUIRED (DEC-12, REQ-029). `<p class="demo-label">` as the last item inside `<footer>` (`contentinfo`) of every public page and every staff page, including 404, 500, sign in and confirm pages. Text `footer.demo`, in the page language (staff: English). 14 px minimum, `--color-text` on `--color-surface` (13.3:1), 1 px dashed `--color-border-control` top border, centred, plain text, no link, no dismiss control, not hidden at any width, wraps at 320 px. Rendered by the shared layout so no page can omit it. Shown while the demo flag is on, not conditional on any one page. Not `role="status"` (static text) |

### 3.4 Button

| Variant | Use | Style |
|---|---|---|
| Primary | One per screen: Report an issue, Continue, Submit report | `--color-primary` fill, white text, 44 px high, `--radius-md`, 600 weight |
| Secondary | Look up, Browse, Back as button | White fill, 2 px `--color-primary` border and text |
| Danger | Reject report, Call 911 on PUB-03, Deactivate, Run retention | `--color-danger` fill, white text |
| Link-style | Cancel, Change, Clear filters | Underlined link in text colour of links |

States: default, hover (darker), focus (ring), active, busy ("Sending..." text replaces the label, button gets `aria-disabled="true"`, not removed from the tab order), disabled (only when no action is possible, with the reason in text nearby). Full width below 480 px. Buttons wrap their text. Buttons are verbs: "Continue", "Submit report", "Save status", "Approve and publish".

### 3.5 Form field (TextField, TextArea, DateField, Select)

| Item | Spec |
|---|---|
| Anatomy | Visible `<label>` above the control. Optional hint (`--text-sm`, muted) linked with `aria-describedby`. Control. Error message below, linked with `aria-describedby` (after the hint) and `aria-invalid="true"`. The label says "(optional)" for optional fields, required fields are the default and the group states "All fields are required unless marked optional" |
| Control | Border 2 px `--color-border-control`, height 44 px (textarea min 120 px), 16 px text, `--radius-md`. Error: border `--color-danger-text` plus an icon and the text message. Never colour alone |
| Counter | Text "0 of 2000 characters" below the field. Visual updates as typing. Screen-reader announcements only at 90% and at the limit, via a separate `role="status"` region. `maxlength` enforces the limit (STORY-007 AC3, STORY-006 AC3, STORY-024 AC5) |
| Autocomplete | Email: `autocomplete="email"`. Staff sign in: `username`, `current-password`, `new-password`. Never `autocomplete="off"` on the staff fields (3.3.8). Paste is always allowed |
| States | Default, focus, filled, error, disabled, read-only |
| Error text | Says what is wrong and how to fix it (section 6). Not "Invalid input" |

### 3.6 RadioGroup and CategoryChoice

`<fieldset>` with a `<legend>`. Each radio is a 44 px minimum row, whole row clickable, name in 600 weight and the description in muted text below, both inside the `<label>`. The emergency hint is a separate element with an id referenced by `aria-describedby`. The hint of the checked radio is shown as a HintBlock (below). Arrow keys move between the radios (native). Error for the group is in the fieldset, referenced by `aria-describedby` on the fieldset.

### 3.7 HintBlock (emergency hint)

Bordered block (1 px `--color-warning-border`, 4 px left border), `--color-warning-bg`, `--color-warning-text`, warning icon (SVG, `aria-hidden`) plus the hint text. Appears directly under the selected category (CSS `:checked ~ .hint`). Text is calm and conditional, starts with "If ...". It is never `role="alert"`.

### 3.8 ErrorSummary

First element inside `<main>` when a form has errors: `<div role="alert" tabindex="-1">` (focused on page load via the `autofocus` behaviour or a few lines of JavaScript; without JavaScript it is simply the first content). Heading "There is a problem" / "Hay un problema", a list of links, each to the field with the error and with the same text as the inline error. The `<title>` starts with "Error: ". The summary is never the only error indication: each field also has an inline message.

### 3.9 Alert (FlashMessage)

Variants: error (`--color-danger-bg`, icon, "Error:" visually hidden prefix), success, warning, info. Success and info use `role="status"`. Error uses `role="alert"` only for messages that appear without a page load (for example geolocation failure, copy failure). Messages that arrive with a page load are plain content at the top of `main` (and focused if it is the ErrorSummary). Messages do not auto-dismiss and have no close button.

### 3.10 StatusChip

Inline element with a 1 px border in the text colour, `--radius-pill`, 14 px text, an inline SVG icon (`aria-hidden`) and the status text. The text is always present.

| Status | EN label | ES label | Colours | Icon |
|---|---|---|---|---|
| SUBMITTED | Awaiting review | En espera de revisión | #374151 on #F3F4F6, dashed border | clock |
| APPROVED | Open | Abierto | #1E40AF on #EFF6FF | circle outline |
| IN_PROGRESS | Being followed up | En seguimiento | #78350F on #FFFBEB | arrows (loop) |
| RESOLVED | Resolved | Resuelto | #166534 on #F0FDF4 | check |
| CLOSED | Closed | Cerrado | #374151 on #E5E7EB | square (stop) |
| REJECTED | Not published | No publicado | #B91C1C on #FEF2F2 | slash |

Staff pages show the same labels plus the internal name in brackets where it differs (for example "Open (APPROVED)").

### 3.11 LocationPicker (map + typed alternative)

| Part | Spec |
|---|---|
| Library | Leaflet with OpenStreetMap tiles (the PM's direction). The tile URL is configurable (REQ-153). Attribution "© OpenStreetMap contributors" visible in the map's own attribution control, never hidden, 14 px minimum |
| Container | A focusable `<div tabindex="0">` with `role="group"` (do not use `role="application"`) and `aria-label="Map. Use the arrow keys to move the map and plus and minus to zoom. Then choose Place point here."` and `aria-describedby` for the key help. No keyboard trap: Tab leaves the map |
| Controls | Buttons outside the map frame, above it: "Use my location", "Place point here" (puts the point at the centre). Leaflet zoom buttons enlarged to 44 px. A fixed crosshair at the centre makes the placement target clear |
| Point | One marker. Tap or click moves it. Drag of the marker is allowed but never required (WCAG 2.5.7). The marker has `alt` text off (decorative) and the state is stated in the status line |
| Status line | `<p role="status">`: "No point set yet." / "Point set on the map." / "Point set from your device location." plus the link "Remove point" |
| Service area | Server validates. Message in section 6. A simplified polygon check in JavaScript is optional |
| States | Loading ("Loading map..." box), ready, point set, geolocation busy ("Finding your location..."), geolocation error, tile error ("The map could not load. Describe the location in words instead."), outside area, no JavaScript (map region absent, typed field open) |
| Alternative | Typed location field is always reachable: the skip link "Skip the map and describe the location in words", and the `<details>` is open when there is no JavaScript, the map failed, or the field has an error |
| Reduced motion | `zoomAnimation: false`, `markerZoomAnimation: false`, `fadeAnimation: false` when `prefers-reduced-motion` |

### 3.12 PhotoInput and PhotoThumb

PhotoInput: native file inputs (`accept="image/jpeg,image/png,image/webp"`), label "Add a photo". Up to 3 inputs without JavaScript, or one input with `multiple` plus a counter "1 of 3 photos added" with JavaScript. PhotoThumb: image 96 x 96 px (object-fit cover), `alt="Preview of {file name}"`, file name as text, and a button "Remove photo {n}: {file name}". Upload progress: text "Uploading photo 2 of 3: 45%" plus `<progress>` with a label. Per-file errors appear next to the input, use the file name, and do not clear the other files (STORY-008 AC3).

### 3.13 ReferenceDisplay

Mono text at `--text-ref`, in a bordered box (`--color-surface` background), above it the visible label "Your reference number". A "Copy reference number" button (JavaScript) whose label changes to "Copied" for 3 seconds and announces through a `role="status"` region. Text is selectable (`user-select: all` is optional, not required).

### 3.14 OfficialChannelBox

Bordered `--color-info-bg` box with heading "Who receives your report?". Text from settings: independence, no forwarding, 311 and 305-468-5900, miamidade.gov/311, city channels. On About, add the hours text and "Last verified: {date}". External links open in the same tab, with the visible text of the address.

### 3.15 ReportCard and ReportList (Browse)

`<ol>` of `<li>`. Each item: category as link (`h2` or `h3` depending on page), StatusChip, 140-character excerpt (cut on a word boundary, "..." if longer), "Submitted {date}". Whole card is not a link, only the title is (so links read well). 20 per page. A pagination `<nav aria-label="Pages">` with "Previous", "Page 2 of 4", "Next". Links have 44 px targets.

### 3.16 FilterPanel (Browse, SHOULD)

`<details>` titled "Filters" (with the active count in text). Inside a `GET` form: status radio pair, category checkboxes, "Apply filters", "Clear filters". Opened by default from 768 px. The result count line is `role="status"`.

### 3.17 DataTable (staff, All reports, Accounts, Categories)

Real `<table>` with `<caption>`, `<th scope="col">`. Wrapped in a scroll region (`role="region" aria-label="{caption}" tabindex="0"`) so it reflows by scrolling inside the region only. Row action link has a unique accessible name ("Open report K7QM-4TXP-9WDR"). Sort controls are not part of the MVP.

### 3.18 StaffActionForm and ConfirmPage

Each staff action is a separate `<form>` with its own heading (`h3`), fields, a submit button that says exactly what it does, and a CSRF token. Destructive or hard-to-undo actions (Deactivate account, Run retention) go through a ConfirmPage: heading with the question, one sentence of consequence, a danger button and a "Cancel" link. Photo Approve and Hide and status changes do not need a confirm because they are reversible and recorded.

### 3.19 HistoryList

`<ol>` in chronological order (oldest first). Each entry: date and time (America/New_York, "ET"), actor ("Reporter", "System" or a staff name), and the change text. No edit or delete controls exist. Redaction entries read "Description redacted by {name}", with no old text.

### 3.20 SessionWarning (staff, JavaScript)

The only modal. `<dialog>` opened with `showModal()` 2 minutes before the 30-minute idle expiry. Heading "Your session is about to end". Text "You will be signed out in 2 minutes because you have been inactive." Buttons "Stay signed in" (primary, focused) and "Sign out". Escape = "Stay signed in". Focus returns to the previous element. The countdown is not read out every second.

### 3.21 Progress label (report flow)

Text "Step 2 of 4: What and where" above the `h1`, plus the same in the `<title>`. Not a visual-only bar. The confirmation page has no step number.

## 4. Progressive enhancement baseline

| Feature | Works without JavaScript | Enhancement |
|---|---|---|
| Emergency check, all report steps, review, submit | Yes (forms and redirects) | Disable the button after press, "Sending..." text |
| Location | Yes, via the typed description (the map is absent) | Map, geolocation, Place point here |
| Photos | Yes: up to 3 file inputs, upload on Continue | Thumbnails, one multi-file input, progress |
| Counters | `maxlength` still limits input, counter text is server-rendered once | Live counter |
| Language switch | Yes (form button) | none |
| Lookup, Browse, filters, pagination, public page | Yes. The Browse map is absent and the list is complete | Map and markers |
| Copy reference | Text can be selected | Copy button |
| Staff actions | Yes | Show password toggle, session warning |

## 5. Pages: titles, headings, landmarks

| Rule | Detail |
|---|---|
| `<title>` | "{Page or step}: {site name}", unique per page. Errors: "Error: {title}" |
| Headings | Exactly one `h1`. No skipped levels. Visual size is independent of level (use classes) |
| Landmarks | `region` (emergency), `banner` (header), `navigation` (labelled), `main`, `contentinfo` |
| `lang` | `<html lang="en">` or `"es"`. Foreign phrases in the other language carry their own `lang` |
| Dates and times | EN: "Dec 6, 2026, 3:45 PM ET". ES: "6 dic 2026, 15:45 ET". Use `<time datetime>` |
| Numbers | EN "1,000". ES "1.000" (decimal comma). Coordinates always with a dot as in the text equivalent |

## 6. Microcopy

English is the source. Spanish is a draft by the design team and must be reviewed by a native speaker before any demo outside the team (REQ-141, AS-13, UQ-03). Safety-critical strings (marked **S**) must be reviewed first. The Haitian Creole file comes later (REQ-143). Staff strings are English only. `{x}` is a placeholder. Strings must not state or imply a response time, a repair, or that the County receives the report (REQ-028).

### 6.1 Shell, home and safety (all public pages)

| Key | EN | ES | |
|---|---|---|---|
| shell.emergency.line1 | Emergency, or a crime or fire in progress? Call 911. | ¿Emergencia, o un delito o incendio en curso? Llame al 911. | **S** |
| shell.emergency.line2 | If you cannot speak safely, you can text 911. This app is not monitored for emergencies. | Si no puede hablar con seguridad, puede enviar un mensaje de texto al 911. Esta aplicación no se monitorea para emergencias. | **S** |
| shell.emergency.button | Call 911 | Llamar al 911 | **S** |
| shell.emergency.label | Emergency information | Información de emergencia | **S** |
| shell.independence | Independent community tool - not an official Miami-Dade County service. | Herramienta comunitaria independiente: no es un servicio oficial del Condado de Miami-Dade. | **S** |
| shell.skip | Skip to main content | Saltar al contenido principal | |
| shell.name | Neighborhood Reports | Reportes del Vecindario | UQ-02 |
| nav.report | Report an issue | Reportar un problema | |
| nav.lookup | Look up a report | Consultar un reporte | |
| nav.browse | Browse reports | Ver reportes | |
| nav.about | About | Acerca de | |
| nav.privacy | Privacy | Privacidad | |
| lang.label | Language | Idioma | |
| home.h1 | Report a non-emergency problem in Miami-Dade County | Reporte un problema que no es una emergencia en el Condado de Miami-Dade | |
| home.intro | Potholes, broken streetlights, illegal dumping, flooding and similar issues in public places. No account needed. | Baches, alumbrado público dañado, basura tirada ilegalmente, inundaciones y problemas similares en lugares públicos. No necesita una cuenta. | |
| home.before.1 | A moderator reviews each report before it is published. | Un moderador revisa cada reporte antes de publicarlo. | |
| home.before.2 | Your location is shown to the public only to about 100 m. | Su ubicación se muestra al público solo con una precisión de unos 100 m. | |
| home.before.3 | Do not include names or phone numbers. | No incluya nombres ni números de teléfono. | |
| official.h | Who receives your report? | ¿Quién recibe su reporte? | **S** |
| official.text | This is an independent community tool. It is not an official Miami-Dade County service and does not send your report to the County. To request County service, call 311 (or 305-468-5900) or visit miamidade.gov/311. Some cities, such as Miami Beach, have their own channels. | Esta es una herramienta comunitaria independiente. No es un servicio oficial del Condado de Miami-Dade y no envía su reporte al Condado. Para solicitar un servicio del Condado, llame al 311 (o al 305-468-5900) o visite miamidade.gov/311. Algunas ciudades, como Miami Beach, tienen sus propios canales. | **S**. Facts PARTLY verified (RES-001, OQ-01). Re-check before outside demos |
| official.hours | 311 hours: Mon-Fri 7am-7pm, Sat 8am-5pm (may change). Last verified: {date} | Horario del 311: lunes a viernes de 7 a. m. a 7 p. m., sábados de 8 a. m. a 5 p. m. (puede cambiar). Última verificación: {date} | **S** (About only) |
| official.unverified | Not yet verified | Aún no verificado | |
| footer.demo (REQUIRED, REQ-029, PRD 7.3) | Prototype with fictional demo data | Prototipo con datos de demostración ficticios | **S**. On every public and staff page while seed data is in use |

### 6.2 Emergency check and 911 guidance (STORY-003)

| Key | EN | ES | |
|---|---|---|---|
| check.step | Step 1 of 4: Is this an emergency? | Paso 1 de 4: ¿Es una emergencia? | **S** |
| check.h1 | Is anyone in danger, or is this happening right now? | ¿Hay alguien en peligro, o está ocurriendo ahora mismo? | **S** |
| check.examples | Examples: a fire, a crime in progress, an injury, downed power lines, a gas smell, or water entering a home. | Ejemplos: un incendio, un delito en curso, una lesión, cables eléctricos caídos, olor a gas o agua entrando a una vivienda. | **S** |
| check.yes | Yes | Sí | **S** |
| check.unsure | Not sure | No estoy seguro/a | **S** |
| check.no | No, it is not an emergency | No, no es una emergencia | **S** |
| check.redirect | Please answer this question first. | Primero responda esta pregunta. | |
| check.cancel | Cancel | Cancelar | |
| g911.h1 | Call 911 now | Llame al 911 ahora | **S** |
| g911.yes | Call 911. If you cannot speak safely, you can text 911. | Llame al 911. Si no puede hablar con seguridad, puede enviar un mensaje de texto al 911. | **S** |
| g911.unsure | If you are not sure, call 911. They can help you decide. | Si no está seguro/a, llame al 911. Ellos pueden ayudarle a decidir. | **S** |
| g911.button | Call 911 | Llamar al 911 | **S** |
| g911.note | Do not use this site for emergencies. It is not monitored. Stay safe. | No use este sitio para emergencias. No se monitorea. Cuídese. | **S** |
| g911.back | I answered by mistake - go back | Me equivoqué: volver | **S** |

### 6.3 Step 2: what and where (STORY-004 to 006)

| Key | EN | ES |
|---|---|---|
| where.step | Step 2 of 4: What and where | Paso 2 de 4: Qué y dónde |
| where.cat.legend | What is the issue? | ¿Cuál es el problema? |
| where.cat.error | Choose a category | Elija una categoría |
| where.loc.legend | Where is it? | ¿Dónde está? |
| where.skipmap | Skip the map and describe the location in words | Omitir el mapa y describir la ubicación con palabras |
| where.usemy | Use my location | Usar mi ubicación |
| where.place | Place point here | Marcar el punto aquí |
| where.map.label | Map. Use the arrow keys to move the map and plus and minus to zoom. Then choose Place point here. | Mapa. Use las flechas para mover el mapa y las teclas más y menos para acercar o alejar. Luego elija Marcar el punto aquí. |
| where.point.none | No point set yet. | Aún no ha marcado un punto. |
| where.point.set | Point set on the map. | Punto marcado en el mapa. |
| where.point.device | Point set from your device location. | Punto marcado con la ubicación de su dispositivo. |
| where.point.remove | Remove point | Quitar el punto |
| where.map.loading | Loading map... | Cargando el mapa... |
| where.map.fail | The map could not load. Describe the location in words instead. | No se pudo cargar el mapa. Describa la ubicación con palabras. |
| where.geo.busy | Finding your location... | Buscando su ubicación... |
| where.geo.error | We could not get your location. Place the point on the map or describe the location instead. | No pudimos obtener su ubicación. Marque el punto en el mapa o describa la ubicación. |
| where.text.summary | Describe the location in words instead | Describir la ubicación con palabras |
| where.text.label | Where is it? (street, cross street, landmark) | ¿Dónde está? (calle, calle transversal, punto de referencia) |
| where.text.error | Describe the location (at least 5 characters) or place a point on the map. | Describa la ubicación (al menos 5 caracteres) o marque un punto en el mapa. |
| where.outside | This location is outside Miami-Dade County. This tool only accepts reports inside the county. | Esta ubicación está fuera del Condado de Miami-Dade. Esta herramienta solo acepta reportes dentro del condado. |
| where.attrib | © OpenStreetMap contributors | © colaboradores de OpenStreetMap |

### 6.4 Categories and emergency hints (PRD 7.2, STORY-004). Hints are **S**

| # | Name EN | Name ES | Hint EN | Hint ES |
|---|---|---|---|---|
| 1 | Pothole or road damage | Bache o daño en la calzada | If the damage has just caused a crash or someone is hurt, call 911. | Si el daño acaba de causar un choque o hay alguien herido, llame al 911. |
| 2 | Streetlight or traffic signal | Alumbrado público o semáforo | If a traffic signal is out and the intersection is dangerous now, call 911. | Si un semáforo no funciona y la intersección es peligrosa ahora mismo, llame al 911. |
| 3 | Sidewalk or curb damage | Acera o bordillo dañado | (none) | (ninguna) |
| 4 | Flooding or drainage | Inundación o drenaje | If water is entering a home or a vehicle is trapped, call 911. | Si entra agua a una vivienda o hay un vehículo atrapado, llame al 911. |
| 5 | Illegal dumping or litter | Basura tirada ilegalmente | If you see dumping happening right now, call 911. | Si el vertido está ocurriendo ahora mismo, llame al 911. |
| 6 | Missed pickup or bulky waste | Recogida omitida o desechos voluminosos | (none) | (ninguna) |
| 7 | Fallen tree or debris | Árbol caído o escombros | If power lines are down or the road is blocked dangerously, stay away and call 911. | Si hay cables eléctricos caídos o la vía está bloqueada de forma peligrosa, manténgase alejado/a y llame al 911. |
| 8 | Abandoned vehicle | Vehículo abandonado | (none) | (ninguna) |
| 9 | Overgrown lot or property condition | Terreno con maleza o propiedad en mal estado | (none) | (ninguna) |
| 10 | Mosquitoes or standing water | Mosquitos o agua estancada | (none) | (ninguna) |
| 11 | Animal concern | Problema con animales | If an animal is injured, dangerous or attacking, call 911. | Si un animal está herido, es peligroso o está atacando, llame al 911. |
| 12 | Other non-emergency issue | Otro problema que no es una emergencia | If anyone is in danger, call 911. | Si alguien está en peligro, llame al 911. |

Descriptions (one line each, PRD 7.2) are translated in the seed file by the same pass and are not safety-critical.

### 6.5 Step 3: details and photos (STORY-007 to 009)

| Key | EN | ES |
|---|---|---|
| details.step | Step 3 of 4: Details | Paso 3 de 4: Detalles |
| details.desc.label | Describe the issue | Describa el problema |
| details.desc.hint | Do not include names, phone numbers or other personal details. | No incluya nombres, números de teléfono ni otros datos personales. |
| details.desc.error | Describe the issue in at least 10 characters. | Describa el problema con al menos 10 caracteres. |
| details.counter | {n} of {max} characters | {n} de {max} caracteres |
| details.counter.limit | Limit reached | Se alcanzó el límite |
| details.date.label | When did you notice it? (optional) | ¿Cuándo lo notó? (opcional) |
| details.date.error | The date cannot be in the future. | La fecha no puede ser futura. |
| details.photos.h | Photos (optional) | Fotos (opcional) |
| details.photos.hint | Up to 3 photos, JPEG, PNG or WebP, up to 10 MB each. Avoid photos of people's faces or licence plates. Location data in photos is removed. | Hasta 3 fotos, JPEG, PNG o WebP, de hasta 10 MB cada una. Evite fotos de rostros de personas o de placas de vehículos. Los datos de ubicación de las fotos se eliminan. |
| details.photos.add | Add a photo | Añadir una foto |
| details.photos.remove | Remove photo {n}: {name} | Quitar la foto {n}: {name} |
| details.photos.max | You can add up to 3 photos. | Puede añadir hasta 3 fotos. |
| details.photos.size | {name} is larger than 10 MB. | {name} pesa más de 10 MB. |
| details.photos.type | {name} is not a JPEG, PNG or WebP image. | {name} no es una imagen JPEG, PNG o WebP. |
| details.photos.progress | Uploading photo {n} of {m}: {p}% | Subiendo la foto {n} de {m}: {p}% |
| details.photos.slow | Uploading photos can take a minute on a slow connection. | Subir fotos puede tardar un minuto con una conexión lenta. |
| details.email.label | Email (optional, only for updates on this report) | Correo electrónico (opcional, solo para novedades de este reporte) |
| details.email.hint | We use it only to tell you when this report changes. | Lo usamos solo para avisarle cuando este reporte cambie. |
| details.email.error | Enter a valid email address or leave it empty. | Escriba un correo electrónico válido o déjelo en blanco. |
| details.privacy | How we use your data | Cómo usamos sus datos |

### 6.6 Review, submit, confirmation (STORY-010, 011)

| Key | EN | ES | |
|---|---|---|---|
| review.step | Step 4 of 4: Review your report | Paso 4 de 4: Revise su reporte | |
| review.note | Your report will be reviewed before it is published. Submitting does not send it to Miami-Dade County. | Su reporte será revisado antes de publicarse. Al enviarlo, no se envía al Condado de Miami-Dade. | **S** |
| review.submit | Submit report | Enviar reporte | |
| review.sending | Sending... | Enviando... | |
| review.change | Change {field} | Cambiar {field} | |
| review.none | None / Not given | Ninguna / No indicado | |
| review.fail | Your report was not sent. Please try again. | Su reporte no se envió. Inténtelo de nuevo. | |
| review.limit | Too many reports from your connection. Please try again later. | Demasiados reportes desde su conexión. Inténtelo más tarde. | |
| done.h1 | Your report was received | Su reporte fue recibido | |
| done.ref.label | Your reference number | Su número de referencia | |
| done.copy | Copy reference number | Copiar número de referencia | |
| done.copied | Copied | Copiado | |
| done.save | Save this number. It is the only way to check your report. | Guarde este número. Es la única forma de consultar su reporte. | |
| done.email | We also sent it to your email. | También lo enviamos a su correo electrónico. | |
| done.review | Your report will be reviewed before it is published. | Su reporte será revisado antes de publicarse. | **S** |
| done.lookup | Check your report's status | Consultar el estado de su reporte | |
| done.another | Report another issue | Reportar otro problema | |

### 6.7 Lookup (STORY-012, 011)

| Key | EN | ES |
|---|---|---|
| lookup.h1 | Look up a report | Consultar un reporte |
| lookup.label | Reference number | Número de referencia |
| lookup.hint | Letters and numbers. Capitals, spaces and dashes do not matter. | Letras y números. No importan las mayúsculas, los espacios ni los guiones. |
| lookup.button | Check status | Consultar estado |
| lookup.empty | Enter your reference number. | Escriba su número de referencia. |
| lookup.notfound | We could not find a report with this reference. Check it and try again. | No encontramos un reporte con esta referencia. Revísela e inténtelo de nuevo. |
| lookup.limit | Too many lookups. Please try again in a few minutes. | Demasiadas consultas. Inténtelo de nuevo en unos minutos. |
| lookup.awaiting | A moderator has not reviewed this report yet. It is not public. | Un moderador aún no ha revisado este reporte. No es público. |
| lookup.rejected | Not published. Reason: {reason} | No publicado. Motivo: {reason} |
| lookup.rejected.911 | If this is an emergency, call 911. | Si esto es una emergencia, llame al 911. |
| lookup.history | Status history | Historial de estados |
| lookup.public | View public report page | Ver la página pública del reporte |
| lookup.note | Note: {text} | Nota: {text} |

### 6.8 Rejection and closure reasons (public wording, BR-04 and BR-05)

| Reason | EN | ES |
|---|---|---|
| Spam | Spam or advertising | Spam o publicidad |
| Emergency | Emergency (call 911) | Emergencia (llame al 911) |
| Out of area | Outside the service area | Fuera del área de servicio |
| Offensive | Offensive or abusive | Ofensivo o abusivo |
| Private | Personal or private matter, not a public-space issue | Asunto personal o privado, no es un problema en un espacio público |
| Duplicate | Duplicate of another report | Duplicado de otro reporte |
| Unpublishable | Cannot be published because it contains personal details that cannot be removed | No se puede publicar porque contiene datos personales que no se pueden quitar |
| Close: duplicate | Closed: duplicate | Cerrado: duplicado |
| Close: official channel | Closed: please use the official County channel (311) | Cerrado: use el canal oficial del Condado (311) |
| Close: unverified | Closed: could not be verified | Cerrado: no se pudo verificar |
| Close: no longer relevant | Closed: no longer relevant | Cerrado: ya no es relevante |

The wording "Closed: please use the official County channel" replaces the process wording "Referred to the official channel", because "referred" could suggest that the product sent the report to the County (REQ-028). Accepted by the PM and recorded in PRD section 10 (UQ-04 resolved). The label is used as given, with no suffix.

### 6.9 Browse and public report (STORY-014 to 016)

| Key | EN | ES |
|---|---|---|
| browse.h1 | Browse reported issues | Ver problemas reportados |
| browse.intro | Only reports that a moderator has approved. Locations are approximate (about 100 m). | Solo reportes aprobados por un moderador. Las ubicaciones son aproximadas (unos 100 m). |
| browse.count | {n} reports | {n} reportes |
| browse.skipmap | Skip the map and go to the list | Omitir el mapa e ir a la lista |
| browse.map.label | Map of reports. The list below has the same reports. | Mapa de reportes. La lista de abajo tiene los mismos reportes. |
| browse.map.capped | The map shows the {shown} newest of {total} reports. The list has all of them. | El mapa muestra los {shown} reportes más recientes de {total}. La lista los tiene todos. |
| browse.map.fail | The map could not be loaded. The list below has all reports. | No se pudo cargar el mapa. La lista de abajo tiene todos los reportes. |
| browse.empty | No published reports yet. | Aún no hay reportes publicados. |
| browse.nomatch | No reports match these filters. | Ningún reporte coincide con estos filtros. |
| browse.clear | Clear filters | Borrar filtros |
| browse.filters | Filters | Filtros |
| browse.status.open | Open or being followed up | Abiertos o en seguimiento |
| browse.status.done | Resolved or closed | Resueltos o cerrados |
| browse.apply | Apply filters | Aplicar filtros |
| browse.page | Page {n} of {m} | Página {n} de {m} |
| report.na | This report is not available. | Este reporte no está disponible. |
| report.back | Back to all reports | Volver a todos los reportes |
| report.loc.approx | Approximate location, rounded to about 100 m | Ubicación aproximada, redondeada a unos 100 m |
| report.photo.alt | Photo {n} of {m} for {category} report | Foto {n} de {m} del reporte de {category} |
| report.photos.removed | Photos removed after the retention period. | Fotos eliminadas tras el período de conservación. |
| report.duplicate | Duplicate of | Duplicado de |
| report.duplicates | {n} duplicate report(s) linked | {n} reporte(s) duplicado(s) vinculado(s) |
| report.disclaimer | Status describes follow-up by community moderators, not by the County. No response time or repair is promised. | El estado describe el seguimiento de los moderadores comunitarios, no del Condado. No se promete ningún plazo de respuesta ni reparación. |

`report.disclaimer` is the PRD 7.3 "Status disclaimer", word for word (the Spanish is the PRD draft, needs native review, UQ-03). It is a plain `<p>` in `--text-sm`, `--color-text-muted` (7.5:1), never hidden, never in a tooltip. Where it goes (DEC-14):

| Screen | Position |
|---|---|
| PUB-09 Browse | Directly under `browse.intro`, above the filters and the map, so it is read before any chip. Also shown when the list is empty |
| PUB-10 Public report | Directly under the `h1` and StatusChip block, and kept after the status history |
| PUB-08 Lookup | Inside the published result panel, directly under the status chip and before the status history. Not needed for "Awaiting review" and "Not published" results |
| Status emails (6.12) | In the update email body, after the status line |

The earlier sentence "This site is not an official County service" is not part of this string. The independence notice and the official-channel box already say it.

### 6.10 Privacy and About key lines (STORY-018)

| Key | EN | ES | |
|---|---|---|---|
| about.what | This is an independent community tool. It is not a Miami-Dade County service and it does not forward reports to the County. | Esta es una herramienta comunitaria independiente. No es un servicio del Condado de Miami-Dade y no envía reportes al Condado. | **S** |
| about.proto | This is a prototype with fictional demo data. Do not use it for real reports. | Este es un prototipo con datos de demostración ficticios. No lo use para reportes reales. | **S** |
| privacy.retention | We keep personal data for {n} months after you submit a report. After that the email, photos and exact location are deleted. | Conservamos los datos personales durante {n} meses después de enviar un reporte. Después se eliminan el correo electrónico, las fotos y la ubicación exacta. | |
| privacy.photos | Photo metadata, including location, is removed. Photos are not public until a moderator approves each one. | Se eliminan los metadatos de las fotos, incluida la ubicación. Las fotos no son públicas hasta que un moderador apruebe cada una. | |
| privacy.public | The public sees the moderated description, the category, an approximate location (about 100 m), approved photos and the status history. | El público ve la descripción moderada, la categoría, una ubicación aproximada (unos 100 m), las fotos aprobadas y el historial de estados. | |

### 6.11 Generic and error pages

| Key | EN | ES |
|---|---|---|
| err.404 | Page not found. | Página no encontrada. |
| err.500 | Something went wrong on our side. Please try again. | Algo salió mal de nuestra parte. Inténtelo de nuevo. |
| err.home | Go to the home page | Ir a la página de inicio |
| err.summary | There is a problem | Hay un problema |
| common.required | (required) | (obligatorio) |
| common.optional | (optional) | (opcional) |
| common.continue | Continue | Continuar |
| common.back | Back | Atrás |
| common.wait | Please wait... | Espere un momento... |

### 6.12 Email templates (STORY-013, SHOULD; sent to the local test mailbox)

Subject and body in the language used to submit. Plain text, no images, no tracking. The update email carries `report.disclaimer` (DEC-14). The text emails have no footer label for demo data unless the architect adds it to the mail template (suggestion: append `footer.demo` as the last line while seed data is in use). Never contains a response time, an internal note, a staff name or an exact location.

| | EN | ES |
|---|---|---|
| Confirmation subject | Your report {ref} was received | Su reporte {ref} fue recibido |
| Confirmation body | Your reference number is {ref}. Check the status: {link}. Your report will be reviewed before it is published. This is an independent community tool. It is not an official Miami-Dade County service and it does not send your report to the County. To request County service, call 311 or visit miamidade.gov/311. In an emergency, call 911. | Su número de referencia es {ref}. Consulte el estado: {link}. Su reporte será revisado antes de publicarse. Esta es una herramienta comunitaria independiente. No es un servicio oficial del Condado de Miami-Dade y no envía su reporte al Condado. Para solicitar un servicio del Condado, llame al 311 o visite miamidade.gov/311. En una emergencia, llame al 911. |
| Update subject | Update on your report {ref}: {status} | Novedad sobre su reporte {ref}: {status} |
| Update body | The status of your report is now "{status}". {note} {report.disclaimer} Check the status: {link}. | El estado de su reporte ahora es "{status}". {note} {report.disclaimer} Consulte el estado: {link}. |
| Footer (both) | Stop emails about this report: {unsubscribe link}. This also deletes your email address. | Dejar de recibir correos sobre este reporte: {unsubscribe link}. Esto también elimina su correo electrónico. |

### 6.13 Staff copy (English only)

Sign in: "Email or password is incorrect." / "Too many attempts. Try again later." / "You were signed out because you were inactive. Sign in to continue." Queue: "No reports waiting for review." Report detail: "Set a map point before publishing." / "Approve or hide every photo before publishing." / "Choose a reason." / "This report was already reviewed by {name} at {time}." / "This status change is not allowed." / "Explain why the report is reopened." / "Enter the reference of another published report." / "Write a note first." / "Do not include personal details or promise dates." / "The old text is not kept." Admin: "There must be at least one active administrator." / "At least one category must stay active." / "This text is required." / "Enter a number of months from 1 to 12." / "You do not have access to this page." Search: "No reports match." Retention: "Retention run finished: {a} reports anonymised, {d} reports deleted."

## 7. Standard states for every screen

| State | Rule |
|---|---|
| Loading | Visible text, never a spinner alone. Use `aria-busy` on the changing region. No time-based dismissal. Under reduced motion there is no animation |
| Empty | Say what is empty and what to do ("No published reports yet.", "No reports waiting for review."). Not a blank area |
| Error (validation) | ErrorSummary + inline messages, input kept, `title` prefixed "Error:" |
| Error (system) | Plain message, a way forward ("Please try again."), no stack trace, no internal ids. 911 banner still visible |
| Success | Message at the top of the next page, `role="status"`, not auto-dismissed |
| Partial data | Omit empty sections (no photos, no noticed-on date). Never show "null" or "undefined" |
| No permission | Public: "This report is not available." (no reason). Staff: sign in for no session, "You do not have access to this page." (403) for a role problem. Never show a disabled or hidden-but-present admin link |

## 8. Accessibility checklists

### 8.1 Global checklist (every page, public and staff)

| # | Check | WCAG |
|---|---|---|
| G1 | `<html lang>` correct and changes with the language switch | 3.1.1 |
| G2 | Unique `<title>`, one `h1`, headings in order, landmarks present and labelled | 2.4.2, 1.3.1, 2.4.6 |
| G3 | The emergency region is first in reading order, skip link second, Call 911 link works on a phone | 2.4.1, 1.3.2 |
| G4 | Everything works by keyboard, logical focus order, no keyboard trap, visible focus on every control | 2.1.1, 2.1.2, 2.4.3, 2.4.7 |
| G5 | Focused elements are not hidden behind the sticky banner | 2.4.11 |
| G6 | Text contrast 4.5:1 and UI component contrast 3:1 using only the token pairs in 2.2 | 1.4.3, 1.4.11 |
| G7 | Reflows at 320 px and at 400% zoom, no horizontal scroll (except labelled data tables and the map) | 1.4.10 |
| G8 | Text resizes to 200%, spacing overrides do not break the layout | 1.4.4, 1.4.12 |
| G9 | Targets at least 24 px (design uses 44 px) | 2.5.8 |
| G10 | No drag-only action. No path-based gesture | 2.5.1, 2.5.7 |
| G11 | Every input has a visible label, errors in text with `aria-describedby`, input kept | 3.3.1, 3.3.2, 1.3.1, 4.1.2 |
| G12 | Error summary links work, error identified and suggestion given | 3.3.1, 3.3.3 |
| G13 | Status messages use `role="status"` or `role="alert"` without moving focus (except ErrorSummary) | 4.1.3 |
| G14 | No time limit. Staff session warning with extension | 2.2.1 |
| G15 | No information by colour alone. Statuses carry text | 1.4.1 |
| G16 | Images have `alt`. Decorative SVG icons are `aria-hidden`. Photos use the generated alt | 1.1.1 |
| G17 | Consistent navigation and identification across pages. Help (911, About) in the same place | 3.2.3, 3.2.4, 3.2.6 |
| G18 | Do not ask again for what was entered. Back and language switch keep data | 3.3.7 |
| G19 | No cognitive test on sign in. Paste allowed. Autocomplete attributes set | 3.3.8 |
| G20 | `prefers-reduced-motion` and forced-colours honoured | 2.3.3 (AAA, good practice) |
| G21 | Links have a purpose from their text ("Change category", not "Change") | 2.4.4 |
| G22 | The reading language of reporter text is not auto-translated. No instructions rely on shape or location alone | 1.3.3 |

### 8.2 Per-screen checks (on top of G1 to G22)

| Screen | Specific checks |
|---|---|
| SHELL | `footer.demo` is present in `contentinfo` on every public and staff page (including errors) while seed data is in use, in the page language, with 4.5:1 contrast and wrapping at 320 px. Banner is a labelled region, not an alert. "Call 911" link has `tel:911` and visible text. No dismiss control. Language switch controls have `lang` and `aria-current`. Banner height at 320 px at most 88 px |
| PUB-01 Home | One primary button. Official-channel text complete. Links to Look up and Browse have distinct text |
| PUB-02 Check | The three buttons are in one form, keyboard operable, equal weight. No default focus on an answer. Page title says step 1 of 4. Redirect message is announced (info message at top of main) |
| PUB-03 911 | `h1` receives the reading start. "Call 911" button is large and a real link. There is no path to the form except Go back to the question |
| PUB-04 What and where | Radio group in `fieldset`/`legend`. Hints reachable via `aria-describedby`. Map: named group, key help, Tab leaves map, "Place point here" works with Enter and Space (2.1.1, 2.5.7). Point status announced. Typed alternative always reachable (3.3.2). Geolocation error announced. Attribution visible and meets 4.5:1 or has its own background. Zoom buttons 44 px. Works with tiles blocked and with JavaScript off (REQ-155). Error messages as in 6.3 |
| PUB-05 Details | Counter announcements limited. Date field labelled with format hint. Photo errors name the file. Thumbnails have `alt`. Remove buttons have unique names. Progress is text and `<progress>` with a label. Email autocomplete. Privacy link does not lose data (3.3.7) |
| PUB-06 Review | `dl` structure. Each "Change" link has a unique name. Submit button keeps its accessible name while busy. Honeypot is `aria-hidden`, `tabindex="-1"`, off-screen and unlabeled. No CAPTCHA. Failure alert is focused or first in main |
| PUB-07 Confirmation | Reference is real text, labelled. Copy gives a status announcement ("Copied"). No time-based redirect. `h1` first |
| PUB-08 Lookup | `report.disclaimer` shown in the published result, after the chip and before the history. Result region gets focus (heading) after submit. Not-found and rate-limit are alerts with text. Chip text present. History is an ordered list |
| PUB-09 Browse | `report.disclaimer` under the intro. List is complete and ordered. Skip link to the list. When the marker cap applies, `browse.map.capped` is text above the map (DEC-13). Map container labelled, markers not in tab order (DEC-03) but popups reachable by mouse and touch. Filters in a labelled form. Count is `role="status"`. Pagination in a labelled `nav` with `aria-current="page"`. Map works at 320 px |
| PUB-10 Public report | `report.disclaimer` near the chip and after the history. Photo `alt` generated. Map has text equivalent (position text). Status history as a list. Duplicate link text is the reference and a clear label. Not-available page returns 404 |
| PUB-11 About | Headings in order. Last-verified dates as text. External links identified by their text |
| PUB-12 Privacy | Table has caption and header cells with scope. Retention number is dynamic text |
| PUB-13 Errors | Shell present with the banner. No stack trace. Link home |
| STF-01 Sign in | Same error message for all failures (not colour alone). `autocomplete` set. Show password is a checkbox with a label. No CAPTCHA, no time puzzle. Lockout message in text |
| STF-02 Queue | Table with caption and `scope`. Scroll region is focusable and labelled. Count in `h1`. Empty state text. After action, success message `role="status"` |
| STF-03 Detail | Each action form has a heading and its own submit. Photo decision state is text. Photo `alt` is meaningful for staff ("Photo 1 of 2 uploaded for this report"). In-page navigation links. Reject reason radio group in `fieldset`. Disallowed transitions are not rendered. Concurrency message in text. History has no edit controls. Map for exact location has the same keyboard model as PUB-04 |
| STF-04 All reports | Filter form labelled. Table as STF-02. "No reports match." message |
| STF-05 Accounts | Table plus form. Password rules in text before submit. Confirm page for deactivate. 403 page text. Show password is optional |
| STF-06 Password | Three labelled fields, correct `autocomplete`, paste allowed |
| STF-07 Categories | Two language fields per item labelled with the language name. Errors per field |
| STF-08 Settings | Each text has a label naming the text and the language. Confirm page for Run retention. Result in `role="status"` |

### 8.3 Manual test script (handoff to QA, step 6)

For each screen: tab through the page and check order and focus visibility, operate every control by keyboard, zoom to 200% and view at 320 px, check headings with a headings list, check contrast of any non-token colour, test with VoiceOver or NVDA through the report flow (check, what and where with the typed location, details, review, confirmation), and run axe-core. Test the whole report flow with JavaScript off and with map tiles blocked. Test both languages with an `lang` check and no English left in Spanish (STORY-017 AC4).

## 9. Heuristic review (Nielsen) and open design questions

### 9.1 Heuristic review of this design

| # | Heuristic | Finding | Result |
|---|---|---|---|
| 1 | Visibility of system status | Step labels "Step n of 4", status line for the map point, progress text for uploads, "Sending...", confirmation page, status chips with history | Pass |
| 2 | Match the real world | Plain words, "reference number", "Look up a report". Status labels avoid internal terms (APPROVED becomes "Open"). Risk: "Open" and "Being followed up" could suggest official action. Mitigation: `report.disclaimer` (PRD 7.3) on Browse, the public report page, Lookup and status emails (DEC-14, UQ-04 resolved). Closure label is neutral | Pass |
| 3 | User control and freedom | Back at every step, Change links, Cancel with discard confirm, "Go back" from 911 guidance, reversible photo and status actions for staff. Staff cannot edit or delete history by design | Pass |
| 4 | Consistency and standards | Same components and tokens for public and staff, buttons are verbs, same error pattern everywhere | Pass |
| 5 | Error prevention | Emergency check before the form, hints on categories, `maxlength`, date max, file type and size checks at the picker, allowed-transitions-only status menu, confirm pages for destructive staff actions, double-submit guard | Pass |
| 6 | Recognition over recall | All options visible, reference shown with Copy, Review summary shows all inputs, "Change" links. The reference must still be remembered or saved, which is a known limit of anonymous reporting (mitigated by the optional email) | Pass with note |
| 7 | Flexibility and efficiency | "Use my location" fast path, device camera for photos, shareable filter URLs, staff queue ordering. No keyboard shortcuts planned | Pass |
| 8 | Minimalist design | Four steps, one primary action per screen, no marketing content, no extra fields | Pass |
| 9 | Help users recover from errors | Every error says what happened and what to do, input kept, error summary, alternatives offered (typed location, retry) | Pass |
| 10 | Help and documentation | About, Privacy, hints next to risky fields, official-channel text. No separate help centre (out of scope) | Pass |

### 9.2 Accessibility design check

No WCAG 2.2 AA conflict is known in this design. Risks to verify in test (step 6): Leaflet keyboard behaviour inside a long page (focus and scroll), Leaflet attribution contrast on varied tiles, sticky banner and anchor navigation (2.4.11), screen-reader experience of the CSS-only category hints, and the honeypot never being announced. The contrast table in 2.2 was computed by hand with the WCAG formula and should be re-checked with a tool by QA.

### 9.3 Open design questions (UQ)

| Id | Question or decision needed | Owner | Proposed answer |
|---|---|---|---|
| UQ-01 | **RESOLVED 2026-12-06** (PM decision, PRD section 10). Home is not counted in the 5 screens (check, what and where, details, review, confirmation) | business-analyst | None. Design unchanged |
| UQ-02 | Product name and brand. "Neighborhood Reports" / "Reportes del Vecindario" is a working name only. No logo, colour palette or tone of voice was supplied | human (CEO) via PM | Keep the working name and a plain wordmark. Palette is neutral (blue, grey, red for safety) and can be changed through tokens |
| UQ-03 | Native-speaker review of Spanish copy, especially all items marked S | PM | Before any demo outside the team (AS-13) |
| UQ-04 | **RESOLVED 2026-12-06** (PM decision, PRD section 10). Neutral closure wording accepted: "Closed: please use the official County channel (311)". Public labels "Open" and "Being followed up" carry the PRD 7.3 status disclaimer (`report.disclaimer`) on Browse, public report, Lookup and status emails | business-analyst | None. Applied in 6.8, 6.9, 6.12 and DEC-14 |
| UQ-05 | **RESOLVED 2026-12-06** (PM decision). No marker-cluster plugin. The server caps the markers and the list is the complete view (DEC-13, `browse.map.capped`). The cap number is set by the architect and is configurable | software-architect | Choose the cap value (suggest 200). REQ-133 still says "clustered": see change request in 9.4 |
| UQ-06 | Order of categories shown to reporters. PRD 7.2 is an ordered list with "Other" last. New categories need a position | software-architect, business-analyst | Add a sort-order value, "Other" always last |
| UQ-07 | The manual "Run retention now" (STORY-034 AC4, MUST) lives on the settings screen, whose other parts (STORY-033) are SHOULD | PM | Build STF-08 with only the retention run if STORY-033 slips |
| UQ-08 | About page "Contact" has no real contact (no email, no phone). Prototype | PM, human | Show "Contact details are not set in this prototype" |
| UQ-09 | **RESOLVED 2026-12-06** (PM decision, REQ-029 MUST, STORY-035 AC7 and AC8). The demo footer is accepted and required on every public and staff page while seed data is in use (DEC-12, DemoLabel) | business-analyst | None |
| UQ-10 | Reference format and the identifier of the public report page (same value as the reference, or separate). Design assumes at most 12 characters, grouped by four, no look-alike characters | software-architect | Use a separate public identifier. See DEC-06 |
| UQ-11 | Combining category and location in one step makes that page long on a phone (about 3 screens of scroll). The alternative is separate steps and a 6-screen flow, which breaks STORY-010 AC6 | business-analyst | Keep combined, re-test in the moderated usability test (G1) |
| UQ-12 | Draft storage: server-side draft is assumed for "never lose input" and photo upload at step 3. The mechanism (session or token) is the architect's choice. A session cookie is functional, not tracking, but the privacy notice should say so | software-architect, security-engineer | Server-side draft with an opaque cookie, deleted on submit and after 24 hours |
| UQ-13 | Staff UI sees personal data (exact location, photos). No MFA in the prototype (OQ-07). Design shows email masked only. If the architect decides moderators need the full email, that is an M4 decision | security-engineer, PM | Keep masked |

### 9.4 Change requests and suggestions raised by this design

| For | Item |
|---|---|
| business-analyst | UQ-01, UQ-04 and UQ-09 are resolved and recorded in PRD section 10. CHANGE REQUEST: REQ-133 and STORY-014 wording still say "clustered markers"; align to "capped markers, list is complete" (UQ-05, DEC-13) |
| software-architect | UQ-05 (choose the marker cap), render `footer.demo` from the shared layout and tie it to the demo flag, optionally add it to emails, UQ-06, UQ-10, UQ-12, plus: `Referrer-Policy: no-referrer` on lookup, the posting of the language switch with the draft, honeypot implementation, one report per submission token |
| software-developer (later) | Build from tokens (section 2) and components (section 3). Do not add features beyond the stories |
| qa-tester | Sections 7 and 8 (states and accessibility expectations) and the manual script in 8.3 |
| documentation-specialist | Screen names and ids PUB-01 to STF-08, flows in `ux-flows.md` |
