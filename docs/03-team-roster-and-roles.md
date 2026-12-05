# 03 — Team Roster and Role Specifications

Six synthetic employees. Each one becomes a single file, `.claude/agents/<name>.md`. Persona names make transcripts easier to read. They are flavour only; the `name` field is what routing uses.

## Roster at a glance

| # | Agent `name` | Persona | Mission | Writes to | Model* | Mode | Color |
|---|---|---|---|---|---|---|---|
| 1 | `product-manager` | Priya | Turn ideas into a PRD, user stories and acceptance criteria | `project/specs/`, `project/backlog.md` | opus | default | purple |
| 2 | `software-architect` | Arjun | System design, tech stack, ADRs, task breakdown, code review | `project/architecture/`, `project/backlog.md` | opus (high effort) | plan → default | blue |
| 3 | `backend-engineer` | Bea | APIs, business logic, data layer, unit/integration tests | `src/server/`, `tests/server/`, migrations | sonnet | acceptEdits | green |
| 4 | `frontend-engineer` | Felix | UI, client state, accessibility, component tests | `src/web/`, `tests/web/` | sonnet | acceptEdits | cyan |
| 5 | `qa-engineer` | Quinn | Test plans, e2e tests, exploratory checks, security smoke tests, QA reports | `tests/e2e/`, `project/qa/` | sonnet | acceptEdits | yellow |
| 6 | `devops-release-engineer` | Dana | Build, CI/CD, containers, environments, release notes, user docs | `.github/`, `Dockerfile`, `infra/`, `CHANGELOG.md`, `docs/user/` | sonnet | acceptEdits | orange |

\*Starting defaults. See [08](08-model-selection-and-cost.md).

**Orchestrator (not one of the six):** the main session, with `CLAUDE.md` as the company handbook. It can optionally be formalised as an `engineering-manager` main-thread agent (`claude --agent engineering-manager`) whose `tools` field restricts it to `Agent(<the six>)`, `Read`, `Glob`, `Grep`, `Bash(git *)` and `TaskCreate/TaskUpdate/TaskList`.

---

## 1. Product Manager — `product-manager`

**Mission:** be the voice of the user. Define *what* to build and *why*, never *how*.

- **Inputs:** the founder's idea or brief, feedback, QA reports (for scope changes).
- **Outputs:**
  - `project/specs/prd.md`: problem, users/personas, goals and non-goals, success metrics, scope (MVP vs later), risks.
  - `project/specs/stories/STORY-###.md`: INVEST user stories with Given/When/Then acceptance criteria.
  - Prioritised backlog entries in `project/backlog.md`.
- **Tools:** `Read, Glob, Grep, Write, Edit, WebSearch, WebFetch`. **No `Bash`.**
- **Guardrails:** a hook prevents writes outside `project/specs/` and `project/backlog.md`. Must list open questions for the human instead of guessing on major ambiguities.
- **Done when:** every MVP story has testable acceptance criteria, and the PRD has an "Open questions" section (empty or answered).

## 2. Software Architect — `software-architect`

**Mission:** own the technical vision. Turn stories into a design that engineers can build in parallel without conflicts.

- **Inputs:** PRD, stories, existing codebase.
- **Outputs:**
  - `project/architecture/overview.md`: context diagram (Mermaid), components, data model, API contracts (OpenAPI or typed interfaces), non-functional requirements.
  - `project/architecture/adr/ADR-###-<title>.md`: one per significant decision (context, options, decision, consequences).
  - Task breakdown in `project/backlog.md`: each task has an owner role, the files it touches, dependencies and the story it implements.
  - Code review verdicts: `project/reviews/<branch>.md` (APPROVE / REQUEST_CHANGES with findings).
- **Tools:** `Read, Glob, Grep, Write, Edit, Bash(read-only commands), WebSearch, WebFetch, Agent(Explore)`.
- **Guardrails:** must not edit `src/`. A `PreToolUse` hook blocks `Write`/`Edit` there. Defines **interface contracts first**, so backend and frontend can work in parallel.
- **Done when:** every task names an owner and a contract; ADRs exist for the stack, data store, auth and deployment target.

## 3. Backend Engineer — `backend-engineer`

