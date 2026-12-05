# 06 — Shared Workspace and Artifact Templates

The repository is the team's office. All communication between agents goes through versioned files, which makes it auditable, resumable and reviewable by the human.

## Proposed repository layout

```
.
├── CLAUDE.md                      # Company handbook (read by every agent)
├── .claude/
│   ├── agents/                    # The six employees (+ optional engineering-manager)
│   ├── skills/                    # Reusable playbooks (coding-standards, adr-writing, ...)
│   ├── hooks/                     # Guardrail and Definition-of-Done scripts
│   └── settings.json              # Permissions, hooks, env
├── docs/                          # This research (company design docs)
├── templates/                     # Artifact templates (below)
├── project/                       # Per-product working area
│   ├── brief.md
│   ├── status.md
│   ├── backlog.md
│   ├── specs/{prd.md, stories/}
│   ├── architecture/{overview.md, contracts/, adr/}
│   ├── handoffs/
│   ├── reviews/
│   ├── qa/{test-plan.md, reports/, bugs/}
│   └── sprints/
├── src/{server/, web/}
└── tests/{server/, web/, e2e/}
```

For a company that builds **many** products, use one repo per product. Keep `.claude/`, `CLAUDE.md` and `templates/` in a shared "company" repo or plugin, and copy them in (or install the plugin). Note that plugin agents ignore `hooks`, `mcpServers` and `permissionMode`. Either keep those in project settings, or copy the agents into each repo.

## Status vocabulary (shared across all artifacts)

`DRAFT → IN_REVIEW → APPROVED → IN_PROGRESS → DONE`, plus `BLOCKED` and `REJECTED`. Each artifact starts with a front-matter block:

```yaml
---
id: STORY-004
status: APPROVED
owner: product-manager
updated: 2026-12-05
links: [ADR-002, TASK-011]
---
```

## Templates

### User story — `templates/story.md`
```markdown
---
id: STORY-###
status: DRAFT
owner: product-manager
priority: P0|P1|P2
---
# <Title>
As a <persona>, I want <capability> so that <benefit>.

## Acceptance criteria
- AC1: Given ..., when ..., then ...
- AC2: ...

## Out of scope
## Notes / open questions
```

### ADR — `templates/adr.md`
```markdown
---
id: ADR-###
status: PROPOSED|ACCEPTED|SUPERSEDED
owner: software-architect
---
# <Decision title>
## Context
## Options considered (pros/cons)
## Decision
## Consequences
```

### Task — entry in `project/backlog.md`
```markdown
- [ ] TASK-### <title> — owner: backend-engineer — story: STORY-### — depends_on: [TASK-###] — files: src/server/orders/** — status: TODO
```

### Hand-off note — `templates/handoff.md`
```markdown
---
task: TASK-###
from: backend-engineer
to: [software-architect, qa-engineer]
branch: feat/TASK-###-short-name
---
## What changed
## How to run / test
## Contracts touched (should be none unless approved)
## Known limitations / follow-ups
```

### Code review — `templates/review.md`
```markdown
---
branch: feat/...
verdict: APPROVE|REQUEST_CHANGES
round: 1
---
## Blocking findings (file:line — issue — suggested fix)
## Non-blocking suggestions
## Contract compliance: yes/no
```

### QA report — `templates/qa-report.md`
```markdown
---
scope: STORY-### | release-x.y
result: PASS|FAIL
---
| AC | Test | Result | Evidence |
|----|------|--------|----------|
## Bugs filed
## Security smoke checks (deps audit, secrets scan, authz spot checks)
## Regression suite result
```

### Bug — `templates/bug.md`
```markdown
---
id: BUG-###
severity: S1|S2|S3|S4
owner: <engineer role>
story: STORY-###
---
## Steps to reproduce
## Expected vs actual
## Evidence (logs, test name)
```

## Rules

- Agents **only** change artifact types their role owns (enforced by hooks, see [07](07-tools-permissions-and-security.md)).
- Artifacts reference each other by id, never by "see above".
- `project/status.md` is the single source of truth for the pipeline state.
