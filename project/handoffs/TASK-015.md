---
id: TASK-015
from: software-developer
to: [code-reviewer, qa-tester, documentation-specialist]
branch: incident-app-work
status: IN_REVIEW
---
## What changed

| File | Change |
|---|---|
| `src/incident_reporting/demo/dataset.py` | Pure, deterministic plan of 40 fictional reports (12 categories, EN and ES, 8 SUBMITTED, 2+ REJECTED incl. one DUPLICATE, 13 APPROVED, 6 IN_PROGRESS, 6 RESOLVED, CLOSED incl. official-channel), landmarks inside the county, 2 reports at `cutoff + 10 days`, `--include-expired` extras |
| `src/incident_reporting/demo/images.py` | Generated abstract PNG ("Demo photo", shapes only) |
| `src/incident_reporting/demo/seeder.py` | Uses `submit_report`, `approve_report`, `reject_report`, `decide_photo`, `process_image_bytes`, `staff.services.accounts.create_account`. IN_PROGRESS, RESOLVED, CLOSED are set in the domain layer here (transition table checked, conditional UPDATE, one audit event) because WP-013 is not built. Idempotent by a fixed submission token per report. Clock injected for every timestamp |
| `src/incident_reporting/demo/management/commands/seed_demo.py` | Real command: `--if-empty`, `--perf N`, `--include-expired`; refuses unless `DEMO_MODE=true` |
| `src/incident_reporting/staff/services/accounts.py` | `create_account(..., source=None)`: tag stored in the CREATED event (`seed_demo`, SEC-013) |
| `src/incident_reporting/wizard/locale/es/LC_MESSAGES/django.{po,mo}` | Spanish wizard catalogue (98 entries from ui-spec ES strings), compiled |
| `src/incident_reporting/core/static/core/vendor/leaflet-1.9.4/leaflet.js` | Removed the dangling `sourceMappingURL` line (TASK-004 change request) |
| `tests/integration/demo/test_seed_demo.py` | 9 tests (below). `tests/integration/core/test_commands.py`: the "stub says not built yet" test now checks the real command |

Demo accounts: 1 admin and 2 moderators; emails and generated passwords come from `DATA_DIR/demo-credentials.txt` (written by bootstrap). No fixed password; passwords are never printed or logged (only `staff_id`). Show them with `python -m incident_reporting show_demo_credentials` (`devctl credentials`).

## How to run / test it

```
python3 scripts/devctl.py local                  # no Docker: migrate, seed, serve on 127.0.0.1:8000
python3 -m incident_reporting seed_demo --if-empty   # needs the usual env and DEMO_MODE=true
python3 -m pytest -q tests/integration/demo
```

## Tests (STORY-035)

AC1 coverage (40+ reports, 12 categories, status counts, photos), AC2 accounts sign-in capable with generated passwords and not in stdout, AC3 no phone-like or email text, emails only on `example.org`; idempotency and `--if-empty`; 2+ old reports survive `process_retention_batch` with no change; `--include-expired` then handled by retention; `--perf 25`; refusal without `DEMO_MODE`; clear error without credentials.

## Commands run and results (host Python 3.13)

- `python3 -m pytest -q`: 1600 passed, 1 skipped
- `python3 -m ruff check .`: All checks passed
- `python3 -m ruff format --check .`: 283 files already formatted
- `python3 -m mypy src`: no issues found in 168 source files
- `compile_catalogues` and `check_translations --strict` (settings_test): compiled 5 catalogues, "0 untranslated entries"
- Real run of `devctl local` on a fresh data dir: see TASK-004 hand-off update (all four pages 200).

## Contracts or schemas touched

None. `create_account` gained an optional keyword.

## Known limitations and follow-ups

- Not done (out of the assigned scope): `tests/integration/test_no_stubs_left.py` (needs WP-013 and others) and `tests/integration/privacy/test_logs_end_to_end.py` (SR-125 harness), both listed under WP-015 in work-packages.md. Perf timing of `--perf 1000` was not measured (25 tested).
- When WP-013 lands, the direct status changes in `seeder._change_status` should switch to its service.
- Spanish text is a design-team draft that needs native-speaker review (UQ-03). Notifications still have no es catalogue (skipped test).
- `ALLOWED_HOSTS`, `seed_demo` coupling to `bootstrap` credentials: the seed fails with a clear message if bootstrap did not run.
