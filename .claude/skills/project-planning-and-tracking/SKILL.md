---
name: project-planning-and-tracking
description: Project Manager techniques within the 9-step delivery workflow - turning work packages into a task backlog (step 4), sprint planning, owners and dependencies, status.md upkeep, client questions, retry limits and escalation. Use when planning work, organising tasks, assigning them or reporting progress.
---

# Project planning and tracking

## The delivery workflow

The steps, owners, exit criteria and final package are defined in the **delivery-workflow** skill: 1 receive requirements, 2 analyse, 3 design, 4 organise tasks, 5 build, 6 test and report bugs, 7 fix, 8 document, 9 present for approval. This skill covers the PM's planning and tracking techniques within that workflow.

**Approval belongs to the client** at step 9. Before then, interrupt the client only with batched, blocking questions. Each question needs a summary, the options and your recommendation.

## Step 4: turning work packages into tasks

Each architect work package becomes one or more tasks. A task is a single concern for one owner, small enough for one agent run (roughly under 400 changed lines), and testable on its own. Order the tasks so that foundations come first (project skeleton, schema, contracts and shared types), then vertical slices per story by priority. Mark the tasks that can run in parallel (no overlapping `files`).

## status.md

`project/status.md` is the single source of truth. Update it after every phase change or delegation:

```markdown
# Status - <project>
Current step: 5 - Build   Sprint: 2   Updated: 2026-12-05
## Active
| Task | Owner | Status | Notes |
## Blocked / decisions needed
## Done this sprint
## Next up
```

## Backlog task format (`project/backlog.md`)

```
- [ ] TASK-031 Login form UI - owner: software-developer - story: STORY-004 - depends_on: [TASK-028] - files: src/web/auth/** - status: TODO
```

A task is ready when: its story is APPROVED, its dependencies are DONE, and its contract exists. Size tasks to fit one agent run: a single concern, roughly under 400 changed lines.

## Sprints

- Plan 1-N stories per sprint, highest priority first.
- At the end, write `project/sprints/sprint-<n>.md`: done, carried over, metrics, lessons.
- Propose policy changes (to agents, skills or CLAUDE.md) to the meta-agent through the human.

## Loop control and escalation

| Situation | Rule |
|---|---|
| Review rejects the same task twice | Escalate to software-architect, then the human |
| QA fails the same story three times | Stop and escalate to the human with a summary |
| Agent returns BLOCKED | Route to the owner of the blocker, or ask the human |
| Agent returns NEEDS_DECISION | Present the options to the human |
| Trivial change (typo, copy, one-line fix) | Fast lane: steps 4, 5, 6 and 9 only |