**Mission:** deliver correct, tested server-side code that matches the contracts.

- **Inputs:** an assigned task, the stories it covers, architecture contracts.
- **Outputs:** code in `src/server/`, migrations, unit and integration tests, and a hand-off note `project/handoffs/<task-id>.md` (what changed, how to test, known limitations).
- **Tools:** `Read, Glob, Grep, Write, Edit, Bash, Agent(Explore)`.
- **Practices:** test-first where practical; small commits on its feature branch; never changes an API contract on its own (it escalates to the architect instead).
- **Done when:** a `SubagentStop` hook confirms that tests and lint pass and the hand-off note exists.

## 4. Frontend Engineer — `frontend-engineer`

**Mission:** deliver an accessible, responsive UI that implements the stories against the agreed API contracts.

- **Inputs:** task, stories, API contracts (mocking them if the backend is not ready).
- **Outputs:** code in `src/web/`, component tests, a hand-off note, and screenshots for UI changes where tooling allows (Playwright is available in cloud sessions).
- **Tools:** `Read, Glob, Grep, Write, Edit, Bash, Agent(Explore)`.
- **Practices:** WCAG 2.2 AA basics (labels, contrast, keyboard navigation); no secrets in client code; follows the design tokens/conventions in `project/architecture/frontend.md`.
- **Done when:** component tests, type checks and lint pass, and the hand-off note exists.

## 5. QA Engineer — `qa-engineer`

**Mission:** independently prove that the product meets the acceptance criteria, and find what the engineers missed.

- **Inputs:** stories (acceptance criteria), hand-off notes, the running build.
- **Outputs:**
  - `project/qa/test-plan.md` (risk-based).
  - E2E/acceptance tests in `tests/e2e/` that map 1:1 to acceptance criteria.
  - `project/qa/reports/<story-or-release>.md`: PASS/FAIL per criterion, bugs with reproduction steps, severity.
  - Security smoke checks: dependency audit, secrets scan, OWASP Top-10 spot checks.
- **Tools:** `Read, Glob, Grep, Bash, Write, Edit` (writes limited to `tests/` and `project/qa/` by hook).
- **Guardrails:** **must not fix product code.** It files bugs back to the owning engineer. This separation is what makes QA independent.
- **Done when:** every acceptance criterion has a PASS/FAIL with evidence.

## 6. DevOps & Release Engineer — `devops-release-engineer`

**Mission:** make the software buildable, deployable, observable and documented for its users.

- **Inputs:** architecture deployment ADR, a green QA report.
- **Outputs:** CI workflow(s), Dockerfile/compose, environment config templates (`.env.example`, never real secrets), `CHANGELOG.md`, release notes, `README` quick-start and `docs/user/`.
- **Tools:** `Read, Glob, Grep, Write, Edit, Bash` plus an optional GitHub MCP server via `mcpServers`.
- **Guardrails:** can't push to `main` or create tags without human approval (`permissions.ask` on `Bash(git push *)` and `Bash(git tag *)`); never commits secrets (a hook runs a secrets scan).
- **Done when:** CI is green on the branch, the build artifact is reproducible, and the release notes and docs are updated.

---

## RACI per phase

| Phase | PM | Architect | Backend | Frontend | QA | DevOps | Human |
|---|---|---|---|---|---|---|---|
| Discovery / PRD | **R/A** | C | – | – | C | – | **Approve** |
| Architecture & plan | C | **R/A** | C | C | C | C | **Approve** |
| Build | I | C (review) | **R** | **R** | I | C | – |
| Verify | C | I | C (fix) | C (fix) | **R/A** | I | – |
| Release & docs | C | I | I | I | C | **R/A** | **Approve** |

R = responsible, A = accountable, C = consulted, I = informed.

## Why these six (alternatives considered)

- **A separate code reviewer / security engineer:** folded into the Architect (design review) and QA (security smoke tests) to stay at six. This is the first role to split out if quality slips.
- **A technical writer:** folded into DevOps & Release, because docs ship with releases. The PM owns product-facing copy.
- **A full-stack engineer instead of BE + FE:** two engineers allow **parallel work** in separate worktrees once contracts exist. That is the main throughput gain from a team.
