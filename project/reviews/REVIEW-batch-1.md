---
id: REVIEW-batch-1
title: Batched risk-focused code review of the incident-reporting prototype build
status: DONE
owner: code-reviewer
updated: 2026-12-09
links: [TASK-001, TASK-002, TASK-003, TASK-004, TASK-005, TASK-006, TASK-007, TASK-008, TASK-009, TASK-010, TASK-011, TASK-012, TASK-014, TASK-015, ISS-008]
branch: incident-app-work (HEAD 1a85a5d)
reviewer: code-reviewer
verdict: APPROVE
round: 1
---

## Summary

**Verdict: APPROVE.** No S1 (BLOCKER) or S2 (MAJOR) findings. There are 8 S3 (MINOR/NIT) findings, listed below. None of them blocks QA.

This was a risk-focused review, as the PM asked. It was not a line-by-line read of the whole branch. I read the risk areas in full: the privacy firewall, photo serving and the photo pipeline, authz, sessions, the wizard submit, moderation, and retention. I skimmed the rest. The privacy design is strong. Public reads go only through `reports.selectors.public` with explicit `values()` columns, and photo access is decided in one query. A privacy marker harness covers the public pages. Optimistic concurrency is ABA-safe. Anonymisation is enforced by a DB CHECK (C8) as well as by the service.

## Checks run (host Python 3.13, ISS-006)

| Command | Result |
|---|---|
| `python3 -m pytest -q` | **1600 passed, 1 skipped** (skipped: notifications `es` catalogue, out of scope) in 53 s |
| `python3 -m ruff check .` | All checks passed |
| `python3 -m mypy src` | No issues found in 168 source files |

## Findings

| ID | Sev | Location | Problem and why it matters | Suggested fix |
|---|---|---|---|---|
| CR-01 | S3 | `src/incident_reporting/reports/selectors/public.py:284` | The public page shows `duplicates_count`, counted over **all** reports whose `duplicate_of` is this one. That includes REJECTED (never published) duplicates, so the public page reveals how many unpublished reports exist about the same issue. No content leaks, only a count. Contract 9.x names the field but not the rule. | Ask the architect to confirm the rule. Either keep it and document it in contracts 7.1, or count only published rows (`status__in=_PUBLISHED_CODES`). |
| CR-02 | S3 | `src/incident_reporting/retention/views.py:31` and `:75-77` | `FAILED_MESSAGE` says "Nothing was changed." But `run_retention` commits each batch separately (`reports/services/retention.py:56`), so batches done before the error stay applied. Telling an admin that nothing changed after a failed data-deletion run is wrong. | Reword it, e.g. "The retention run stopped with an error. Reports already processed stay processed; see the last runs below." Optionally show the partial counts from the FAILED run row. |
| CR-03 | S3 | `src/incident_reporting/retention/services.py:56-58` | A RUNNING row older than 1 h is marked FAILED by the next start, even if that run is still going (a slow first run on a big DB). Two runs then work at the same time. Data stays safe: IMMEDIATE transactions and the repeated predicates prevent double work. But the first run's `_finish` later overwrites the row with OK, so the run log is misleading. | Prototype-acceptable. Either refresh a `heartbeat_at` (or `started_at`) on each batch and test staleness against it, or record this as a known limitation in ADR-013. |
| CR-04 | S3 | `src/incident_reporting/wizard/views_review.py:282-290`, `:371` | `_staged()` silently drops draft photos whose staged file is gone (worker purge after 24 h, or a disk issue). The report is then stored without them, and the reporter only sees photos missing on the review page. | When `len(_staged(draft)) < len(draft["photos"])`, prune the draft and show a review-page message ("A photo expired; add it again"). Or redirect to details with that message. |
| CR-05 | S3 | `src/incident_reporting/photos/services.py:244`, `photos/storage.py:291-293` | `staging_bytes()` stats every staged file on every upload. That is O(staged files), and the quota check is check-then-write (two parallel uploads can both pass). It is bounded by the 24 h purge and `PHOTO_CONCURRENCY`, so the risk is low. | Fine for the prototype. Note it in the technical docs. For production, keep a running counter or accept the overshoot of at most `PHOTO_CONCURRENCY` files. |
| CR-06 | S3 | `src/incident_reporting/staff/views_accounts.py:100-101` | `account_list` has `@admin_required` but no method decorator, so POST and other methods render the list. Every other view in the branch restricts its methods. Harmless, but inconsistent with deny-by-default. | Add `@require_safe`. |
| CR-07 | S3 | `project/handoffs/TASK-006-007.md` ("2 h expiry") vs `src/incident_reporting/reports/domain/rules.py:24` | The hand-off says the draft expires after 2 h. The code and contract section 10 say 24 h. The code is right and the documentation is wrong. QA and the docs may test or document the wrong value. | Software-developer: correct the hand-off note. Documentation-specialist: use 24 h. |
| CR-08 | S3 (observation) | Scope, ISS-008 (stubs in `moderation/views_edit.py`, `views_status.py`, `views_teamwork.py`) | Because WP-013 is deferred, a **published** report whose text later turns out to contain personal data cannot be redacted or unpublished in the UI. Only its photos can be hidden. This is accepted scope (ISS-008), but it is a privacy consequence, not only a feature gap. | PM: state it explicitly in the step-9 final report as a privacy limitation of the prototype. The stubs correctly return 501 behind `@staff_required`. |

