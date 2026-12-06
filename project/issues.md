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
