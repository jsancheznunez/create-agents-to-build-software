# Expert Roster: AI Employees and Their Skills

This is the roster of the virtual software company **as implemented**. There are 14 Claude Code subagents in `.claude/agents/` and 35 shared skills in `.claude/skills/<skill-name>/SKILL.md`. Each agent preloads its skills through the `skills:` frontmatter field. A skill is written once and shared by every agent that lists it. CLAUDE.md in the repo root explains how to use the team.

> **History.** This file supersedes the roster in [03](03-team-roster-and-roles.md). It started with the six core employees (rows 1–6). The implementation added an **orchestrator**, a **meta agent** and six specialists (rows 7–14), and gave some core roles extra skills: `expert-routing-and-synthesis` for the PM, `technical-research` for the BA, `threat-modeling`, `deployment-and-infrastructure`, `performance-and-scalability` and `technical-research` for the architect, and `accessibility-wcag` for the developer and QA. The workflow, permissions, quality gates and templates from docs 04–14 still apply.

## 0. Delivery workflow

The project-manager coordinates all employees through nine steps (`delivery-workflow` skill):

1. Receive the requirements from the CEO (**PM**).
2. Analyse them (**business-analyst**).
3. Design the solution (**software-architect**). The CEO approves the design (approval request M1) before step 4.
4. Organise the development tasks (**PM**).
5. Build (**software-developer**).
6. Test and report bugs (**qa-tester**).
7. Fix the issues (**software-developer**), then go back to step 6.
8. Document (**documentation-specialist**).
9. Present the final deliverables for the CEO's approval (**PM**). Publishing or deploying needs a separate CEO approval (M7).

The specialists support the steps when the PM brings them in. Throughout, the PM requests CEO approval for every major decision, sends progress reports, tracks completed and pending tasks, and reports problems with proposed solutions (`management-and-approval` skill).

## 1. Employees: one-line job descriptions

| # | Employee | Agent `name` | One-line job description | Origin |
|---|---|---|---|---|
| 1 | Project Manager | `project-manager` | Coordinates all employees through the 9-step workflow: receives the requirements, organises the development tasks, tracks progress in `project/status.md`, and requests CEO approval for major decisions, reports progress and problems with proposed solutions, and presents the final deliverables for the CEO's approval. | Core roster (replaces: Engineering Manager (orchestrator)) |
| 2 | Business Analyst | `business-analyst` | Analyses business needs and turns them into a software specification: requirements, user stories and testable acceptance criteria. | Core roster (replaces: Product Manager) |
| 3 | Software Architect | `software-architect` | Designs the application's architecture, database schema, API contracts and technology stack, records decisions as ADRs, breaks the design into tasks, and reviews code against it. | Core roster (replaces: Software Architect) |
| 4 | Software Developer | `software-developer` | Builds the frontend, backend and application features to the architecture and specs, with unit/integration tests and a working build. | Core roster (replaces: Backend + Frontend Engineer (and CI from DevOps)) |
| 5 | QA Tester | `qa-tester` | Tests the application against the acceptance criteria, writes automated and exploratory tests, reports bugs with reproduction steps, and verifies fixes, without editing product code. | Core roster (replaces: QA Engineer) |
| 6 | Documentation Specialist | `documentation-specialist` | Writes and maintains the technical documentation, installation guides, user manuals, API reference and release notes, and keeps them accurate against the shipped software. | Core roster (replaces: Docs half of DevOps & Release Engineer) |
| 7 | Orchestrator | `orchestrator` | Front door to the team: takes any question, decides which experts to bring in, has them work together (in parallel, in sequence or debating), and returns one combined answer. | Required addition |
| 8 | Meta Agent | `meta-agent` | Creates new agents and skills, improves existing ones from evidence, and keeps the roster, routing tables and docs in sync. | Required addition |
| 9 | UX/UI Designer | `ux-ui-designer` | Designs user journeys, flows, wireframes and the UI specification, and reviews the built UI for usability and accessibility. | Specialist added to reach the 10–50 team size |
| 10 | Security Engineer | `security-engineer` | Threat-models features, reviews designs and code for security issues, runs dependency and secret audits, and defines security requirements. | Specialist added to reach the 10–50 team size |
| 11 | DevOps Engineer | `devops-engineer` | Builds and runs CI/CD, containers, infrastructure, deployments and monitoring, so that releases are reproducible and reversible. | Specialist added to reach the 10–50 team size |
| 12 | Database Engineer | `database-engineer` | Turns the data model into schemas, safe migrations, indexes and fast queries. | Specialist added to reach the 10–50 team size |
| 13 | Code Reviewer | `code-reviewer` | Reviews every code change for correctness, contract adherence, security, tests, readability and performance, and gives an APPROVE or REQUEST_CHANGES verdict. | Specialist added to reach the 10–50 team size |
| 14 | Technical Researcher | `technical-researcher` | Finds and verifies technical facts (libraries, vendors, standards, versions) and delivers sourced research briefs with a recommendation. | Specialist added to reach the 10–50 team size |

