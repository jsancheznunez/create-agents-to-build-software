---
id: ADR-006
title: Server-side report drafts, submission tokens, reference numbers and public ids
status: PROPOSED
owner: software-architect
updated: 2026-12-08
links: [ARCH-001, DATA-001, TM-001, SECREQ-001, SEC-006, SEC-010, DBREV-001, ADR-005, ADR-007, ADR-008, STORY-003, STORY-010, STORY-012, STORY-017, REQ-116, REQ-122, UQ-10, UQ-12]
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

- **Draft:** stored under `session["draft"]` with the fixed structure in `contracts.md` section 10. The session cookie is the same functional cookie as for staff (`sid`, HttpOnly, SameSite=Lax, JSON serializer). The wizard **discards a draft when `now > draft.created_at + 24 h`**, whatever the session's sliding expiry (Django resets `expire_date` on each save; SEC-010, SR-056). The worker runs `clearsessions` hourly, so a draft row is gone within about 25 h. The draft is deleted at submit and at cancel. The privacy notice states that a functional session cookie is used (UQ-12; WP-008 content).
- **Draft creation is throttled:** creating a new draft counts against the `DRAFT` scope (`DRAFT_LIMIT_PER_HOUR`, default 60 per network, ADR-008). Over the limit, `/report/check` answers 429 with `review.limit` and creates nothing (SEC-010).
- **Staged photos:** processed at upload (ADR-007) and written to `/data/media/staging/<token>.jpg`, where the token is `uuid4().hex` (32 lower-case hex). The draft holds only the token and the original file name (for the thumbnail label; never stored with the report). **Every client-supplied token** (`remove_photo`, `/report/photos/<token>`) must match `^[0-9a-f]{32}$` **and** be in `session["draft"]["photos"]` before any file-system call; `photos.storage` builds paths only from validated hex and asserts the resolved path is inside its root (SEC-006, SR-096). The worker deletes staging files older than 24 h.
- **Emergency check gate:** `draft["check_passed"]` is set only by answering "No". Every later step redirects to `/report/check` with "Please answer this question first." while it is false (STORY-003 AC4). Opening `/report/check` sets it back to false, so the check is asked again for every report (STORY-003 AC5).
- **Language switch during the flow:** on wizard pages the language switch is a submit button inside the step form (`name="switch_language" value="es"`). The view saves the entered fields to the draft **without** validating, sets the language, and redirects to the same step (STORY-017 AC3).
- **Idempotent submit:** each draft gets `submission_token = secrets.token_urlsafe(32)` when created. At submit, `reports.submission_token_hash = sha256(token)` is stored under a `UNIQUE` constraint. A second submit with the same token returns the existing reference instead of creating a second report (STORY-010 AC5). The worker clears the hash 24 h after submit.
- **Reference:** `reports.domain.references.new_reference()` returns 12 symbols from `secrets`, always, also in `seed_demo` (a seeded generator would make demo references guessable; DBREV-001 S-4). It is stored without dashes, shown as `XXXX-XXXX-XXXX`, and normalised on lookup (upper-case; spaces and dashes removed; anything outside the alphabet = not found) (STORY-012 AC5). It is never put in a URL, a log line (the log scrubber also masks the pattern, SR-121), a CSV export or a public page.
- **Reference at rest:** stored in plain text (a bearer secret). Accepted for the local prototype; before any real use, store an HMAC and show the reference only once (DBREV-001 R-4, listed under risk R10).
- **Public id:** a separate 10-symbol id from the same alphabet (50 bits), used only in `/reports/{public_id}`. It is not a secret, but it is not derived from the reference.
- The confirmation page reads `session["last_reference"]`. Refreshing it shows the same reference; it never submits again (PRG).

## Consequences

- Positive: input is never lost, without JavaScript, with photos. Double submits are harmless.
- Negative: draft personal data lives in `django_session` for up to about 25 h. It is covered by the retention matrix (data-model section 5) and by `secure_delete` (ADR-003). Accepted for the prototype (TM-001 T15).
- Negative: a collision on the reference or public id is extremely unlikely but possible. The service retries generation up to 5 times on an `IntegrityError` of that column.
- Follow-up: WP-003 (generators, normalisation), WP-006 (draft, gate, language switch, cancel), WP-007 (submit, token, confirmation).
