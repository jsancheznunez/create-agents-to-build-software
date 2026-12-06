# 05 — Collaboration Workflow (Delivery Pipeline)

> **Superseded for day-to-day use.** The official workflow is now the 9-step workflow coordinated by the Project Manager. It is defined in `.claude/skills/delivery-workflow/SKILL.md` and summarised in `CLAUDE.md`. This document is kept as background research.

Subagents cannot talk to each other mid-task by default. Collaboration is a **pipeline of hand-offs**. The orchestrator runs it, and the repository holds the shared state.

## Pipeline overview

```mermaid
flowchart LR
  H[Founder brief] --> PM[Product Manager<br/>PRD + stories]
  PM --> G1{Gate 1<br/>Human approves scope}
  G1 --> AR[Architect<br/>design + ADRs + tasks]
  AR --> G2{Gate 2<br/>Human approves design}
  G2 --> BE[Backend Engineer]
  G2 --> FE[Frontend Engineer]
  BE --> RV[Architect<br/>code review]
  FE --> RV
  RV -- changes requested --> BE
  RV -- changes requested --> FE
  RV -- approved --> QA[QA Engineer<br/>verify vs acceptance criteria]
  QA -- bugs --> BE
  QA -- bugs --> FE
  QA -- all pass --> DO[DevOps & Release<br/>CI, package, docs, notes]
  DO --> G3{Gate 3<br/>Human approves release}
  G3 --> M[Merge / tag / deploy]
```

## Phases in detail

### Phase 0 — Intake (orchestrator)
- Create `project/brief.md` from the founder's request, word for word plus clarifications.
- Ask clarifying questions in the main thread. That is where the human is.

### Phase 1 — Discovery (Product Manager)
- Delegation message: point it at `project/brief.md`; ask for the PRD and stories.
- **Gate 1:** the orchestrator summarises the scope and open questions and waits for human approval.

### Phase 2 — Design and planning (Software Architect)
- Produces the overview, contracts, ADRs and backlog tasks. Each task has `owner`, `depends_on`, `files`, `story`.
- **Gate 2:** human approval of the stack and design.

### Phase 3 — Build (Backend ∥ Frontend)
- The orchestrator picks tasks whose dependencies are met. Backend and frontend tasks run **in parallel** (background subagents), each in its own branch/worktree (`isolation: worktree`, see [12](12-git-workflow-and-branching.md)).
- Each engineer finishes by writing `project/handoffs/<task-id>.md`.

### Phase 4 — Review (Software Architect)
- Reviews the diff against contracts and standards and writes `project/reviews/<branch>.md` with a verdict.
- At most **2 review rounds** per task, then escalate to the human (this prevents ping-pong loops).

### Phase 5 — Verify (QA Engineer)
- Runs the full test suite, adds e2e tests per acceptance criterion and writes a QA report.
- Bugs go to `project/qa/bugs/BUG-###.md` and are routed back to the owning engineer.

### Phase 6 — Release (DevOps & Release)
- Green CI, changelog, release notes and updated docs.
- **Gate 3:** the human approves the merge/tag/deploy.

## Hand-off contract

Every delegation message from the orchestrator follows one template. The subagent starts cold, so the message must be self-contained:

```text
ROLE TASK: <one line>
CONTEXT FILES: <paths to read first>
INPUT ARTIFACTS: <spec/story/contract ids>
DELIVERABLES: <exact paths to create/update>
CONSTRAINTS: <branch, files you may touch, things not to change>
DEFINITION OF DONE: <checks that must pass>
RETURN: a ≤200-word summary: what you did, paths changed, open issues, next suggested owner
```

Every subagent's **final report** follows a matching structure, so the orchestrator can parse it:

```text
STATUS: DONE | BLOCKED | NEEDS_DECISION
SUMMARY: ...
ARTIFACTS: path1, path2
OPEN ISSUES: ...
NEXT: <role> — <suggested task>
```

## Parallelism rules

- Run in parallel only tasks whose `files` don't overlap, or that run in separate worktrees.
- Contracts (`project/architecture/contracts/`) are frozen during a build sprint. Changing one means going back to the Architect.
- Read-only work (reviews, QA analysis, Explore searches) can always run in parallel.

## Escalation and loop control

| Situation | Rule |
|---|---|
| Subagent returns `BLOCKED` | The orchestrator re-routes to the owner of the blocking item, or asks the human |
| `NEEDS_DECISION` | Always goes to the human. Agents don't make product calls outside their role |
| Review/QA fails the same task 3 times | Stop and escalate to the human with a summary |
| `maxTurns` hit | Resume once with `SendMessage`. If it hits the limit again, split the task |

## Iteration cadence

Work is organised into **sprints of 1–N stories**. At the end of each sprint the orchestrator writes `project/sprints/sprint-<n>.md` (completed, carried over, lessons). Any lessons that change policy are proposed as edits to `CLAUDE.md` or the agent files, and the human approves them.