## 2. Skill catalogue

Skills are grouped by domain. **Used by** lists the agents that preload the skill, generated from the agent files. ★ marks the **owner**: the role that keeps the skill current (the meta-agent edits files on its behalf).

### Shared foundation

| Skill (`.claude/skills/…`) | What it teaches | Used by |
|---|---|---|
| `delivery-workflow` | The official 9-step workflow coordinated by the PM: requirements → analysis → design → task organisation → build → test and bug reports → fixes → documentation → final approval. Lead and supporting roles, exit criteria, loops, the final delivery package | ★Project Manager, **all 14 agents** |
| `management-and-approval` | CEO governance: which major decisions (M1-M7) need CEO approval and how the PM requests it (`APR-###`), progress reports, the task tracker, problems with proposed solutions (`ISS-###`), and the rule that nothing is published or deployed without CEO approval, backed by the `ceo_approval_gate.py` hook | ★Project Manager, **all 14 agents** |
| `company-conventions` | Repo layout, artifact front matter, ids (`STORY-`, `ADR-`, `TASK-`, `BUG-`), the status vocabulary, naming | ★Project Manager, **all 14 agents** |
| `handoff-and-reporting` | Delegation message template, hand-off notes, the `STATUS / SUMMARY / ARTIFACTS / OPEN ISSUES / NEXT` final report, when to return `BLOCKED` / `NEEDS_DECISION` | ★Project Manager, **all 14 agents** |
| `git-workflow` | Branch naming, Conventional Commits, worktrees for parallel work, PR content, what never to do (force-push, commit secrets) | ★Software Developer, Meta Agent, Project Manager, Software Architect, QA Tester, Documentation Specialist, DevOps Engineer, Database Engineer, Code Reviewer |

### Management, analysis and coordination

| Skill (`.claude/skills/…`) | What it teaches | Used by |
|---|---|---|
| `project-planning-and-tracking` | Pipeline state machine, backlog/sprint planning, task assignment and dependencies, `status.md` upkeep, the three human gates, retry limits and escalation | ★Project Manager, Software Architect |
| `requirements-elicitation` | Stakeholder questions, separating goals, constraints and non-goals, spotting ambiguity, listing open questions for the human | ★Business Analyst, Project Manager, UX/UI Designer |
| `user-stories-and-acceptance-criteria` | Writing the PRD/spec, INVEST stories, Given/When/Then criteria, prioritisation (MoSCoW/P0–P2) | ★Business Analyst, Project Manager, Software Developer, QA Tester, UX/UI Designer |
| `bug-triage` | Severity/priority scale, bug template, routing bugs to an owner, verification and closure | ★QA Tester, Project Manager, Software Developer |
| `expert-routing-and-synthesis` | Classifying a request, the routing table, Solo/Panel/Relay/Debate patterns, rules for synthesis and the combined-answer template | ★Orchestrator, Project Manager |

### Design and engineering