Not raised as findings (checked, OK or by design): `location_text` is shown on the public page until anonymisation, as contracts 7.1 and ADR-013 R-1 intend. A rejected duplicate may point to any existing report, and the lookup links only to a published original (contract 5). The seeder sets IN_PROGRESS/RESOLVED/CLOSED directly in `demo/seeder.py:131` without the `status_changed_at` check. That is tracked in the TASK-015 hand-off for when WP-013 lands, and it only runs under `DEMO_MODE`.

## What I checked

| Area | What | Result |
|---|---|---|
| Privacy: public views | `reports/selectors/public.py` (explicit `values()` columns, published-only filters, rounded point only, `location_text` suppressed when anonymised, duplicate link only to published originals), `browse/views.py`, `browse/api.py`, `browse/templates/browse/report.html`, `browse-map.js` (DOM nodes and `textContent`, URL pattern check), `pages/views_lookup.py` (POST-only, throttle before read, same 404 for unknown and deleted) | OK. CR-01 |
| Privacy: photos | `photos/selectors.public_file` (APPROVED, published, not anonymised, in one query), `photos/views.py` headers (nosniff, inline, CORP, no-cache/no-store), the report page skips photos when anonymised | OK |
| Upload handling | `photos/upload.py` (streamed total cap with StopUpload, per-file SkipFile, memory-only handlers in settings), `photos/processing.py` (format allow-list, pixel check before decode, verify then re-open, frame 0, `exif_transpose`, new JPEG with `info` cleared, semaphore), `photos/storage.py` (hex-only tokens, `KEY_RE`, `resolve().is_relative_to(root)`, O_EXCL, 0640), `wizard.draft.owned_token` for draft thumbnails | OK. CR-05 |
| AuthZ | `staff/decorators.py` (active StaffUser, admin role check with logging, session flush for a deactivated user), every `/staff/` view decorated (grep of all views plus the standing `test_staff_routes_deny_by_default.py`), admin-only on accounts, retention, categories and settings | OK. CR-06 |
| Sessions and sign-in | `staff/middleware.py` (idle and absolute limits, missing clocks = expired), `staff/services/auth.py` (dummy hash, throttle and lock order, `login()` rotates the key), `views_auth.safe_next` (only `/staff/` paths, same host, no backslash), `session-warning.js` (extends only on click) | OK |
| CSRF and methods | `CsrfViewMiddleware` active, no `csrf_exempt` anywhere, cookies HttpOnly and SameSite=Lax, every state change is `require_POST` or a GET/POST form; no `mark_safe`, no `|safe` and no raw SQL outside `config/database.py` | OK |
| Wizard submit | `wizard/views_review.submit` (honeypot and minimum time, then throttle, then service), `reports/services/submission.py` (server-side re-validation, one atomic block, idempotent by token hash, IntegrityError race handled), files moved on commit | OK. CR-04 |
| Lifecycle and concurrency | `reports/services/moderation.py` (expected status and `status_changed_at` in a conditional UPDATE, ABA test, C3 mapped to `PublishPreconditionFailed`, events in the same transaction, signals on commit), `forms_review.py` (only its own fields read), the same `form_timestamp` used by the template and the tests | OK |
| Retention | `reports/services/retention.py` (predicates repeated on the write, `location_text`/email/lat/lng nulled, notes and photo rows removed, files removed on commit, event with actor System), CHECK C8 backs it up, `retention/services.py` overlap guard, tests assert `location_text is None` | OK. CR-02, CR-03 |
| Shell on every page | All 27 page templates extend `core/base.html` (directly or through `base_staff` / `wizard/base` / `base_error`). It includes the emergency banner and the independence notice, and the footer has the 911 line, the independence line and the demo label (`demo_mode`). The body-size 413 page uses `render_error_page` | OK |
| Tests (skim) | Privacy marker harness (`tests/support/privacy.py`), photo serving and privacy, concurrency (409 naming the first moderator, ABA, stale form), retention (`location_text`, residue), processing (metadata really present in the samples, then absent in the output) | Assertions are specific and would fail if the code were wrong |

Not reviewed in depth (budget): Docker and compose files (never run, see the TASK-004 hand-off), the i18n catalogues, CSS, `geo` polygon tooling, `core/throttle.py` internals beyond `network_of`, housekeeping tasks other than retention, and the demo dataset contents.

## Contract / ADR compliance

Yes for the routes checked (contracts 2.1, 2.2, 4.3 to 4.6, 5, 6, 7.1, 7.2, 9.4, 9.5, 10). The deviations noted in the hand-offs are additive (the `expired=1` flag, `create_account(source=)`, `record_event(now=)`, shortened index names). Stub routes for WP-013 and the SHOULD packages return 501 behind the correct decorators (ISS-008).
