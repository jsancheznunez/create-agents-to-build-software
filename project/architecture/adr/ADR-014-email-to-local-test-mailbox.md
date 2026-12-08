---
id: ADR-014
title: Email updates through Django SMTP to a local Mailpit mailbox, behind a feature flag
status: PROPOSED
owner: software-architect
updated: 2026-12-08
links: [ARCH-001, ADR-004, ADR-012, STORY-009, STORY-013, REQ-008, REQ-028, REQ-029, REQ-120, REQ-127, REQ-152, AS-08]
---
# ADR-014: Email updates through Django SMTP to a local Mailpit mailbox, behind a feature flag

Approval type: **M3** (Mailpit container image). PROPOSED until the CEO approves the design. Applies only if the SHOULD pair STORY-009 + STORY-013 is built (WP-016).

## Context

- No real email leaves the machine; a tester can open a local mailbox (REQ-152, AS-08).
- STORY-009 and STORY-013 ship together or not at all: collecting an email that is never used would break data minimisation (REQ-120, PRD section 4).
- A failed send must not block the status change, and is logged without the address (STORY-013 AC6).
- PM decision: status emails carry the status disclaimer (`report.disclaimer`, REQ-028, DEC-14). The demo label is appended while demo mode is on (REQ-029, ui-spec 6.12 suggestion).
- One-click unsubscribe that also deletes the stored email (STORY-013 AC3, REQ-127).

## Options considered

| Option | Pros | Cons |
|---|---|---|
| A Django SMTP backend to a Mailpit container (compose profile `email`) | A real SMTP path and a web inbox for testers. MIT, actively maintained | One more container (only with the profile) |
| B Django console or file email backend | No container | No mailbox a tester can open (REQ-152) |
| C MailHog | Same idea as A | No release for years: treated as abandoned (dependency rule) |
| D A real email provider | Real delivery | External service and possible cost (M3, M6). Against D7 and AS-08 |

## Decision

We will use **option A**, built in WP-016.

- Flag `FEATURE_EMAIL_UPDATES` (default `false`). While false: the email field is not rendered in step 3 and not accepted by the server (WP-007), no receivers are connected, and Mailpit is not started. WP-016 turns it on in `.env.example` and enables the compose profile.
- Receivers in `notifications/receivers.py`, connected in `NotificationsConfig.ready()` only when the flag is true, listen to `report_submitted` and `report_status_changed` (sent on commit, ADR-012). Reports without an email are skipped (STORY-013 AC4).
- Sending: `EmailMessage(...).send()` with `EMAIL_TIMEOUT = 5` s, synchronous in the request after commit. Any exception is caught and logged as `notification_failed` with the report id only (AC6).
- Content: plain text only, no images, no tracking, rendered in `report.language` (ui-spec 6.12). Every status email includes the new public status label, the public note if any, **and `report.disclaimer`**. Every email ends with the unsubscribe line and, when `DEMO_MODE` is true, the `footer.demo` line. Never: internal notes, staff names, exact location, a response time (STORY-013 AC5, REQ-028).
- Links: built from `SITE_BASE_URL`. "Check the status" links to `/lookup` (the reference is in the email body, never in a URL).
- Unsubscribe: `/unsubscribe/<token>` where `token = signing.dumps({"r": report_id}, salt="unsubscribe.v1")` (HMAC with `SECRET_KEY`, no expiry). GET shows a confirm page with a button; POST deletes `reporter_email`, writes the `EMAIL_REMOVED` event, and shows a done page. A bad token gets 404. Pages use `Referrer-Policy: no-referrer`.

## Consequences

- Positive: the whole email path is real and visible to testers, and still nothing leaves the laptop.
- Positive: the coupling rule is enforced by one flag.
- Negative: synchronous sending adds up to 5 s to a staff action when Mailpit is slow. Acceptable locally; a queue is a later decision.
- Negative: unsubscribe tokens do not expire. Acceptable: they can only remove an email.