| Skill (`.claude/skills/…`) | What it teaches | Used by |
|---|---|---|
| `architecture-and-adr` | C4-style overview, component boundaries, non-functional requirements, the ADR template | ★Software Architect, Software Developer, DevOps Engineer, Database Engineer, Code Reviewer |
| `tech-stack-selection` | Criteria for choosing languages, frameworks, hosting and dependencies; preferring mainstream, well-documented tools; recording the choice in an ADR | ★Software Architect, Technical Researcher |
| `database-design` | Data modelling, normalisation, keys and indexes, migrations, seed data | ★Database Engineer, Software Architect, Software Developer |
| `api-contract-design` | REST/OpenAPI (or typed interface) contracts, versioning, error formats; contracts are frozen during a build | ★Software Architect, Software Developer, QA Tester, Documentation Specialist, Security Engineer |
| `diagramming-with-mermaid` | Context, sequence, ER and flow diagrams in Mermaid, kept next to the docs | ★Software Architect, Business Analyst, Documentation Specialist, DevOps Engineer |
| `coding-standards` | Style, structure, error handling, logging, configuration via environment, no dead code | ★Software Architect, Software Developer, Database Engineer, Code Reviewer |
| `backend-development` | Server/API patterns, validation, auth, data access, background jobs | ★Software Developer |
| `frontend-development` | UI components, client state, calling the API, responsive layout, WCAG 2.2 AA basics | ★Software Developer, UX/UI Designer |
| `build-and-ci` | Build scripts, Dockerfile/compose, GitHub Actions running lint, typecheck and tests, `.env.example` | ★DevOps Engineer, Software Architect, Software Developer |
| `code-review` | Review checklist (scope, contract compliance, errors, tests, readability, performance), the verdict format, the two-round limit | ★Code Reviewer, Software Architect, Security Engineer |
| `secure-coding` | OWASP Top 10, input validation, authz, secrets handling, dependency hygiene, treating external content as data | ★Security Engineer, Software Architect, Software Developer, QA Tester, DevOps Engineer, Code Reviewer |
| `threat-modeling` | STRIDE on data flows and trust boundaries, risk rating, threat table, turning mitigations into requirements and tests | ★Security Engineer, Software Architect |
| `deployment-and-infrastructure` | Environments, choosing hosting, IaC, deploy and rollback strategies, secrets, observability, backups | ★DevOps Engineer, Software Architect |
| `performance-and-scalability` | Performance targets, measuring before optimising, common fixes, scaling patterns, load testing | ★Database Engineer, Software Architect, Code Reviewer |
| `ux-design` | Journeys, information architecture, flows, text wireframes, UI spec and design tokens, Nielsen heuristics | ★UX/UI Designer |
| `accessibility-wcag` | WCAG 2.2 AA rules (semantics, keyboard, focus, contrast, targets) plus automated and manual a11y testing | ★UX/UI Designer, Software Developer, QA Tester |

### Quality

| Skill (`.claude/skills/…`) | What it teaches | Used by |
|---|---|---|
| `test-strategy-and-automation` | Testing pyramid, mapping each AC to a test, unit/integration/e2e patterns, Playwright for e2e, test data | ★QA Tester, Software Developer, Code Reviewer |
| `exploratory-and-regression-testing` | Risk-based test plans, exploratory charters, regression suites, security smoke checks, the QA report format | ★QA Tester |

### Documentation and research

| Skill (`.claude/skills/…`) | What it teaches | Used by |
|---|---|---|
| `technical-writing` | Plain, task-oriented writing, audience-first structure, consistent terminology, docs-as-code | ★Documentation Specialist, Meta Agent, Business Analyst, Software Architect, Technical Researcher |
| `installation-and-setup-guides` | Prerequisites, step-by-step install/config/run, verification steps, troubleshooting | ★Documentation Specialist, Software Developer, DevOps Engineer |
| `user-manuals` | Feature walkthroughs written from the user stories, screenshots, FAQs, glossary | ★Documentation Specialist, Business Analyst |
| `release-notes-and-changelog` | Semantic versioning, Keep a Changelog, release notes built from stories, bugs and commits | ★Documentation Specialist, Project Manager, DevOps Engineer |
| `technical-research` | Framing the question, trusted sources, verification, comparison tables, the research brief template with citations | ★Technical Researcher, Orchestrator, Business Analyst, Software Architect |

### Team building (meta)

| Skill (`.claude/skills/…`) | What it teaches | Used by |
|---|---|---|
| `agent-authoring` | Subagent file format and frontmatter reference, description and prompt blueprint, tool, model and skill choices, how to keep the roster in sync and validate it | ★Meta Agent |
| `skill-authoring` | SKILL.md format and fields, descriptions that trigger correctly, supporting files, wiring skills to agents, substitution pitfalls | ★Meta Agent |

## 2b. Employee requirements (applies to all 14 agents)

| Requirement | Where it lives in each agent file | Team-wide standard |
|---|---|---|
| Clearly defined role and responsibilities | `## Role`, `## Responsibilities` | Ownership table in `company-conventions` |
| Individual instructions and objectives | `## Instructions`, `## Objectives` (numbered, checkable) | — |
| Defined tasks and expected deliverables | `## Tasks and deliverables` (Task, When, Deliverable table with exact paths), `## Definition of done` | Templates in the domain skills |
| Communication and collaboration rules | `## Communication and collaboration` (receives from, hands off to, consults, rules, out of scope) | Communication charter in `handoff-and-reporting` |
| Reporting responsibilities to the Project Manager | `## Reporting to the Project Manager`, `## Final report` | Final report format and PM inbox protocol in `handoff-and-reporting` |
| CEO approval of major decisions | `## Guardrails` (major decisions go up as `NEEDS_DECISION`; never publish or deploy without approval) | `management-and-approval`, enforced by `.claude/hooks/ceo_approval_gate.py` |

