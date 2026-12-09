---
id: QA-ROUND-2
scope: re-test of FIX-round-1 (BUG-002, CR-01, CR-02, CR-06, SEC-021) plus the full gate
result: PASS_WITH_OPEN_S3
tester: qa-tester
build: incident-app-work working tree, 2026-12-09
---
## Gate (each run as a single command in this task)

| Command | Result |
|---|---|
| `python3 -m pytest -q` | 1603 passed, 1 skipped (notifications es catalogue, known) |
| `python3 -m ruff check .` | All checks passed |
| `python3 -m ruff format --check .` | 288 files already formatted |
| `python3 -m mypy src` | no issues in 168 source files |

QA-owned lint fixed: `tests/e2e/test_acceptance_round1.py` formatted and the two PT018 assertions split. No assertion was removed or weakened.

## Fix verification (`tests/e2e/test_acceptance_round2.py`, 7 tests, all passed)

| Item | Test | Result |
|---|---|---|
| BUG-002 `/staff` redirects | `test_bug_002_*` (2): 302 to `/staff/`, anonymous goes on to sign-in, signed-in moderator lands on the queue | PASS, bug CLOSED |
| CR-06 `account_list` GET-only | `test_cr_06_*`: moderator POST 403 first; admin GET 200; POST, PUT, PATCH, DELETE 405 | PASS |
| CR-01 duplicates count | `test_cr_01_*`: public page shows "1 duplicate report(s) linked" with one closed-duplicate and one rejected-duplicate | PASS |
| CR-02 retention message | `test_cr_02_*`: failed run gives 500, no "Nothing was changed", says "stopped part way" and "Run it again" | PASS |
| SEC-021 defaults | `test_sec_021_*` (2): `load_config` default `PHOTO_CONCURRENCY` 1 and `PHOTO_MAX_PIXELS` 20,000,000; `Image.MAX_IMAGE_PIXELS` equals the setting | PASS (config level). A real 20 MP+ image upload was not run here; developer unit tests cover it |
| SEC-017, CR-07 | text and `.gitignore` only, not tested | not verified |

## Bugs

| Bug | Severity | Status |
|---|---|---|
| BUG-001 text-only location dead end | S3 | OPEN, accepted limitation (ISS-009) |
| BUG-002 `/staff` 404 | S4 | DONE (closed this round) |

No open S1 or S2 bugs.

## Unverified items (no evidence from any run)

- Browser, JavaScript and accessibility: Playwright is not installed. Map widget, geolocation, sticky banner at 320 px, focus order and visibility, contrast, 200% zoom, screen reader announcements, axe scans.
- Docker image build and container run.
- Python 3.12 (runs were on 3.13).
- Spanish copy quality review by a human speaker (only presence of catalogue entries is tested).
- Retention failure text is checked with a mocked service error, not a real mid-run database failure.
- Documents still quoting old values (ADR-007 50 MP/2, wireframe failure text): architect and ux-ui-designer to align, not QA scope.

## Recommendation
Ready for step 8 from the functional side: every fixed item passed, no open S1/S2. The unverified list above is the CEO's call to accept or have covered before release.
