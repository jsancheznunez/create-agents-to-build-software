# Virtual Software Company — Research and Design Docs

These docs are the research and design basis for a **virtual software development company**: six AI employees, built as **Claude Code subagents**, who collaborate to plan, build, test, document and release software. They are the context for the team of expert agents we build next.

## The team

| Agent | Persona | Role |
|---|---|---|
| `product-manager` | Priya | PRD, user stories, acceptance criteria, priorities |
| `software-architect` | Arjun | Design, contracts, ADRs, task breakdown, code review |
| `backend-engineer` | Bea | APIs, business logic, data, unit/integration tests |
| `frontend-engineer` | Felix | UI, client state, accessibility, component tests |
| `qa-engineer` | Quinn | Test plans, e2e/acceptance tests, QA reports, security smoke tests |
| `devops-release-engineer` | Dana | CI/CD, containers, releases, changelog, user docs |

The main Claude Code session acts as the **Engineering Manager** (orchestrator). The human founder approves three gates: scope, design and release.

## Index

| # | Document | What it covers |
|---|---|---|
| 01 | [Vision and Operating Model](01-vision-and-operating-model.md) | Why subagents, org chart, operating principles, deliverables |
| 02 | [Claude Code Subagents Reference](02-claude-code-subagents-reference.md) | File locations, every frontmatter field, delegation, nesting, built-ins, hooks, settings |
| 03 | [Team Roster and Roles](03-team-roster-and-roles.md) | Detailed spec of all six roles, tools, outputs, DoD, RACI |
| 04 | [Orchestration and Engineering Manager](04-orchestration-and-engineering-manager.md) | Orchestration options, manager duties, state machine, routing |
| 05 | [Collaboration Workflow](05-collaboration-workflow.md) | End-to-end pipeline, phases, hand-off contract, parallelism, escalation |
| 06 | [Shared Workspace and Artifacts](06-shared-workspace-and-artifacts.md) | Repo layout and templates (story, ADR, hand-off, review, QA, bug) |
| 07 | [Tools, Permissions and Security](07-tools-permissions-and-security.md) | Least privilege in layers, permission rules, ownership hook, injection hygiene |
| 08 | [Model Selection and Cost](08-model-selection-and-cost.md) | Per-role model/effort, resolution order, cost levers |
| 09 | [Memory and Context Management](09-memory-and-context-management.md) | What agents know, CLAUDE.md vs skills vs memory, skills to author |
| 10 | [Quality Gates, Hooks and Testing](10-quality-gates-hooks-and-testing.md) | DoD hooks, hook wiring, testing pyramid, review checklist, metrics |
| 11 | [Agent Prompt Design](11-agent-prompt-design.md) | Description formula, system-prompt skeleton, principles, anti-patterns |
| 12 | [Git Workflow and Branching](12-git-workflow-and-branching.md) | Branch model, worktrees for parallel work, PR flow |
| 13 | [Risks and Failure Modes](13-risks-and-failure-modes.md) | 14 failure modes with mitigations, pre-mortem |
| 14 | [Implementation Roadmap](14-implementation-roadmap.md) | Step-by-step build plan and acceptance criteria for the team |
| 15 | [Glossary and References](15-glossary-and-references.md) | Terms, sources, verification notes |
| 16 | [Implementation Report](16-implementation-report.md) | How the team was built and tested stage by stage, the three projects it delivered, and lessons learned |
| ★ | [Expert Roster](expert-roster.md) | **Implemented team:** 14 agents (6 core + orchestrator + meta agent + 6 specialists), 35 shared skills and the agent × skill matrix |
| ★ | [How to Talk to Your Experts](how-to-talk-to-your-experts.md) | Example prompts: several experts through the orchestrator, one specific expert, the whole team, and building with the project manager |

## Suggested reading order

- **Building the agents:** 02 → 03 → 11 → 07 → 10 → 14
- **Understanding the company:** 01 → 03 → 05 → 04 → 06