`python3 scripts/validate_team.py` fails if any agent is missing one of these sections, has no Task, When, Deliverable table, or doesn't describe its reporting line to the `project-manager`.

## 3. Skill matrix (agent × skill)

`●` = preloaded via `skills:`. Regenerate it with `python3 scripts/validate_team.py --matrix`.

| Skill | business-analyst | code-reviewer | database-engineer | devops-engineer | documentation-specialist | meta-agent | orchestrator | project-manager | qa-tester | security-engineer | software-architect | software-developer | technical-researcher | ux-ui-designer | # |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| accessibility-wcag |  |  |  |  |  |  |  |  | ● |  |  | ● |  | ● | 3 |
| agent-authoring |  |  |  |  |  | ● |  |  |  |  |  |  |  |  | 1 |
| api-contract-design |  |  |  |  | ● |  |  |  | ● | ● | ● | ● |  |  | 5 |
| architecture-and-adr |  | ● | ● | ● |  |  |  |  |  |  | ● | ● |  |  | 5 |
| backend-development |  |  |  |  |  |  |  |  |  |  |  | ● |  |  | 1 |
| bug-triage |  |  |  |  |  |  |  | ● | ● |  |  | ● |  |  | 3 |
| build-and-ci |  |  |  | ● |  |  |  |  |  |  | ● | ● |  |  | 3 |
| code-review |  | ● |  |  |  |  |  |  |  | ● | ● |  |  |  | 3 |
| coding-standards |  | ● | ● |  |  |  |  |  |  |  | ● | ● |  |  | 4 |
| company-conventions | ● | ● | ● | ● | ● | ● | ● | ● | ● | ● | ● | ● | ● | ● | 14 |
| database-design |  |  | ● |  |  |  |  |  |  |  | ● | ● |  |  | 3 |
| delivery-workflow | ● | ● | ● | ● | ● | ● | ● | ● | ● | ● | ● | ● | ● | ● | 14 |
| deployment-and-infrastructure |  |  |  | ● |  |  |  |  |  |  | ● |  |  |  | 2 |
| diagramming-with-mermaid | ● |  |  | ● | ● |  |  |  |  |  | ● |  |  |  | 4 |
| expert-routing-and-synthesis |  |  |  |  |  |  | ● | ● |  |  |  |  |  |  | 2 |
| exploratory-and-regression-testing |  |  |  |  |  |  |  |  | ● |  |  |  |  |  | 1 |
| frontend-development |  |  |  |  |  |  |  |  |  |  |  | ● |  | ● | 2 |
| git-workflow |  | ● | ● | ● | ● | ● |  | ● | ● |  | ● | ● |  |  | 9 |
| handoff-and-reporting | ● | ● | ● | ● | ● | ● | ● | ● | ● | ● | ● | ● | ● | ● | 14 |
| installation-and-setup-guides |  |  |  | ● | ● |  |  |  |  |  |  | ● |  |  | 3 |
| management-and-approval | ● | ● | ● | ● | ● | ● | ● | ● | ● | ● | ● | ● | ● | ● | 14 |
| performance-and-scalability |  | ● | ● |  |  |  |  |  |  |  | ● |  |  |  | 3 |
| project-planning-and-tracking |  |  |  |  |  |  |  | ● |  |  | ● |  |  |  | 2 |
| release-notes-and-changelog |  |  |  | ● | ● |  |  | ● |  |  |  |  |  |  | 3 |
| requirements-elicitation | ● |  |  |  |  |  |  | ● |  |  |  |  |  | ● | 3 |
| secure-coding |  | ● |  | ● |  |  |  |  | ● | ● | ● | ● |  |  | 6 |
| skill-authoring |  |  |  |  |  | ● |  |  |  |  |  |  |  |  | 1 |
| tech-stack-selection |  |  |  |  |  |  |  |  |  |  | ● |  | ● |  | 2 |
| technical-research | ● |  |  |  |  |  | ● |  |  |  | ● |  | ● |  | 4 |
| technical-writing | ● |  |  |  | ● | ● |  |  |  |  | ● |  | ● |  | 5 |
| test-strategy-and-automation |  | ● |  |  |  |  |  |  | ● |  |  | ● |  |  | 3 |
| threat-modeling |  |  |  |  |  |  |  |  |  | ● | ● |  |  |  | 2 |
| user-manuals | ● |  |  |  | ● |  |  |  |  |  |  |  |  |  | 2 |
| user-stories-and-acceptance-criteria | ● |  |  |  |  |  |  | ● | ● |  |  | ● |  | ● | 5 |
| ux-design |  |  |  |  |  |  |  |  |  |  |  |  |  | ● | 1 |
| **skills per agent** | **10** | **11** | **9** | **12** | **11** | **8** | **6** | **11** | **12** | **8** | **20** | **18** | **7** | **9** | |
| **skills per agent** | **10** | **11** | **9** | **12** | **11** | **8** | **6** | **11** | **12** | **8** | **20** | **18** | **7** | **9** | |

