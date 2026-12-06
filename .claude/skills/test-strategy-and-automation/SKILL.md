---
name: test-strategy-and-automation
description: The company testing strategy - test pyramid, mapping acceptance criteria to tests, unit/integration/component/e2e patterns, Playwright for end-to-end tests, test data and flaky-test rules. Use when writing, planning or reviewing automated tests.
---

# Test strategy and automation

## The pyramid and who owns each layer

| Layer | Purpose | Owner | Location | Speed |
|---|---|---|---|---|
| Unit | Logic in isolation | software-developer | `tests/unit/` | ms |
| Integration / API | Modules + real DB/HTTP | software-developer | `tests/integration/` | s |
| Component (UI) | One component's behaviour | software-developer | `tests/unit/web/` or colocated | ms-s |
| End-to-end / acceptance | User journeys against the running app, mapped to ACs | qa-tester | `tests/e2e/` | s-min |

Aim for many unit tests, fewer integration tests and a focused set of e2e tests that cover every acceptance criterion and the critical journeys.

## Default tooling

- **Python:** pytest, with fixtures, `parametrize` and `tmp_path`. Use `unittest` when the project must use only the standard library. Measure coverage with `coverage.py` or `pytest-cov`.
- **E2E:** Playwright for Python (`pytest-playwright`) for web UIs, or `subprocess`-driven tests for CLIs.
- **TypeScript frontends only:** Vitest with Testing Library.

## Mapping acceptance criteria to tests

Name tests so the mapping is obvious:

```python
def test_story_004_ac2_unknown_email_shows_same_confirmation(page): ...
```

QA keeps a traceability table in the QA report: `AC -> test name -> result`.

## Writing good tests

- **Arrange / Act / Assert**, one behaviour per test, with a descriptive name.
- Test behaviour through public interfaces, not private internals.
- Make tests deterministic: no real network, fixed clocks and seeds, isolated data (each test creates what it needs).
- Mock at system boundaries (external APIs, email, payments), not your own modules.
- A test that cannot fail is worse than no test. Check that it fails when the code is broken.

## Playwright e2e conventions

- Use role-based locators (`getByRole`, `getByLabel`, `getByText`) and avoid CSS or XPath selectors.
- Rely on web-first assertions (`await expect(locator).toBeVisible()`). Never use fixed `waitForTimeout` sleeps.
- Seed state through the API or DB fixtures, not long UI click paths. Reuse the auth state across tests.
- Run headless in CI with `--trace off` (turn traces on only to debug a failure). Screenshots are taken on failure.

## Coverage and quality bar

- Every AC has at least one automated test. Every fixed bug gets a regression test.
- Coverage is a signal, not a goal. Target around 80% line coverage for domain and service code, and no untested critical paths.

## Flaky tests

A flaky test is a bug. Quarantine it only with a tracked `BUG-###`, find the root cause (timing, shared state, order dependence) and fix it. **Never** delete or skip a failing test to get a green build.
