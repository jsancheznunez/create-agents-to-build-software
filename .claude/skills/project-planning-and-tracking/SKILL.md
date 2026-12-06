---
name: project-planning-and-tracking
description: Delivery pipeline, backlog and sprint planning, task breakdown with owners and dependencies, status.md upkeep, human approval gates, retry limits and escalation. Use when planning work, assigning tasks or reporting progress.
---

# Project planning and tracking

## The delivery pipeline

```
INTAKE -> DISCOVERY -> [GATE 1: scope] -> DESIGN -> [GATE 2: design] -> BUILD <-> REVIEW -> VERIFY <-> BUILD -> DOCUMENT & RELEASE -> [GATE 3: release] -> DONE
```

| Phase | Lead agent(s) | Exit artifact |
|---|---|---|
| Intake | project-manager | `project/brief.md` |
| Discovery | business-analyst (+ ux-ui-designer, technical-researcher) | `project/specs/` approved |
| Design | software-architect (+ database-engineer, devops-engineer, security-engineer) | `project/architecture/` + tasks in backlog |
| Build | software-developer (+ database-engineer, devops-engineer) | code + hand-off notes |
| Review | code-reviewer (architect for design questions, security-engineer for sensitive areas) | `project/reviews/` verdict |
| Verify | qa-tester | `project/qa/reports/` PASS |
| Document & release | documentation-specialist + devops-engineer | docs, CHANGELOG, release notes |

**Gates belong to the human.** At a gate, stop and present: a summary, the artifacts, open questions, and your recommended decision. Do not continue until the human approves.

## status.md

`project/status.md` is the single source of truth. Update it after every phase change or delegation:

```markdown
# Status - <project>
Phase: BUILD   Sprint: 2   Updated: 2026-12-05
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
| Trivial change (typo, copy, one-line fix) | Fast lane: software-developer -> qa-tester, no gates |
