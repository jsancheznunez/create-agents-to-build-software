---
id: ADR-015
title: Testing and quality tooling (pytest, Playwright for Python, axe-core, Ruff, mypy)
status: PROPOSED
owner: software-architect
updated: 2026-12-08
links: [ARCH-001, ADR-001, ADR-002, REQ-101, REQ-110, REQ-121, REQ-131, REQ-140]
---
# ADR-015: Testing and quality tooling (pytest, Playwright for Python, axe-core, Ruff, mypy)

Approval type: **M3** (development-only dependencies). PROPOSED until the CEO approves the design.

## Context

- Every work package ships with unit and integration tests; QA adds e2e tests in step 6.
- Several NFRs are only credible with automated checks: 0 axe failures (REQ-101), staff routes deny by default (REQ-110), no personal data in public output (REQ-121), 0 missing Spanish strings (REQ-140), p95 latency (REQ-131).
- Python first, $0, OSS only.

## Options considered

| Need | Option A (chosen) | Option B | Why A |
|---|---|---|---|
| Test runner | pytest + pytest-django | Django's unittest runner | Fixtures, parametrisation, company default |
| Browser e2e | Playwright for Python | Selenium | Auto-waiting, one tool for Chromium/Firefox/WebKit, company default |
| Accessibility scan | axe-core (MPL-2.0) JS file vendored in `tests/e2e/vendor/`, injected by Playwright | pa11y (needs Node) or Lighthouse CI | No Node toolchain, no network in tests |
| Load test | A stdlib script (`concurrent.futures` + `urllib`) in `tests/perf/` | Locust | No dependency for a simple 20-user check |
| Lint / format | Ruff (including the `S` bandit rules and `S308` against `mark_safe`) | flake8 + black + bandit | One fast tool |
| Types | mypy + django-stubs | pyright | Company default; Django plugin |
| Audit | pip-audit | safety | OSS, PyPA |

## Decision

We will use **all options A**. They are dev dependencies only, pinned in `uv.lock` by WP-001.

Test layout and shared harness (WP-001 creates it; later work packages only add files):

| Path | Content | Owner |
|---|---|---|
| `tests/conftest.py` | Settings overrides (temp DB file, temp `MEDIA_ROOT`, `DEMO_MODE` on, fixed `SECRET_KEY` and HMAC key), client fixtures, `freeze_now` clock fixture | WP-001 |
| `tests/factories.py` | Plain functions that create model rows for tests (no factory library) | WP-002 |
| `tests/support/privacy.py` | `make_private_report()` seeds a report with a marker email, exact coordinates, an internal note and a hidden photo; `assert_no_private_data(text)` | WP-003 |
| `tests/support/images.py` | Generates JPEG/PNG/WebP samples with GPS EXIF and XMP, a renamed PDF, an oversized file, a decompression bomb | WP-005 |
| `tests/unit/<app>/`, `tests/integration/<app>/` | Per work package | each WP |
| `tests/e2e/` | Playwright + axe | qa-tester (step 6) |
| `tests/perf/` | REQ-131 script | qa-tester (step 6) |

Standing tests that every later package must keep green:

- `tests/integration/test_staff_routes_deny_by_default.py`: every `/staff/` URL without a session returns 302 to sign-in; admin-only URLs return 403 for a moderator.
- `tests/integration/test_i18n_coverage.py`: no empty or untranslated Spanish entry in public apps.
- `tests/integration/privacy/test_*.py`: one file per public area (lookup, browse, report page, map-points API, emails) that uses `assert_no_private_data`.
- Contract tests: the map-points JSON shape (`contracts.md` section 6) and the route table (`contracts.md` section 2: every route resolves to the documented view).

Commands (Makefile, WP-004): `make lint` (`ruff check . && ruff format --check .`), `make typecheck` (`mypy src`), `make test` (`pytest tests/unit tests/integration`), `make test-e2e`, `make audit` (`pip-audit`).

Addendum 2026-12-08 (DEVOPS-001 section 5, SECREQ-001 SR-151 to SR-155): every command is also a `scripts/devctl.py` subcommand (Windows has no `make`), and `devctl ci` chains them. Secret scan: the MIT-licensed `gitleaks` binary when installed (CI tool only, not a Python dependency; the `gitleaks-action` wrapper is not used), otherwise a stdlib regex scan. `pip-audit` fails on any known vulnerability. Tests always run on the pinned Python 3.12 through `uv run`. New standing tests: resolver-based deny-by-default with the decorator marker, grep tests (`csrf_exempt`, `|safe`/`mark_safe`, raw SQL, `innerHTML`), and the end-to-end log privacy check (WP-015).

## Consequences

- Positive: the NFRs that are easiest to break silently are guarded by tests from the first package on.
- Negative: Playwright browsers are a large download; they are only installed in the e2e CI job and on demand locally.
- Negative: mypy strictness with Django needs `django-stubs`; new code is typed, and `# type: ignore[...]` must name the error code.
