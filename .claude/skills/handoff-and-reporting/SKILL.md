---
name: handoff-and-reporting
description: How employees pass work to each other - the delegation message template, hand-off notes, and the mandatory final report format (STATUS / SUMMARY / ARTIFACTS / OPEN ISSUES / NEXT). Use when delegating, finishing a task, or writing a hand-off.
---

# Hand-offs and reporting

Subagents start with an empty conversation and return only their final message. Good hand-offs are the difference between a team and fourteen strangers.

## 1. Delegation message (when you assign work to another agent)

Make it self-contained. The receiver cannot see your conversation.

```text
ROLE TASK: <one line, imperative>
WHY: <the goal this serves, one or two lines>
CONTEXT FILES: <paths to read first, most important first>
INPUT ARTIFACTS: <ids: STORY-004, ADR-002 ...>
DELIVERABLES: <exact paths to create or update>
CONSTRAINTS: <branch, files you may touch, things not to change, deadline/turn budget>
DEFINITION OF DONE: <checks that must pass>
RETURN: final report in the standard format
```

## 2. Hand-off note (when your work feeds someone else)

Path: `project/handoffs/<TASK-id>.md`

```markdown
---
id: TASK-031
from: software-developer
to: [code-reviewer, qa-tester]
branch: feat/TASK-031-login-form
status: IN_REVIEW
---
## What changed
## How to run / test it
## Contracts or schemas touched (should be none unless approved)
## Known limitations and follow-ups
```

## 3. Final report (every agent, every time)

End every task with this block and nothing after it:

```text
STATUS: DONE | BLOCKED | NEEDS_DECISION
SUMMARY: <=200 words: what you did and what you found
ARTIFACTS: path/one.md, path/two.ts (created or changed)
OPEN ISSUES: <risks, unanswered questions, assumptions made>
NEXT: <agent-name> - <suggested next task>   (or "none")
```

- **DONE:** the Definition of Done is met. Say how you verified it, e.g. "tests: 42 passed".
- **BLOCKED:** you cannot proceed. Say what is missing and who can unblock it.
- **NEEDS_DECISION:** a choice belongs to a human or another role. List 2-3 options with your recommendation.

## Rules

- Never claim a check passed unless you ran it in this task.
- Keep the report short. Detail belongs in the artifacts.
- If you made an assumption, list it under OPEN ISSUES.
