---
id: QA-ROUND-1
scope: built MUST stories (001-008, 010-012, 014, 016-022, 025, 031, 034, 035 parts)
result: PASS_WITH_OPEN_S3_S4
tester: qa-tester
build: incident-app-work working tree, 2026-12-09
---
Result values: PASS = verified in this run. PARTIAL = part verified, rest needs a browser. NOT VERIFIED = no evidence from this run.

## Runs

| Run | Result |
|---|---|
| `python3 -m pytest -q` (whole suite, before adding e2e) | 1600 passed, 1 skipped (notifications es catalogue, known) |
| `python3 -m pytest -q tests/e2e` (new, 21 tests, test client) | 21 passed |
| App from `devctl local --port 8791` on a fresh data dir | started, seeded (40 reports, 3 accounts), `/healthz` 200 |
| Live HTTP scripts (`/tmp/qa/p1..p16.py`, requests) | about 190 checks; 2 test-script mistakes were mine (ES staff page is English by design, my string for the official-channel text); no product failures except BUG-001, BUG-002 |
| Playwright / browser | NOT AVAILABLE (module not installed). No JS, map, visual, focus or contrast testing |

## Story by story

| Story | Result | Evidence |
|---|---|---|
| 001 Emergency banner | PARTIAL | AC1, AC3, AC4 pass: banner text with 911 precedes `<main>`, `tel:911` link, no dismiss, on 7 pages in EN and ES (live and e2e). AC2 (sticky at 320 px): `position: sticky` exists in app.css, NOT verified in a browser |
| 002 Independence and official channel | PARTIAL | AC1 (EN and ES, About link) and AC3 (home and confirmation page, "does not send your report to the County") pass. AC2 (no county seal) no `<img>` on home, no logo review. AC4 (no promised response time) only spot read; lookup and detail pages state "No response time or repair is promised" |
| 003 Emergency check | PASS | Yes and Not sure go to 911 guidance and `/report/where` redirects back to the check; No opens category step; no answer gives 400; direct `/report/where` redirects to check (live and e2e). AC5 (re-ask on a new report): a fresh session is asked, same-session re-ask by reading the code only |
| 004 Category | PASS | 12 categories listed, EN and ES names; invalid or missing category refused. Hint display and screen reader announcement NOT VERIFIED |
| 005 Map or device location | PARTIAL | Server side: point accepted, NYC point refused, garbage coordinates refused (400, no 500). Map widget and "use my location" are JavaScript: NOT VERIFIED |
| 006 Text-only location | PASS | Text location accepted, under 5 chars refused, 301 chars refused. See BUG-001 for the downstream dead end |
| 007 Description | PASS | 9 chars refused, 10, 1000, 2000 accepted, 2001 and 5000 refused, future and invalid date refused, unicode and emoji accepted |
| 008 Photos | PASS | 4th photo refused with the AC text, text file and SVG renamed as image refused, 11 MB refused, 36 MB total gives 413 "upload is too large" page. AC4: JPEG with EXIF and GPS served without Exif, GPS or XMP, thumb too. AC5: public photo ids are not guessable (numeric ids give 404); the seeded unapproved photos were not enumerated |
| 010 Submit and reference | PASS | Submit with and without photo gives a reference; double submit and reload show the same reference, one report |
| 011 Abuse protection | PASS | 41 wrong lookups give 429; sign-in IP limit (20 per 15 min) and account lockout work; 3 MB body gives 413. Honeypot and hourly submit limit not driven live (covered by existing tests) |
| 012 Lookup | PASS | Awaiting review, Open with public note, Not published with reason; no photo, email or coordinates; unknown 404; empty 400; reference never in a URL (GET with reference does nothing); injection string safe. Note: results look the same after repeated lookups only until the throttle trips |
| 014 Browse list and map | PASS | 20 approved reports per page, no pending or rejected, map-points API has rounded coordinates (3 decimals), no email, description, reference or photo fields; POST refused; bad page and filter inputs give no 500 |
| 016 Published report page | PASS | Rounded location text and map data only, approved photos only (hidden photo absent), no email, no exact coordinates, status history with public note |
| 017 EN and ES | PARTIAL | Language switch works on all public pages, wizard, categories and status labels, lang attribute set. Staff UI English only by design. Quality of Spanish text not reviewed (UQ-03) |
| 018 Privacy and About | PARTIAL | Both pages 200 in EN and ES with banner, notice and footer. Content against the AC list NOT reviewed in detail |
| 019 Staff sign-in and out | PASS | Wrong password 400, generic message for unknown email, lockout after 5 failures (6th and correct password both 429), sign-out POST only (GET 405), queue blocked after sign-out, no open redirect via `next`, session id rotates, HttpOnly and SameSite=Lax cookies, `no-store` on staff pages. Idle timeout (30 min) not waited for. Secure flag is false on the dev HTTP server, not assessed |
| 020 Moderation queue | PASS | New reports appear in the queue; anonymous gets 302 to sign-in |
| 021 Approve or reject | PASS | Approve and reject work and change what the public sees; stale second approve gives 409; no CSRF token gives 403; text-only report refused (see BUG-001) |
| 022 Photo moderation | PASS | Approve with an undecided photo refused (400, message shown); approved photo public, hidden photo not; anonymous staff photo URL redirects |
| 025 History | PASS | Detail history shows submitted, photo approved, approved with note, rejected reason, with actor and time |
| 031 Staff accounts | PASS | Admin lists and creates accounts, weak password (under 12) refused, mismatch and duplicate email refused, new account signs in, moderator gets 403 on accounts, settings, categories, retention run. Edit and deactivate not exercised |
| 034 Retention | NOT VERIFIED live | Covered by existing integration tests (suite green); the live app was not run through a retention cycle |
| 035 Seed data and demo label | PASS | 40 reports and 3 accounts seeded, generated passwords work, demo footer on all pages including 404 and sign-in, EN and ES |

Not built, not tested (ISS-008): STORY-023, 024, 013, 009 and all SHOULD/COULD stories. Their routes answer 501 (`/staff/reports`, `/staff/categories`, `/staff/export.csv`, `/staff/reports/<id>/location`).

## Security smoke (HTTP, dev server)

Headers on `/`: CSP (default-src self, frame-ancestors none, form-action self), X-Content-Type-Options nosniff, Referrer-Policy strict-origin-when-cross-origin, X-Frame-Options DENY, Permissions-Policy, COOP same-origin. HSTS absent (plain HTTP dev server, expected). Anonymous access to 8 staff URLs redirects; moderator denied admin URLs (403); bad Host 400; path traversal and NUL 404; 404 page has no traceback. No IDOR found on public photo and report ids. Not run: dependency audit, secret scan (not in scope of this round).

## Bugs filed

| Bug | Severity | Status | Note |
|---|---|---|---|
| BUG-001 | S3 | DRAFT, owner project-manager | Text-only reports cannot be published while STORY-023 is deferred |
| BUG-002 | S4 | DRAFT, owner software-developer | `/staff` without slash gives 404 |

## Recommendation

No S1 or S2 bugs found. Proceed to the fix loop for BUG-002 (optional) and a decision on BUG-001. Before release: a browser-based pass is still needed for STORY-001 AC2, 005, 004 hints, accessibility and the Spanish text review, because those cannot be verified without Playwright or a browser. Docker was not tested.
