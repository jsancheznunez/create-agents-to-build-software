---
name: bug-triage
description: Bug reporting template, severity and priority scale, routing bugs to an owner, fix verification and closure. Use when finding, filing, prioritising or fixing a bug.
---

# Bug triage

## Bug report (`project/qa/bugs/BUG-###.md`)

```markdown
---
id: BUG-007
title: Reset link accepted after expiry
status: DRAFT          # DRAFT -> APPROVED (triaged) -> IN_PROGRESS -> DONE (verified) | REJECTED
severity: S2
priority: P1
owner: software-developer
links: [STORY-004, AC3]
found_in: <branch or commit>
---
## Steps to reproduce
1. ...
## Expected
## Actual
## Evidence (test name, log excerpt, screenshot path)
## Environment
```

## Severity (impact)

| Level | Meaning | Example |
|---|---|---|
| S1 Critical | Data loss, security hole, app unusable, no workaround | Anyone can read other users' data |
| S2 Major | Core feature broken, or a workaround is painful | Checkout fails for some cards |
| S3 Minor | Non-core feature or cosmetic with functional impact | Sorting wrong in an admin table |
| S4 Trivial | Cosmetic | Typo, 2px misalignment |

Priority (P0-P2) is the order of fixing. The project-manager decides it, usually in line with severity.

## Routing

| Area | Owner |
|---|---|
| App logic, UI, API | software-developer |
| Schema, queries, migrations | database-engineer |
| Build, deploy, environment | devops-engineer |
| Security vulnerability | security-engineer (assesses) -> software-developer (fixes) |
| Docs wrong or missing | documentation-specialist |
| Requirement unclear or contradictory | business-analyst |

## Fix and verify

1. Write a failing test that reproduces the bug, then fix it.
2. Name the bug id in the commit: `fix(auth): reject expired reset tokens (BUG-007)`.
3. QA re-runs the reproduction and regression tests, then sets the status to DONE. Only QA closes bugs.
4. S1 bugs block the release. S2 bugs block it unless the human accepts the risk.
