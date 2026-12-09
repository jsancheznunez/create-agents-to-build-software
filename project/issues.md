# Issues - Miami-Dade public incident reporting app

### ISS-001 - Risk of impersonating an official county service (opened 2026-12-06)
- Status: OPEN
- Raised by: project-manager   Owner: project-manager (decision: CEO)
- Problem: The request names Miami-Dade County, and there is no evidence that the CEO is authorised by the county. A public app using county naming or branding could mislead residents into thinking that reports reach the county.
- Impact: Legal and reputational risk; residents' reports could go unanswered.
- Root cause: Ownership not stated in the request.
- Proposed solutions:
  1. Independent community tool: no county name in the product name, no seals or logos, a visible "not an official county service" notice, and links to the official channels. Low effort, low risk.   <- recommended
  2. An official project, after the CEO confirms authorisation and provides brand rules and a county contact. Effort depends on the county's process.
- Decision needed from CEO: yes -> Q1 (status.md)
- Resolution:

### ISS-002 - Emergency misuse of the reporting form (opened 2026-12-06)
- Status: OPEN
- Raised by: project-manager   Owner: business-analyst / ux-ui-designer (step 2)
- Problem: Members of the public may submit emergencies (fires, crimes in progress, medical issues) through the app instead of calling 911.
- Impact: Safety risk; liability.
- Root cause: A public "incident" form invites every kind of incident.
- Proposed solutions:
  1. A permanent "Emergency? Call 911" banner, an "Is this an emergency?" check before the form, no emergency categories, and no response-time promises. Low effort.   <- recommended
  2. Option 1 plus keyword detection that shows a 911 prompt. More effort, and there is a risk of false positives.
- Decision needed from CEO: no. This becomes a requirement in step 2 unless the CEO objects.
- Resolution:

### ISS-003 - Legal, records and privacy obligations are unknown (opened 2026-12-06)
- Status: OPEN
- Raised by: project-manager   Owner: CEO (with counsel)
- Problem: The app collects public reports, which may include personal data and photos. Whether Florida's public-records law (Chapter 119) or other retention and privacy rules apply depends on who operates the app (Q1). The team cannot give legal advice and has not verified these facts.
- Impact: Scope (retention, export, redaction features), and any public launch.
- Root cause: Operator and legal context not known.
- Proposed solutions:
  1. Build a prototype only, collect as little data as possible, keep data 12 months by default, and make retention configurable. Hold any public launch until counsel reviews it. Low effort.   <- recommended
  2. Involve counsel now, and have the technical-researcher collect sourced facts in step 2 for counsel to review. Medium effort; slows step 2.
- Decision needed from CEO: yes -> Q7 (status.md)
- Resolution:

### ISS-004 - Possible external service: public Nominatim geocoder / OSM tiles (opened 2026-12-06)
- Status: RESOLVED (assumption)
- Raised by: business-analyst (OQ-03), technical-researcher (RES-001)   Owner: project-manager
- Problem: The CEO's scope allows OpenStreetMap maps. A public geocoder (Nominatim) is an external service with usage limits and is not clearly inside that scope (M3).
- Options: 1. No geocoding: the user places a pin on the map or uses browser geolocation; OSM tiles only for the demo display (recommended, lowest risk). 2. Public Nominatim (1 request/s, no autocomplete). 3. Self-hosted geocoder (heavy).
- Resolution: Option 1 taken as an assumption (AS-PM-01). STORY-036 (COULD, address search) is not built. Listed in the final report.

### ISS-005 - County 311 facts only PARTLY verified (opened 2026-12-06)
- Status: OPEN (accepted for prototype)
- Problem: miamidade.gov returned 403 to the research tool; 311 number, hours and app name rest on secondary sources.
- Proposed solution: keep the 311/911 texts configurable; a human checks the official page before any demo outside the team. Listed in the final report.

### ISS-006 - `uv` cannot be run in the build sandbox (opened 2026-12-08)
- Status: MITIGATED (deviation)
- Raised by: software-developer (TASK-001A BLOCKED)   Owner: project-manager
- Problem: ADR-015 / ops review issue 14 pin Python 3.12 via uv. The sandbox denies `uv`; the host has Python 3.13.
- Options: 1. Allow uv (not possible here). 2. A pip virtualenv on host Python 3.13 outside the repo (/tmp/claude-0/s/798752103250/venv) with Django 5.2.x, pinned by a `requirements.lock` generated with pip freeze; `requires-python >=3.12`. 3. Skip tests (rejected).
- Resolution: option 2. Tests run on Python 3.13, not 3.12; uv.lock is not produced. Docker image should still use 3.12, which stays unverified. Reported in the final report.

### ISS-007 - Leaflet 1.9.4 could not be downloaded (opened 2026-12-08)
- Status: MITIGATED
- Problem: curl/npm downloads are refused in the sandbox; ADR-009 specifies Leaflet 1.9.4 vendored.
- Resolution: Leaflet 1.9.3 (BSD-2) copied from the django-leaflet wheel on PyPI into the vendor directory. Same API for our use; replace with 1.9.4 when network allows. Listed in the final report.

### ISS-008 - Scope reduced because of the usage budget (opened 2026-12-08)
- Status: ACCEPTED (M2 scope reduction under CEO delegation)
- Problem: the build runs on a limited usage budget and a container restart interrupted work.
- Options: 1. Defer TASK-013 and SHOULD/COULD tasks 016-020 (chosen). 2. Build everything (not affordable). 3. Stop (rejected).
- Impact: moderators can approve or reject reports and photos but cannot redact text or move approved reports to in progress/resolved/closed in the UI; no email updates, no filters/search, no admin screens (categories and settings come from seed data). Stories affected: STORY-023, 024 (MUST) and all SHOULD/COULD.
- Resolution: listed prominently in the final report for the CEO.

### ISS-009 - Reports with only a typed location cannot be published (BUG-001) (opened 2026-12-09)
- Status: ACCEPTED limitation
- Problem: approval of a report without a map pin is refused and the "set map point" screen belongs to deferred STORY-023 (501).
- Options: 1. Keep deferred; demo with map pins (chosen, lowest effort). 2. Build the set-map-point part of STORY-023 (needs a scope decision; costs budget).
- Resolution: option 1. The user guide says to place a pin. Listed in the final report. Also: published reports cannot be redacted in the UI (CR-08, same cause ISS-008).

### ISS-010 - Dependency hashes, CI and Docker verification missing (SEC-018, SR-150/151/154) (opened 2026-12-09)
- Status: ACCEPTED deviation (M5-type, local prototype)
- Problem: requirements.lock has no hashes; no hosted CI (pushing is not allowed); Docker never built here; tests ran on Python 3.13 not 3.12.
- Resolution: `python3 scripts/devctl.py ci` runs lint, types, tests and pip-audit locally. pip-audit on requirements.lock found no known vulnerabilities. Must be done before any real deployment (needs its own M7). Listed in the final report.
