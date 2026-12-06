# Status - Miami-Dade public incident reporting app
Current step: 1 - Receive requirements (WAITING ON CEO: answers to Q1-Q8)        Updated: 2026-12-06
Overall: AMBER - step 1 artifacts done; step 2 is blocked until the CEO answers the question batch.

| Step | Status | Owner | Output |
|---|---|---|---|
| 1 Receive requirements | IN_PROGRESS (waiting on CEO answers) | project-manager | project/brief.md |
| 2 Analyse | TODO (blocked by Q1-Q8) | business-analyst | project/specs/ |
| 3 Design (+ APR M1) | TODO | software-architect | project/architecture/ |
| 4 Organise tasks | TODO | project-manager | project/backlog.md, project/sprints/ |
| 5 Build | TODO | software-developer | src/, tests/ |
| 6 Test | TODO | qa-tester | project/qa/ |
| 7 Fix | TODO | software-developer | fixes + regression tests |
| 8 Document | TODO | documentation-specialist | README, docs/, CHANGELOG.md |
| 9 Present | TODO | project-manager | project/delivery/final-report.md |

## Task tracker
No backlog yet (it is created in step 4). Step-level tasks:

| Task | Owner | Status | Notes |
|---|---|---|---|
| Record the request, write the brief and status | project-manager | DONE | project/brief.md, project/status.md |
| Question batch Q1-Q8 to the CEO | project-manager | IN_PROGRESS | Relayed through the main session |
| Step 2 analysis (BA + UX; researcher checks the county 311 facts) | business-analyst | TODO | Starts after the CEO answers |

Completed: 1 · In progress: 1 · Pending: 1 · Blocked: 0

## Approvals
| APR | Type | Subject | Status | Decided |
|---|---|---|---|---|
| (none yet) | | M1 solution design will follow step 3. Q2, Q4 and Q7 answers may raise M3, M4 or M6 requests | | |

## Problems
| ISS | Severity | Summary | Proposed solution | Status |
|---|---|---|---|---|
| ISS-001 | High | Risk of impersonating an official county service | Independent branding plus a disclaimer unless authorisation is confirmed (Q1) | OPEN |
| ISS-002 | High | Emergency misuse: people may report emergencies instead of calling 911 | A permanent 911 banner, an emergency check on the form, and no response-time promises | OPEN |
| ISS-003 | Medium | Legal exposure (Florida public-records law, privacy, retention) cannot be judged by the team | The CEO decides, with counsel; the prototype uses minimal data and a short retention period until then (Q7) | OPEN |

## Decisions log
| Date | Decision | By |
|---|---|---|
| 2026-12-06 | The request is recorded verbatim in brief.md. Step 1 stops here with one batch of questions | project-manager |
| 2026-12-06 | No agent delegation tool in this run, so the PM did step 1 alone. The orchestrator's draft questions were reviewed and reworked, not copied | project-manager |

## Risks
| Risk | Mitigation |
|---|---|
| Impersonation of the county | ISS-001: no seals or official naming, and a visible disclaimer |
| Emergency misuse | ISS-002: a 911 banner and an emergency check |
| Personal data (names, emails, photos, precise locations of homes) | Collect as little as possible, make contact details optional, strip EXIF, round public locations, encrypt in transit and at rest, publish a privacy notice. M4 approval in step 3 |
| Spam, abuse and illegal or offensive uploads | Rate limits, CAPTCHA or proof-of-work (a candidate M3), a moderation queue, upload type and size limits, photos hidden until approved |
| Exclusion (language, disability, mobile only) | Mobile-first, WCAG 2.2 AA, i18n-ready UI, and the language set chosen in Q6 |
| Records-law exposure | ISS-003: escalated to the CEO and counsel; the team does not decide it |
| Unverified domain facts (county 311, categories) | The technical-researcher checks them in step 2, with sources |
| Stack drift | Python backend; a TypeScript UI only through an ADR (M1) |

## Questions for the CEO (one batch, blocking step 2)
Answer by number. A short reply such as "Q1 A, Q2 B..." is enough. The recommended option is marked with an asterisk (*).

**Q1. Ownership and branding.** Who is the app for?
- A* An independent community tool: no county name, seal or logo, and a "not an official Miami-Dade County service" notice.
- B An official or authorised county project. Please confirm who authorised it; the team will then ask for brand rules and contacts.
- C A demo or portfolio piece only, never shown to the public.

**Q2. Relationship to official channels.** (That the county runs a 311 non-emergency service is not verified; step 2 will check it.)
- A* Stand-alone, with permanent pointers to 911 for emergencies and to the county's official non-emergency channel.
- B Stand-alone, plus a "forward to 311" export or link for each report.
- C Integrate with county systems (APIs, GIS). This needs an M3 approval, county access and much more effort.

**Q3. What counts as an incident, and who manages it?**
- Types: A* Non-emergency community issues (roads, lighting, flooding, dumping, trees, graffiti, noise, and so on). The BA proposes a list of 8-12 categories for you to confirm. B Public-safety or crime tips. Not recommended: legal and safety risk. C Something else (please describe).
- Who triages: A* A small group of moderators you name, who use a staff login. B County staff (only if Q1=B). C Nobody: a public log without triage. Not recommended: there would be no "management".

**Q4. Reporter identity and personal data (M4).**
- A* Anonymous reports allowed. An optional email for status updates. Optional photos, at most 3, with EXIF/GPS stripped and hidden until moderated.
- B An email is required (verified by a link). No accounts.
- C Full user accounts, with a login and a history of your reports.

**Q5. Who can see reports?**
- A* Public after moderation, with the location rounded to about 100 m and no personal data shown.
- B Private: only the reporter (by reference number) and the moderators.
- C Public as soon as submitted. Not recommended: spam and privacy risk.

**Q6. Languages at launch.** Accessibility target: WCAG 2.2 AA in every option.
- A English only, with the UI ready for translation.
- B* English and Spanish, with Haitian Creole in a later release.
- C English, Spanish and Haitian Creole at launch (more translation and review effort).

**Q7. Hosting, budget, retention and legal (M6). The team will not decide these.**
- Budget: A* $0 for this delivery: local or Docker only, free or open-source components, OpenStreetMap maps. B A small monthly cloud budget (please give a ceiling). C Paid services allowed (maps, SMS, email) up to a ceiling you name.
- Retention: A* Keep reports 12 months, then delete or anonymise personal data, until counsel advises otherwise. B You name a period.
- Legal: Is counsel involved, for example on Florida public-records law (Chapter 119) and the privacy notice? Yes / No / Later. If No or Later, the team builds a prototype only and records it as an accepted risk.

**Q8. Release target for this delivery.**
- A* A working local prototype or demo (Docker Compose), with a seeded demo dataset. No public deployment.
- B A staging deployment for a pilot group. This needs an M7 approval and a budget (Q7).
- C A public production launch. This needs M7, a budget, counsel sign-off and operational readiness (moderators, monitoring).

## Next up
1. The main session relays Q1-Q8 to the CEO and passes back the answers verbatim.
2. The PM records the answers in brief.md section 9, closes step 1, and raises any M3, M4 or M6 approval requests that the answers trigger.
3. Step 2: business-analyst (specs, stories, ACs), ux-ui-designer (flows, accessibility, languages) and technical-researcher (county 311 channel, category conventions, Chapter 119 facts with sources).
