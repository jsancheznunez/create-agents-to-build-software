---
name: exploratory-and-regression-testing
description: Risk-based test planning, exploratory testing charters and heuristics, regression suites, security and accessibility smoke checks, and the QA report format. Use when planning QA for a story or release, exploring a feature for defects, or reporting test results.
---

# Exploratory and regression testing

## Risk-based test plan (`project/qa/test-plan.md`)

For each story or feature, score **likelihood x impact** (1-3 each) and test the highest risk first.

| Feature | Risk drivers | L | I | Score | Approach |
|---|---|---|---|---|---|
| Payment | money, external API, new code | 3 | 3 | 9 | e2e + exploratory + negative tests |

## Exploratory charters

Format: *Explore* <target> *with* <resources/techniques> *to discover* <risk>. Time-box each charter (e.g. 30 minutes of agent effort) and record notes, bugs and questions.

Heuristics to apply:

- **Boundaries:** 0, 1, max, max+1, empty, very long, unicode, emoji, RTL text.
- **Inputs:** invalid formats, injection strings (`' OR 1=1 --`, `<script>`), whitespace, leading zeros.
- **State:** refresh, back button, double submit, two tabs, expired session, concurrent edits.
- **Permissions:** logged out, another user's ids (IDOR), lower role.
- **Environment:** slow network, offline, small screen, keyboard only, zoom 200%.
- **Data:** none, one, many (pagination), deleted or archived references.

## Regression

- The regression suite is the automated tests (unit, integration and e2e), plus a short **smoke checklist** for the critical journeys.
- Before every release, run the full suite from a clean checkout and the smoke checklist on the built app.

## Smoke checks per release

- **Security:** dependency audit, secret scan, authz spot checks (IDOR, missing auth on new endpoints), security headers present.
- **Accessibility:** keyboard navigation, focus visible, labels, contrast on new screens (see the accessibility-wcag skill).
- **Install:** the documented installation guide works from scratch.

## QA report (`project/qa/reports/<STORY-id or release>.md`)

```markdown
---
id: QA-STORY-004
scope: STORY-004            # or release 1.2.0
result: PASS | FAIL
tester: qa-tester
build: <branch/commit>
---
## Acceptance criteria
| AC | Test | Result | Evidence |
## Exploratory findings
## Bugs filed
| Bug | Severity | Status |
## Regression & smoke
unit 120/120, integration 34/34, e2e 18/18; security smoke OK; a11y smoke 1 issue (BUG-012)
## Recommendation
Release / do not release, and why.
```

PASS requires every AC to pass, no open S1 bugs, and no open S2 bugs unless the human accepted the risk.
