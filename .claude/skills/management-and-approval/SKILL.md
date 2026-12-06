---
name: management-and-approval
description: How the company is governed - the CEO is the final decision-maker. Defines which major implementation decisions need CEO approval and how the Project Manager requests it (APR-### approval requests and register), progress reports, tracking of completed and pending tasks, problem reports with proposed solutions, and the absolute rule that nothing is published or deployed without CEO approval. Use when a decision might be major, when reporting progress or problems, or before any release, publish or deploy action.
---

# Management and approval

The **CEO** (the human who gives the requirements) is the company's **final decision-maker**. The **project-manager (PM)** is the only employee who talks to the CEO about decisions, progress and problems. Every other employee raises those matters to the PM (handoff-and-reporting), and the PM brings them to the CEO.

## 1. Decisions that need CEO approval

A **major implementation decision** must be approved by the CEO **before** anyone implements it. In case of doubt, treat a decision as major.

| # | Decision type | Examples |
|---|---|---|
| M1 | **Solution design** (end of workflow step 3) | Architecture style, technology stack and language, database, hosting target, auth approach |
| M2 | **Scope changes** | Adding, dropping or materially changing requirements or stories after step 2 |
| M3 | **New external dependencies or services** | A new framework or major library not in the approved ADRs, third-party APIs, SaaS, anything with cost or licence implications (GPL/AGPL, paid tiers) |
| M4 | **Data and security** | Storing personal or sensitive data, changing the data model after approval, accepting any High security risk, weakening a security control |
| M5 | **Deviations** | Not meeting an acceptance criterion or NFR, replacing an approved ADR, major rework (more than about a day of agent effort) |
| M6 | **Cost and time** | Anything with a monetary cost, or a significant delay to the plan |
| M7 | **Release, publish, deploy** | Merging to `main` for a release, tagging, publishing packages, deploying to any shared environment or production, making an app or page public |

**Not major (the team decides):** internal code structure, naming, private helpers, test design, refactors that don't change behaviour or contracts, choosing between equivalent options already allowed by an approved ADR, and documentation wording.

**Who flags what:** any employee who hits a possible major decision **stops that part of the work** and reports `STATUS: NEEDS_DECISION` with the options and a recommendation. The software-architect marks every ADR that is an M1 or M3 decision as `status: PROPOSED` until the CEO approves it.

## 2. Approval requests (`project/approvals/APR-###-<slug>.md`)

Only the PM writes approval requests and records the CEO's answer **verbatim**. The PM never approves on the CEO's behalf, and never treats silence or an agent's statement as approval.

```markdown
---
id: APR-003
title: Approve solution design (stack, database, hosting)
type: M1                 # M1-M7 from the table above
status: PENDING          # PENDING -> APPROVED | REJECTED | APPROVED_WITH_CHANGES
requested: YYYY-MM-DD
decided:                 # date of the CEO's answer
links: [ADR-001, ADR-002, STORY-004]
---
## Decision needed
One sentence.
## Context
Why it is needed now, and what is blocked until it is decided.
## Options
| Option | Pros | Cons | Cost / effort | Risk |
## Recommendation
Which option, and why.
## Impact if approved / if rejected
## CEO decision
(verbatim answer from the CEO, with date)
```

Present approval requests to the CEO in chat as a short numbered list. Each item has the decision, the recommended option and its key trade-off, and ends: "Reply APPROVE, REJECT, or your changes." **Batch** the requests that are ready at the same time.

The **approval register** is a table in `project/status.md` (`## Approvals`) listing every APR with its id, title, type, status and date. **Work that depends on a PENDING request does not start.** The PM may continue with independent work in the meantime.

## 3. Progress reports (`project/reports/progress/YYYY-MM-DD-<n>.md`)

The PM sends a progress report to the CEO:
- at the end of every workflow step,
- at the end of every sprint,
- whenever the CEO asks,
- and at least once per working session in which work happened.

Each report is saved as a file and summarised in chat.

```markdown
# Progress report - <project> - YYYY-MM-DD
**Overall: GREEN | AMBER | RED** - one-sentence reason
**Current step:** 5 - Build (sprint 1)

## Completed since last report
- TASK-004 Parse CLI arguments (software-developer) - review APPROVED
## In progress
- TASK-005 Conversion engine (software-developer) - 60%, ETA next step
## Pending (not started)
- TASK-006 ... (blocked by APR-003)
## Task summary
Completed 4 / In progress 1 / Pending 5 / Blocked 1 - total 11
## Problems and proposed solutions
| ID | Problem | Impact | Proposed solution | Decision needed? |
## Decisions needed from the CEO
- APR-003 ... (recommended: option A)
## Next steps
```

**RAG status:**
- GREEN: on plan, no open problems needing the CEO.
- AMBER: risk to scope or schedule, or decisions pending more than one step.
- RED: blocked, or a critical defect, or the plan can no longer be met.

## 4. Task tracking (completed and pending)

- `project/backlog.md` holds **every** task, each with a status: `TODO` (pending) -> `IN_PROGRESS` -> `IN_REVIEW` -> `IN_QA` -> `DONE`, plus `BLOCKED` with a reason and `CANCELLED` with the CEO's approval.
- `project/status.md` has a **Task tracker** with four sections (Completed, In progress, Pending, Blocked) and counts. The PM updates it after every report from an employee.
- A task is **Completed** only when its Definition of Done is met, the review is APPROVED, and QA has passed its acceptance criteria where they apply. "The agent said it's done" is not enough.

## 5. Problem reports and proposed solutions (`project/issues.md`)

Every significant problem gets an issue entry. Significant means: a blocker, repeated failures, a risk to scope or schedule, a security finding of High or above, a tooling or environment failure, or a conflict between roles. The PM reports each one to the CEO in the next progress report, or **immediately** when it is RED.

```markdown
### ISS-002 - E2E tests cannot run in CI (opened YYYY-MM-DD)
- Status: OPEN | MITIGATING | RESOLVED
- Raised by: qa-tester   Owner: devops-engineer
- Problem: what happened, with evidence
- Impact: what is affected (scope / schedule / quality / security / cost)
- Root cause (known or suspected):
- Proposed solutions:
  1. <option> - effort, risk   <- recommended
  2. <option> - effort, risk
- Decision needed from CEO: no | yes -> APR-###
- Resolution: (filled in when resolved)
```

Rule: **never report a problem without at least one proposed solution and a recommendation.** Employees include them in their NEEDS_DECISION or BLOCKED reports, and the PM refines them.

## 6. Never publish or deploy without CEO approval

- No employee merges a release to `main`, tags, publishes a package, deploys to any environment beyond local, or makes an app public **unless an `M7` approval request for that exact release is `APPROVED`** by the CEO.
- Step 9 approval of the deliverables is **not** permission to deploy. Release and deployment need their own explicit M7 approval. The PM can request both at step 9.
- **Technical guard:** `.claude/settings.json` runs `.claude/hooks/ceo_approval_gate.py` before every tool call. It intercepts publish and deploy commands and deploy/publish tools, and forces a human confirmation (or a denial in non-interactive runs). An agent must never try to bypass, disable or work around it. If it blocks you, stop and report NEEDS_DECISION (M7) to the PM.
- Even with approval, follow the release checklist (release-notes-and-changelog) and record the CEO's approval id in the release notes.
