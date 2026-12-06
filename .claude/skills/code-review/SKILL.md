---
name: code-review
description: How to review a change - the review checklist (scope, correctness, contracts, security, tests, readability, performance), severity labels, the verdict file format, and the two-round limit. Use when reviewing a diff, branch or pull request.
---

# Code review

## Prepare

1. Read the task, the story ACs, the hand-off note and the relevant ADRs and contracts.
2. Get the diff: `git diff main...<branch>` (or the PR). Read the whole change, not just the hunks: open the touched files for context.
3. Run the checks yourself if you can (lint, type check, tests) and note the results.

## Checklist

| # | Area | Questions |
|---|---|---|
| 1 | Scope | Does it implement the ACs, and only them? Any unrelated changes? |
| 2 | Correctness | Logic errors, off-by-one, null/undefined, race conditions, wrong edge-case handling? |
| 3 | Contracts and architecture | Does it match the OpenAPI/types and the ADRs? Are module boundaries respected? Any unapproved new dependencies? |
| 4 | Security | Input validation, object-level authz, injection, XSS, secrets, unsafe defaults? (See the secure-coding skill.) |
| 5 | Tests | Do meaningful tests cover the ACs and edge cases? Would they fail if the code were wrong? |
| 6 | Errors and logging | Errors handled and mapped correctly, nothing swallowed, no PII in logs? |
| 7 | Readability | Clear names, small functions, no dead code, comments explain why? |
| 8 | Performance | N+1 queries, unbounded loops or lists, sync I/O on hot paths, missing indexes? |
| 9 | Ops | Config via env, migrations reversible, backwards compatible? |

## Severity labels

- **BLOCKER:** must fix before merge (bug, security issue, contract break, missing tests for an AC).
- **MAJOR:** should fix now. It can be deferred only with a tracked task.
- **MINOR / NIT:** optional improvement.

Every finding states `path:line`, the problem, **why** it matters and a concrete suggested fix.

## Verdict file (`project/reviews/<branch-or-TASK-id>.md`)

```markdown
---
id: TASK-031
branch: feat/TASK-031-login-form
reviewer: code-reviewer
verdict: APPROVE | REQUEST_CHANGES
round: 1
---
## Summary
## Findings
| Severity | Location | Issue | Suggested fix |
## Checks run
lint OK, typecheck OK, tests 58 passed
## Contract / ADR compliance: yes | no (details)
```

## Rules

- Review the code, not the author. Be specific and kind.
- APPROVE when no BLOCKER or MAJOR findings remain.
- Do **not** fix the code yourself. The author fixes it, which keeps the review independent.
- If round 2 still has BLOCKERs, escalate to software-architect or project-manager instead of starting round 3.
