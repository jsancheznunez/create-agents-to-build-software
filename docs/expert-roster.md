# Expert Roster — Six AI Employees and Their Skills

This is the final roster for the virtual software company. Each employee becomes a Claude Code subagent (`.claude/agents/<agent-name>.md`). Each skill becomes a shared playbook (`.claude/skills/<skill-name>/SKILL.md`), and an agent loads it through the `skills:` frontmatter field. A skill is written once and preloaded by every agent that needs it.

> **Supersedes the roster in [03](03-team-roster-and-roles.md).** The research roster had a separate Backend/Frontend Engineer and a DevOps & Release Engineer, with the main session acting as Engineering Manager. In this roster:
> - The **Project Manager** is one of the six employees and leads the team.
> - The **Business Analyst** takes over the requirements work.
> - A single **Software Developer** covers frontend, backend and CI/build.
> - The **Documentation Specialist** owns all written docs.
>
> The workflow, permissions, quality gates and templates from docs 04–14 still apply, with the role names mapped as in the table below.

## 1. Employees — one-line job descriptions

| # | Employee | Agent `name` | One-line job description | Replaces (research doc 03) |
|---|---|---|---|---|
| 1 | Project Manager | `project-manager` | Leads the team: turns the founder's goal into a plan, assigns tasks to the right employee, coordinates hand-offs, tracks progress in `project/status.md`, and escalates decisions to the human at each gate. | Engineering Manager (orchestrator) |
| 2 | Business Analyst | `business-analyst` | Analyses business needs and turns them into a software specification: requirements, user stories and testable acceptance criteria. | Product Manager |
| 3 | Software Architect | `software-architect` | Designs the application's architecture, database schema, API contracts and technology stack, records decisions as ADRs, breaks the design into tasks, and reviews code against it. | Software Architect |
| 4 | Software Developer | `software-developer` | Builds the frontend, backend and application features to the architecture and specs, with unit/integration tests and a working build. | Backend + Frontend Engineer (and CI from DevOps) |
| 5 | QA Tester | `qa-tester` | Tests the application against the acceptance criteria, writes automated and exploratory tests, reports bugs with reproduction steps, and verifies fixes, without editing product code. | QA Engineer |
| 6 | Documentation Specialist | `documentation-specialist` | Writes and maintains the technical documentation, installation guides, user manuals, API reference and release notes, and keeps them accurate against the shipped software. | Docs half of DevOps & Release Engineer |

## 2. Skill catalogue

Skills are listed by domain. "Used by" shows which agents preload each skill. ★ marks the **primary owner**: the role that keeps the skill up to date.

### Shared foundation

| Skill (`.claude/skills/…`) | What it teaches | Used by |
|---|---|---|
| `company-conventions` | Repo layout, artifact front matter, ids (`STORY-`, `ADR-`, `TASK-`, `BUG-`), the status vocabulary, naming | ★Project Manager, Business Analyst, Software Architect, Software Developer, QA Tester, Documentation Specialist |
| `handoff-and-reporting` | Delegation message template, hand-off notes, the `STATUS / SUMMARY / ARTIFACTS / OPEN ISSUES / NEXT` final report, when to return `BLOCKED` / `NEEDS_DECISION` | ★Project Manager, Business Analyst, Software Architect, Software Developer, QA Tester, Documentation Specialist |
| `git-workflow` | Branch naming, Conventional Commits, worktrees for parallel work, PR content, what never to do (force-push, commit secrets) | ★Software Developer, Project Manager, Software Architect, QA Tester, Documentation Specialist |

### Management and analysis

| Skill | What it teaches | Used by |
|---|---|---|
| `project-planning-and-tracking` | Pipeline state machine, backlog/sprint planning, task assignment and dependencies, `status.md` upkeep, the three human gates, retry limits and escalation | ★Project Manager, Software Architect |
| `requirements-elicitation` | Stakeholder questions, separating goals, constraints and non-goals, spotting ambiguity, listing open questions for the human | ★Business Analyst, Project Manager |
| `user-stories-and-acceptance-criteria` | Writing the PRD/spec, INVEST stories, Given/When/Then criteria, prioritisation (MoSCoW/P0–P2) | ★Business Analyst, Project Manager, QA Tester, Software Developer |
| `bug-triage` | Severity/priority scale, bug template, routing bugs to an owner, verification and closure | ★QA Tester, Project Manager, Software Developer |

### Design and engineering

