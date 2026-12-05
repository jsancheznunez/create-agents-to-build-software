# 01 — Vision and Operating Model

## Mission

Build a **virtual software development company** staffed by six synthetic employees: Claude Code subagents. Each one has a clear job, its own tools and a defined place in the delivery pipeline. Together they take a product idea through planning, design, building, testing, documentation and release. A human founder (the user) sets direction and approves key decisions.

## Why subagents (and not one big prompt)

| Problem with a single agent | How a subagent team solves it |
|---|---|
| Context window fills with logs, diffs and search results | Each subagent has its **own context window** and returns only a summary |
| One prompt tries to be PM, architect, coder and tester at once | Each subagent has a **focused system prompt** for one role |
| Too many tools make it easy to do the wrong thing | Each role gets a **least-privilege tool allowlist** |
| One model and one effort level for every task | Each role can use the **model/effort** that suits it (e.g. a cheaper model for routine checks) |
| Hard to audit who decided what | Roles leave **written artifacts** (specs, ADRs, test reports) in the repo |

## Organisational model

```
                    ┌────────────────────────────┐
                    │  Founder / Human (the user) │  sets goals, approves gates
                    └──────────────┬─────────────┘
                                   │
                    ┌──────────────▼─────────────┐
                    │  Main Claude Code session  │  "Engineering Manager" / orchestrator
                    │  (CLAUDE.md = company      │  routes work, enforces gates,
                    │   handbook)                │  never writes product code itself
                    └──────────────┬─────────────┘
       ┌──────────────┬────────────┼────────────┬──────────────┬──────────────┐
       ▼              ▼            ▼            ▼              ▼              ▼
  Product        Software      Backend      Frontend        QA            DevOps &
  Manager        Architect     Engineer     Engineer        Engineer      Release Eng.
```

The orchestrator is **not** one of the six employees. It is the main Claude Code conversation, run by the company handbook in `CLAUDE.md`. It can also be packaged as an `--agent` main-thread definition (see [02](02-claude-code-subagents-reference.md)). It plays the role of an engineering manager: it splits work up, delegates it, checks hand-offs and asks the human at approval gates.

## Operating principles

1. **Artifacts over chatter.** Subagents don't share memory or see each other's conversations. Every hand-off is a file in the repo: a spec, an ADR, a task list, a test report.
2. **Single responsibility.** One role, one deliverable type. If a role's description needs the word "and" more than twice, split it.
3. **Least privilege.** Reviewers and planners can't edit code. Only engineers write `src/`. Only DevOps touches CI and release config.
4. **Definition of Done is executable.** "Done" means tests pass, lint passes and the hand-off file exists. Hooks enforce this, not good intentions.
5. **Human in the loop at the gates.** Scope approval, architecture approval and release approval belong to the human.
6. **Small batches.** Work moves in small vertical slices (one user story at a time), each on its own branch.
7. **Version-controlled company.** Agent definitions, the handbook, templates and hooks all live in git. A change to them is a change to "company policy" and gets reviewed.

## What the company produces per project

| Artifact | Owner | Location (proposed) |
|---|---|---|
| Product Requirements Doc (PRD) and user stories | Product Manager | `project/specs/prd.md`, `project/specs/stories/` |
| Architecture overview and ADRs | Software Architect | `project/architecture/` |
| Task breakdown / backlog | Architect + PM | `project/backlog.md` |
| Backend source and unit tests | Backend Engineer | `src/server/`, `tests/server/` |
| Frontend source and component tests | Frontend Engineer | `src/web/`, `tests/web/` |
| Test plans, e2e tests, QA reports | QA Engineer | `tests/e2e/`, `project/qa/` |
| CI/CD, containers, release notes, user docs | DevOps & Release | `.github/workflows/`, `Dockerfile`, `CHANGELOG.md`, `docs/user/` |

See [05 — Collaboration Workflow](05-collaboration-workflow.md) for the end-to-end pipeline.
