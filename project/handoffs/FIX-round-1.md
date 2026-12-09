---
id: FIX-round-1
from: software-developer
to: [code-reviewer, qa-tester]
branch: incident-app-work
status: IN_REVIEW
---
## What changed
| Item | Change | Test |
|---|---|---|
| BUG-002 | `staff/urls.py`: `GET /staff` redirects (302) to `/staff/`. Same route name `home` as `staff/`, so the documented route set and `reverse("staff:home")` are unchanged | `tests/integration/staff/test_fix_round_1.py::test_bug_002_*` |
| SEC-021 | `PHOTO_CONCURRENCY` default 2 to 1, `PHOTO_MAX_PIXELS` default 50 MP to 20 MP (`config/env.py`, `.env.example`, contract section on settings). The cap applies to every format, JPEG included | `tests/unit/photos/test_processing.py` (asserts 20 MP) |
| SEC-017 | `.gitignore`: `run*.json`, `run*.err` (`ceo-instruction.txt` left alone) | none |
| CR-06 | `account_list` has `@require_safe` (GET/HEAD only; non-admins still get 403 first) | `test_cr_06_*` |
| CR-07 | TASK-006-007 handoff: draft expiry is 24 h (`DRAFT_MAX_AGE`) | none (text) |
| CR-02 | Retention failure message no longer says "Nothing was changed"; it says the run stopped part way, some reports may be processed, run again | `tests/integration/retention/test_views.py` |
| CR-01 | `get_published` counts only published duplicates | `test_public_selectors.py` (rejected duplicate no longer counted) |

## How to run / test it
`python3 -m pytest -q`, `python3 -m ruff check src tests/integration tests/unit`, `python3 -m ruff format --check src tests/integration tests/unit`, `python3 -m mypy src`.

## Contracts or schemas touched
`project/architecture/contracts.md` settings table: new defaults for `PHOTO_MAX_PIXELS` and `PHOTO_CONCURRENCY`, as instructed by the PM. ADR-007 and SR-094/SR-101 still quote 50 MP / 2: architect to align. `project/design/wireframes.md` still has the old failure text: ux-ui-designer to align.

## Known limitations and follow-ups
- `ruff check .` and `ruff format --check .` report errors only in `tests/e2e/test_acceptance_round1.py` (QA-owned, not touched).
- `PHOTO_CONCURRENCY=1` is per process; several workers multiply the memory use.
