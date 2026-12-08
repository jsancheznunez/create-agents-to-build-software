---
id: TASK-001
from: software-developer
to: [code-reviewer, qa-tester]
branch: incident-app-work (local; no feat/ branch created, PM instruction)
status: IN_REVIEW
---
## What changed
WP-001 parts A and B (project skeleton, shell, i18n, test harness).

- Part A (from the cut-off run, verified and kept): `pyproject.toml`, lock files, `manage.py`, `Dockerfile`, `compose.yaml`, `Makefile`, `.env.example`; `config/` (env validation, secrets fallback, start-up guards, settings), `bootstrap.py`; every app skeleton with the full route table and `@stub_view` stubs; `StaffUser` model and migration `0001`; decorators; middleware (body size, request id, security headers and CSP, staff English, staff area switch); converters; JSON logging with scrubbing; `/healthz`, `/readyz`; error handlers; `show_demo_credentials`; test harness and standing integration tests.
- Part B (this run): `core/templates/core/base.html`, `base_staff.html`, `base_error.html` (error pages pick the staff or public shell by path); components in `core/templates/core/components/` (EmergencyBanner, SkipLink, SiteHeader, StaffHeader, LanguageSwitch, IndependenceNotice, SiteFooter with DemoLabel, Button, field, RadioGroup, HintBlock, ErrorSummary, Alert, StatusChip, Disclaimer, OfficialChannelBox, HistoryList, Pagination, DataTable, ConfirmPage); `static/core/css/app.css` (tokens from ui-spec 2, component styles); `enhance.js` (counters, copy, disable on submit, focus error summary); `map-base.js`; `core/formats/{en,es}`; Spanish catalogue `core/locale/es` (`django.po` and compiled `django.mo`); `staff_nav` context processor (hides stub links); `check_translations [--strict]` and `compile_catalogues` commands, with `core/catalogue.py` (stdlib `.po` reader and `.mo` writer, because `msgfmt` is not installed); shell tests `tests/integration/core/test_shell.py`, `test_check_translations.py`.

## How to run / test it
Run each as its own command (host Python 3.13, ISS-006):
`python3 -m pytest -q`, `python3 -m ruff check .`, `python3 -m ruff format --check .`, `python3 -m mypy src`.
After editing `core/locale/es/.../django.po`, regenerate the `.mo` with `manage.py compile_catalogues` (a test fails when the `.mo` is stale).

## Contracts or schemas touched
None. (`staff` migration `0001` as specified by WP-001.)

## Stubs and known limitations
- **Leaflet 1.9.4 is NOT vendored.** The sandbox refused the download (command requires approval). `core/static/core/vendor/leaflet-1.9.4/README.md` lists the three steps. SR-153 (licence and SHA-256 record) stays open until done. Map pages must work without it (typed location fallback).
- Site texts from `catalog.selectors` are not wired into the shell: the banner and notice use built-in translated text (the ui-spec fallback). WP-003/WP-019 can add the DB override.
- Spanish is a design-team draft (UQ-03), needs native review. Only the `core` catalogue exists; other apps' catalogues come with their packages (their coverage tests skip until then).
- The location-picker JS (`location-picker.js`) belongs to WP-006. Docker and compose are stubs for WP-004 (Docker not run here).
- Tests ran on Python 3.13, not the pinned 3.12 (ISS-006). `uv` unavailable, so `uv.lock` is replaced by `requirements*.lock` from part A.
- `manage.py check` without `SECRET_KEY` fails by design (start-up guard); tests use `settings_test`.
- Staff menu items are hidden while their views are stubs, so the staff header is empty in WP-001.
