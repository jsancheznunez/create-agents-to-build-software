---
id: ADR-006
title: Server-side report drafts, submission tokens, reference numbers and public ids
status: PROPOSED
owner: software-architect
updated: 2026-12-08
links: [ARCH-001, DATA-001, ADR-005, ADR-007, ADR-008, STORY-003, STORY-010, STORY-012, STORY-017, REQ-116, REQ-122, UQ-10, UQ-12]
---
# ADR-006: Server-side report drafts, submission tokens, reference numbers and public ids

Approval type: **M4** (personal data held in the draft store). PROPOSED until the CEO approves the design.

## Context

- "Never lose input" (ux-flows DP6): Back, language switch, validation errors, a failed submit and photos must all keep what was entered (STORY-010 AC4, STORY-017 AC3).
- Photos are uploaded at step 3 and must survive to the review and submit steps.
- Exactly one report per double-click (STORY-010 AC5).
- References: unique, not sequential, at most 1e-9 success per random guess at 100,000 reports (REQ-116), typed by people (no look-alike characters). The public report page must not show the reference (DEC-06), so it needs a separate id (UQ-10).
- No device identifiers stored with reports (REQ-122).

## Options considered

Draft storage:

| Option | Pros | Cons |
|---|---|---|
| A Server-side draft in the Django DB session, opaque cookie, photos staged on disk | Survives every navigation. No size limit. Works without JS | Personal data (description, optional email) sits in `django_session` until submit or expiry |
| B Signed cookie session | No server storage | 4 KB limit, photos impossible, the data travels in every request |
| C Hidden fields carried from step to step | Stateless | Photos must be re-uploaded; easy to lose data; large pages |
| D Browser `localStorage` | No server storage | Needs JS (breaks the no-JS baseline) |

Reference format:

| Option | Pros | Cons |
|---|---|---|
| A 12 symbols from a 32-symbol alphabet without look-alikes (`23456789ABCDEFGHJKLMNPQRSTUVWXYZ`), from `secrets`, shown `XXXX-XXXX-XXXX` | 60 bits: 1e5 / 2^60 = 8.7e-14 per guess. Easy to read aloud and type | 14 characters with dashes |
| B UUID4 | Standard | 36 characters: too long to type |
| C Sequential number + check digit | Short | Guessable (breaks REQ-116) |

## Decision

We will use **draft option A and reference option A**.

- **Draft:** stored under `session["draft"]` with the fixed structure in `contracts.md` section 10. The session cookie is the same functional cookie as for staff (`sid`, HttpOnly, SameSite=Lax). Drafts expire 24 h after creation; the worker runs `clearsessions` hourly. The draft is deleted at submit and at cancel. The privacy notice states that a functional session cookie is used (UQ-12; WP-008 content).
- **Staged photos:** processed at upload (ADR-007) and written to `/data/media/staging/<uuid>.jpg`. The draft holds only the random token and the original file name (for the thumbnail label; the name is never stored with the report). The worker deletes staging files older than 24 h.
- **Emergency check gate:** `draft["check_passed"]` is set only by answering "No". Every later step redirects to `/report/check` with "Please answer this question first." while it is false (STORY-003 AC4). Opening `/report/check` sets it back to false, so the check is asked again for every report (STORY-003 AC5).
- **Language switch during the flow:** on wizard pages the language switch is a submit button inside the step form (`name="switch_language" value="es"`). The view saves the entered fields to the draft **without** validating, sets the language, and redirects to the same step (STORY-017 AC3).
- **Idempotent submit:** each draft gets `submission_token = secrets.token_urlsafe(32)` when created. At submit, `reports.submission_token_hash = sha256(token)` is stored under a `UNIQUE` constraint. A second submit with the same token returns the existing reference instead of creating a second report (STORY-010 AC5). The worker clears the hash 24 h after submit.
- **Reference:** `reports.domain.references.new_reference()` returns 12 symbols. It is stored without dashes, shown as `XXXX-XXXX-XXXX`, and normalised on lookup (upper-case; spaces and dashes removed; anything outside the alphabet = not found) (STORY-012 AC5). It is never put in a URL, log line or public page.
- **Public id:** a separate 10-symbol id from the same alphabet (50 bits), used only in `/reports/{public_id}`. It is not a secret, but it is not derived from the reference.
- The confirmation page reads `session["last_reference"]`. Refreshing it shows the same reference; it never submits again (PRG).

## Consequences

- Positive: input is never lost, without JavaScript, with photos. Double submits are harmless.
- Negative: draft personal data lives in `django_session` for up to 24 h. It is covered by the retention matrix (data-model section 5) and by `secure_delete` (ADR-003).
- Negative: a collision on the reference or public id is extremely unlikely but possible. The service retries generation up to 5 times on an `IntegrityError` of that column.
- Follow-up: WP-003 (generators, normalisation), WP-006 (draft, gate, language switch, cancel), WP-007 (submit, token, confirmation).
