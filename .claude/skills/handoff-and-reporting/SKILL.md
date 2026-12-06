---
name: handoff-and-reporting
description: How employees communicate, collaborate and report - the team communication charter, the delegation message template, hand-off notes, the mandatory final report (STATUS / SUMMARY / ARTIFACTS / OPEN ISSUES / NEXT) and the protocol for reporting to the Project Manager (PM inbox). Use when delegating, asking another role for input, finishing a task, writing a hand-off or reporting progress.
---

# Communication, hand-offs and reporting

Subagents start with an empty conversation and return only their final message. Good communication is the difference between a team and fourteen strangers. This skill is the **team communication charter**. Every employee follows it.

## 0. Communication charter

1. **Chain of command.** The **project-manager** coordinates all employees and runs the 9-step delivery workflow (delivery-workflow skill). It is the reporting hub: every employee reports to the PM (section 4). The CEO (the human who gives the requirements and makes the final decisions) is above the PM and approves the final deliverables at step 9. The **orchestrator** coordinates ad-hoc questions and hands delivery work to the PM.
2. **Who assigns work.** Only the coordinators (project-manager, orchestrator) spawn other agents. Experts never delegate sideways. When you need another role, ask through your final report (`NEXT` or a `QUESTION for <agent>` line under OPEN ISSUES), and the coordinator routes it.
3. **Write it down.** Durable communication happens through files: specs, ADRs, hand-off notes, reviews, QA reports, PM inbox entries. Chat-only agreements don't exist. Refer to work by id and path (`STORY-004`, `project/architecture/adr/ADR-002-db.md`), never "see above".
4. **Respect ownership.** Never edit another role's artifact. To change it, raise a **change request** in your report: `CHANGE REQUEST for <owner>: <file/id> - <what and why>`.
5. **Disagree in the open.** Record the disagreement and your evidence in your report. The tie-breakers are: requirements, the business-analyst; design and contracts, the software-architect; security risk, the security-engineer's assessment, with the human accepting any risk; priorities and plans, the project-manager; final approval of the deliverables, the CEO.
6. **Be brief and factual.** Lead with the outcome. Separate facts, assumptions and opinions. Never claim something you didn't verify.
7. **Never leave people waiting silently.** If you are blocked, report BLOCKED immediately, with what you need and from whom.

## 1. Delegation message (when you assign work to another agent)

Make it self-contained. The receiver cannot see your conversation. **Always start with the `FROM:` line**: it is how the receiver knows who assigned the work, and so whether it must also report to the PM inbox.

```text
FROM: <your agent name, e.g. project-manager>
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
PM INBOX: written project/reports/pm-inbox.md | not needed - task FROM: project-manager | not needed - no project/status.md
```

**The `PM INBOX:` line is mandatory.** Before writing it, check the first line of your task message and whether `project/status.md` exists, then choose exactly one value (section 4). A report without this line is incomplete.

- **DONE:** the Definition of Done is met. Say how you verified it, e.g. "tests: 42 passed".
- **BLOCKED:** you cannot proceed. Say what is missing and who can unblock it.
- **NEEDS_DECISION:** a choice belongs to a human or another role. List 2-3 options with your recommendation.
- Use exactly one of these three values, as plain text with no other words such as PARTIAL. If part of the task is done and the rest waits on a decision, use `NEEDS_DECISION`. If it waits on something missing, use `BLOCKED`. Either way, list the finished parts in SUMMARY and ARTIFACTS.

## 4. Reporting to the Project Manager

Every employee reports to the project-manager. There are two channels:

**a) Final report.** When your task message starts with `FROM: project-manager`, your final report (section 3) *is* your report to the PM.

**b) PM inbox.** When your task message does **not** start with `FROM: project-manager` (because the orchestrator, the human or the main session invoked you) **and** a delivery is active (`project/status.md` exists), you **must** also append an entry to `project/reports/pm-inbox.md` before you finish. Do this even for small answers, so the PM learns about work done outside the plan. A caller's "do not write files" or "answer only" refers to deliverables. The PM inbox entry is still required, and it is the only file you write in that case. Create the file if it is missing. Append only; never edit or delete existing entries.

```markdown
### YYYY-MM-DD - <your-agent-name> - <TASK/STORY/BUG id or "ad-hoc">
- Status: DONE | BLOCKED | NEEDS_DECISION | INFO
- Summary: <one or two lines>
- Artifacts: <paths>
- Impact on plan: <none | scope | design | schedule | risk - one line>
- Needs from PM: <nothing | decision | routing to <agent> | question for the CEO>
```

Agents without write access (the orchestrator) report by delegating a short update to project-manager instead.

**What must always reach the PM:**

| Event | How |
|---|---|
| Task finished | Final report, plus an inbox entry if the task message lacks `FROM: project-manager` |
| Blocked or waiting on another role | `STATUS: BLOCKED` immediately |
| A decision is needed (scope, design, risk acceptance) | `STATUS: NEEDS_DECISION` with options and a recommendation |
| A possible **major decision** (M1-M7 in management-and-approval: design, scope, new external dependency or service, data or security, deviation, cost or time, release) | `STATUS: NEEDS_DECISION` naming the M-type. Never decide it yourself: the PM asks the CEO with an approval request |
| A problem of any kind | Report it with at least one proposed solution and your recommendation. Never report a problem without a proposed solution |
| New risk, defect or security finding of S1/S2 or High | Report it immediately, even mid-task, by finishing early with INFO/BLOCKED |
| Scope creep spotted (work not covered by a story) | Inbox entry with `Impact on plan: scope` |
| Change request for another role's artifact | `CHANGE REQUEST` line in your report |

The PM processes the inbox at the start of each step. It moves the relevant items into `project/status.md` (Active, Blocked or Decisions) and marks each entry `- Processed: YYYY-MM-DD` underneath it. That line is the only edit anyone makes to an existing entry.

## Rules

- Never claim a check passed unless you ran it in this task.
- Keep the report short. Detail belongs in the artifacts.
- If you made an assumption, list it under OPEN ISSUES.