36 skills in total. 31 are shared by two or more agents. 5 are used by a single agent: `agent-authoring`, `backend-development`, `exploratory-and-regression-testing`, `skill-authoring`, `ux-design`.

## 4. Agent configuration summary

| Agent | Model | Tools | Skills | Writes to |
|---|---|---|:-:|---|
| `orchestrator` | opus | Agent(team), Read, Glob, Grep, WebSearch, WebFetch | 4 | nothing (answers only) |
| `meta-agent` | opus | Read, Glob, Grep, Write, Edit, Bash, WebFetch | 6 | `.claude/agents/`, `.claude/skills/`, `CLAUDE.md`, `docs/expert-roster.md`, `scripts/validate_team.py` |
| `project-manager` | opus | Agent(team), Read, Glob, Grep, Write, Edit, Bash | 9 | `project/brief.md`, `status.md`, `backlog.md`, `sprints/` |
| `business-analyst` | opus | Read, Glob, Grep, Write, Edit, WebSearch, WebFetch | 8 | `project/specs/` |
| `software-architect` | opus | Read, Glob, Grep, Write, Edit, Bash, WebSearch, WebFetch | 18 | `project/architecture/`, backlog tasks, design verdicts in `project/reviews/` |
| `software-developer` | sonnet | Read, Glob, Grep, Write, Edit, Bash | 16 | `src/`, `tests/unit`, `tests/integration`, build config, `project/handoffs/` |
| `qa-tester` | sonnet | Read, Glob, Grep, Write, Edit, Bash | 10 | `tests/e2e/`, `project/qa/` |
| `documentation-specialist` | sonnet | Read, Glob, Grep, Write, Edit, Bash | 9 | `README.md`, `CHANGELOG.md`, `docs/user/`, `docs/technical/`, `docs/releases/` |
| `ux-ui-designer` | sonnet | Read, Glob, Grep, Write, Edit, WebFetch | 7 | `project/design/` |
| `security-engineer` | opus | Read, Glob, Grep, Bash, Write, Edit, WebSearch, WebFetch | 6 | `project/security/` |
| `devops-engineer` | sonnet | Read, Glob, Grep, Write, Edit, Bash | 10 | `.github/`, `infra/`, Docker files, `.env.example`, runbook/deployment docs |
| `database-engineer` | sonnet | Read, Glob, Grep, Write, Edit, Bash | 7 | `migrations/`, data-access code, `data-model.md`, seeds |
| `code-reviewer` | opus | Read, Glob, Grep, Bash, Write, Edit | 9 | `project/reviews/` |
| `technical-researcher` | sonnet | Read, Glob, Grep, Write, Edit, WebSearch, WebFetch | 5 | `project/research/` |

### Notes

- **Leaders.** `orchestrator` (answers questions) and `project-manager` (delivers products) are the two coordinators. They are the only agents with the `Agent` tool. Run them as the main thread (`claude --agent orchestrator`) so that their `Agent(...)` allowlist is enforced. As subagents they can still delegate: nesting is allowed up to 3 levels by default.
- **Least privilege.** The `orchestrator` has no write tools. Reviewers (`code-reviewer`, `security-engineer`) and the `technical-researcher` may write only to their own report folder and append to the PM inbox. QA never edits product code.
- **Validation.** `python3 scripts/validate_team.py` checks frontmatter keys, skill references, names, preload limits and the coordinator allowlists. It must print `OK` after every change to the team.