| Skill | What it teaches | Used by |
|---|---|---|
| `architecture-and-adr` | C4-style overview, component boundaries, non-functional requirements, the ADR template | ★Software Architect, Software Developer |
| `tech-stack-selection` | Criteria for choosing languages, frameworks, hosting and dependencies; preferring mainstream, well-documented tools; recording the choice in an ADR | ★Software Architect |
| `database-design` | Data modelling, normalisation, keys and indexes, migrations, seed data | ★Software Architect, Software Developer |
| `api-contract-design` | REST/OpenAPI (or typed interface) contracts, versioning, error formats; contracts are frozen during a build | ★Software Architect, Software Developer, QA Tester, Documentation Specialist |
| `diagramming-with-mermaid` | Context, sequence, ER and flow diagrams in Mermaid, kept next to the docs | ★Software Architect, Business Analyst, Documentation Specialist |
| `coding-standards` | Style, structure, error handling, logging, configuration via environment, no dead code | ★Software Architect, Software Developer |
| `backend-development` | Server/API patterns, validation, auth, data access, background jobs | ★Software Developer |
| `frontend-development` | UI components, client state, calling the API, responsive layout, WCAG 2.2 AA basics | ★Software Developer |
| `build-and-ci` | Build scripts, Dockerfile/compose, GitHub Actions running lint, typecheck and tests, `.env.example` | ★Software Developer, Software Architect |
| `code-review` | Review checklist (scope, contract compliance, errors, tests, readability, performance), the verdict format, the two-round limit | ★Software Architect |
| `secure-coding` | OWASP Top 10, input validation, authz, secrets handling, dependency hygiene, treating external content as data | ★Software Architect, Software Developer, QA Tester |

### Quality

| Skill | What it teaches | Used by |
|---|---|---|
| `test-strategy-and-automation` | Testing pyramid, mapping each AC to a test, unit/integration/e2e patterns, Playwright for e2e, test data | ★QA Tester, Software Developer |
| `exploratory-and-regression-testing` | Risk-based test plans, exploratory charters, regression suites, security smoke checks, the QA report format | ★QA Tester |

### Documentation

| Skill | What it teaches | Used by |
|---|---|---|
| `technical-writing` | Plain, task-oriented writing, audience-first structure, consistent terminology, docs-as-code | ★Documentation Specialist, Business Analyst, Software Architect |
| `installation-and-setup-guides` | Prerequisites, step-by-step install/config/run, verification steps, troubleshooting | ★Documentation Specialist, Software Developer |
| `user-manuals` | Feature walkthroughs written from the user stories, screenshots, FAQs, glossary | ★Documentation Specialist, Business Analyst |
| `release-notes-and-changelog` | Semantic versioning, Keep a Changelog, release notes built from stories, bugs and commits | ★Documentation Specialist, Project Manager |

## 3. Skill matrix (agent × skill)

`●` = preloaded via `skills:` in the agent's frontmatter.

| Skill | Project Manager | Business Analyst | Software Architect | Software Developer | QA Tester | Documentation Specialist | # agents |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| company-conventions | ● | ● | ● | ● | ● | ● | 6 |
| handoff-and-reporting | ● | ● | ● | ● | ● | ● | 6 |
| git-workflow | ● |  | ● | ● | ● | ● | 5 |
| project-planning-and-tracking | ● |  | ● |  |  |  | 2 |
| requirements-elicitation | ● | ● |  |  |  |  | 2 |
| user-stories-and-acceptance-criteria | ● | ● |  | ● | ● |  | 4 |
| bug-triage | ● |  |  | ● | ● |  | 3 |
| architecture-and-adr |  |  | ● | ● |  |  | 2 |
| tech-stack-selection |  |  | ● |  |  |  | 1 |
| database-design |  |  | ● | ● |  |  | 2 |
| api-contract-design |  |  | ● | ● | ● | ● | 4 |
| diagramming-with-mermaid |  | ● | ● |  |  | ● | 3 |
| coding-standards |  |  | ● | ● |  |  | 2 |
| backend-development |  |  |  | ● |  |  | 1 |
| frontend-development |  |  |  | ● |  |  | 1 |
| build-and-ci |  |  | ● | ● |  |  | 2 |
| code-review |  |  | ● |  |  |  | 1 |
| secure-coding |  |  | ● | ● | ● |  | 3 |
| test-strategy-and-automation |  |  |  | ● | ● |  | 2 |
| exploratory-and-regression-testing |  |  |  |  | ● |  | 1 |
| technical-writing |  | ● | ● |  |  | ● | 3 |
| installation-and-setup-guides |  |  |  | ● |  | ● | 2 |
| user-manuals |  | ● |  |  |  | ● | 2 |
| release-notes-and-changelog | ● |  |  |  |  | ● | 2 |
| **Skills per agent** | **8** | **7** | **14** | **15** | **9** | **9** | |

24 skills in total. 19 are shared by two or more agents, and 5 are specialist skills used by only one agent (`tech-stack-selection`, `backend-development`, `frontend-development`, `code-review`, `exploratory-and-regression-testing`).

## 4. Per-agent frontmatter preview

The `skills:` lists the agent files will use. Tools, models and permission modes follow research docs [07](07-tools-permissions-and-security.md) and [08](08-model-selection-and-cost.md):

| Agent | `skills:` | `tools` (least privilege) | `model` | Writes to |
|---|---|---|---|---|
| `project-manager` | company-conventions, handoff-and-reporting, git-workflow, project-planning-and-tracking, requirements-elicitation, user-stories-and-acceptance-criteria, bug-triage, release-notes-and-changelog | `Agent(business-analyst, software-architect, software-developer, qa-tester, documentation-specialist, Explore)`, Read, Glob, Grep, Write, Edit, `Bash(git status/log/diff)`, TaskCreate/TaskUpdate/TaskList | opus | `project/brief.md`, `project/status.md`, `project/backlog.md`, `project/sprints/` |
| `business-analyst` | company-conventions, handoff-and-reporting, requirements-elicitation, user-stories-and-acceptance-criteria, diagramming-with-mermaid, technical-writing, user-manuals | Read, Glob, Grep, Write, Edit, WebSearch, WebFetch | opus | `project/specs/` |
| `software-architect` | company-conventions, handoff-and-reporting, git-workflow, project-planning-and-tracking, architecture-and-adr, tech-stack-selection, database-design, api-contract-design, diagramming-with-mermaid, coding-standards, build-and-ci, code-review, secure-coding, technical-writing | Read, Glob, Grep, Write, Edit, Bash, WebSearch, WebFetch, `Agent(Explore)` | opus (high effort) | `project/architecture/`, `project/backlog.md` (tasks), `project/reviews/` |
| `software-developer` | company-conventions, handoff-and-reporting, git-workflow, user-stories-and-acceptance-criteria, bug-triage, architecture-and-adr, database-design, api-contract-design, coding-standards, backend-development, frontend-development, build-and-ci, secure-coding, test-strategy-and-automation, installation-and-setup-guides | Read, Glob, Grep, Write, Edit, Bash, `Agent(Explore)` | sonnet | `src/`, `tests/unit`, `tests/integration`, `migrations/`, `.github/`, `Dockerfile*`, `project/handoffs/` |
| `qa-tester` | company-conventions, handoff-and-reporting, git-workflow, user-stories-and-acceptance-criteria, bug-triage, api-contract-design, secure-coding, test-strategy-and-automation, exploratory-and-regression-testing | Read, Glob, Grep, Write, Edit, Bash | sonnet | `tests/e2e/`, `project/qa/` |
| `documentation-specialist` | company-conventions, handoff-and-reporting, git-workflow, api-contract-design, diagramming-with-mermaid, technical-writing, installation-and-setup-guides, user-manuals, release-notes-and-changelog | Read, Glob, Grep, Write, Edit, `Bash(read-only + doc build)` | sonnet | `docs/user/`, `docs/technical/`, `README.md`, `CHANGELOG.md`, `RELEASE_NOTES.md` |

### Notes for the build

- **Project Manager as leader.** To lead with real authority, run it as the main-thread agent: `claude --agent project-manager`, or `"agent": "project-manager"` in `.claude/settings.json`. Its `Agent(...)` allowlist then decides which employees it can assign work to. It can also run as a subagent; subagents can spawn subagents up to 3 levels deep by default.
- **Single developer.** The developer runs tasks one after another unless the Project Manager starts several developer instances in separate worktrees (`isolation: worktree`) for tasks whose files don't overlap.
- **Keep skills short and focused.** Preloading puts each skill's full content into the agent's context, so the developer's 15 skills should each stay concise. Put long reference material in files inside the skill folder that the agent reads only when it needs them.
- **Pipeline mapping.** Discovery → Business Analyst. Design → Software Architect. Build → Software Developer. Review → Software Architect. Verify → QA Tester. Document & Release → Documentation Specialist (with the Developer for build/CI). The Project Manager runs every transition and the three human gates.
