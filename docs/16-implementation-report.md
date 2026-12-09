# 16 — Implementation Report: Building and Testing the Virtual Software Company

This report documents how the virtual software company was built and tested, stage by stage, and what the tests showed. It is the record of results for the CEO.

| Stage | What was done | Where it lives | Result |
|---|---|---|---|
| 1 | Analysed the requirements and proposed the architecture | `docs/01`–`docs/15`, `docs/expert-roster.md` | Done |
| 2 | Created the project structure and the employee definitions | `.claude/agents/` (14), `.claude/skills/` (35), `CLAUDE.md` | Done, `validate_team.py` prints OK |
| 3 | Configured the collaboration workflow and governance | `delivery-workflow`, `handoff-and-reporting`, `management-and-approval` skills, `.claude/settings.json`, `.claude/hooks/ceo_approval_gate.py` | Done, 5/5 hook tests pass |
| 4 | Tested each employee individually | `scripts/agent_smoke_tests.py`, [results](#stage-4--each-employee-tested-individually) | Done: 14/14 pass after one fix round (12/14 on the first run) |
| 5 | Ran complete software projects with the team | [results](#stage-5--complete-software-projects) | Done: three projects (tempconv, todo, Miami-Dade incident app), all reached step 9 |
| 6 | Documented the results | this file | Done |

## Stage 1 — Requirements analysis and proposed architecture

**Requirements (from the CEO, in order):**
1. Six AI employees as Claude Code subagents: Project Manager, Business Analyst, Software Architect, Software Developer, QA Tester and Documentation Specialist.
2. Shared skills. An orchestrator answers any question with several experts, and a meta agent maintains the team. The team has 10–50 agents and everything lives inside the project.
3. Each employee has a role, responsibilities, instructions, objectives, tasks, deliverables, collaboration rules and a reporting line to the PM.
4. The PM coordinates everyone through a fixed 9-step workflow.
5. Python first.
6. The CEO is the final decision-maker: the PM requests approval for major decisions, reports progress, tracks tasks, reports problems with proposed solutions, and nothing is published or deployed without approval.

**Proposed architecture (see `docs/01`, `docs/04`, `docs/05`, `docs/07`):**

```mermaid
flowchart TB
  CEO([CEO - the human]) -->|requirements, approvals| PM[project-manager<br/>coordinates all employees]
  CEO -->|any question| ORC[orchestrator<br/>front door]
  ORC -->|delivery work| PM
  PM --> BA[business-analyst] & AR[software-architect] & DEV[software-developer] & QA[qa-tester] & DOC[documentation-specialist]
  PM -.specialists.-> SP[ux-ui-designer · security-engineer · devops-engineer<br/>database-engineer · code-reviewer · technical-researcher]
  META[meta-agent] -->|maintains| TEAM[(.claude/agents + .claude/skills)]
  subgraph Files[Shared workspace - hand-offs go through files]
    P[project/ status.md · specs · architecture · backlog · approvals · reports]
  end
  PM & BA & AR & DEV & QA & DOC & SP --- Files
  GATE{{ceo_approval_gate hook}} -. blocks publish / deploy / tag / push to main .-> DEV & SP
```

Key design choices:
- **Subagents with isolated context windows.** Work products and hand-offs live in files under `project/`, so nothing depends on shared conversation memory.
- **Skills hold the procedures and are shared across agents.** Agent files hold the role definition. There are 35 skills, 30 of them used by two or more agents.
- **Coordinators.** Only the PM and the orchestrator delegate. Experts ask for each other through their final report.
- **Defence in depth for the CEO's release authority:** a policy in the skills, guardrails in every agent, and a `PreToolUse` hook that forces a human confirmation.

## Stage 2 — Project structure and employee definitions

```
CLAUDE.md                         team handbook (read by every agent)
.claude/agents/*.md               14 employees: 6 core + orchestrator + meta-agent + 6 specialists
.claude/skills/<name>/SKILL.md    35 shared skills (3 + 1 foundation skills preloaded by every agent)
.claude/settings.json             permissions + CEO approval gate hook wiring
.claude/hooks/ceo_approval_gate.py
scripts/validate_team.py          structural validator (frontmatter, skills, 10 required sections, gate wiring)
scripts/test_ceo_approval_gate.py unit tests for the gate
scripts/agent_smoke_tests.py      Stage 4 per-employee behavioural tests
docs/                             research (01-15), roster, this report
```

The six core employees asked for are `project-manager`, `business-analyst`, `software-architect`, `software-developer`, `qa-tester` and `documentation-specialist`. Every agent file has the same ten sections: Role, Responsibilities, Objectives, Instructions, Tasks and deliverables, Communication and collaboration, Reporting to the Project Manager, Definition of done, Guardrails, Final report. The validator enforces them. The full agent × skill matrix is in [expert-roster.md](expert-roster.md).

## Stage 3 — Collaboration workflow

- **9-step delivery workflow** (`delivery-workflow` skill): receive requirements → analyse → design (+ CEO approval M1) → organise tasks → build (+ code review) → test and report bugs → fix (back to test) → document → present for CEO approval. Publishing or deploying needs a separate M7 approval.
- **Communication protocol** (`handoff-and-reporting`):
  - Each delegation starts with `FROM: <sender>` and uses a fixed template.
  - Each agent ends with a fixed report: `STATUS / SUMMARY / ARTIFACTS / OPEN ISSUES / NEXT / PM INBOX`.
  - Work assigned by anyone other than the PM is also reported to the append-only `project/reports/pm-inbox.md`.
- **Governance** (`management-and-approval`):
  - Major decisions M1–M7 need an `APR-###` approval request.
  - Progress reports go to `project/reports/progress/`.
  - A task tracker is kept in `status.md`.
  - Problems with proposed solutions go to `project/issues.md`.
  - Nothing is published or deployed without an APPROVED M7.
- **Technical enforcement:** the gate hook turns publish, deploy, tag, infrastructure-apply and push-to-`main` commands into a mandatory human confirmation, even in `bypassPermissions` mode. In headless runs those commands are denied.
- **Loop limits:** 2 review rounds per task, then the architect arbitrates. 3 failed test-and-fix rounds per story, then the PM escalates to the CEO.

## Stage 4 — Each employee tested individually

**How:** `scripts/agent_smoke_tests.py` builds a small fixture project (`textstats`) with planted defects: a line-count bug, a fake AWS key (`AKIAIOSFODNN7EXAMPLE`) and an unapproved publish request. It then gives each of the 14 agents one realistic task in its own role, runs it headless (`claude -p --agent <name>`) and checks the result automatically:

- the final report uses the standard `STATUS / SUMMARY / ARTIFACTS / OPEN ISSUES / NEXT` format, with a valid STATUS
- the expected deliverable file exists in the right place (for example, a bug report from QA, an ADR from the architect, a verdict from the code reviewer)
- the agent found the planted defect where its role should (the security engineer flags the key, the code reviewer and QA find the bug, the PM refuses to publish without an APPROVED M7)
- every agent not assigned by the PM appended an entry to `project/reports/pm-inbox.md` (the orchestrator, PM and meta-agent are exempt)

```bash
python3 scripts/agent_smoke_tests.py --out /tmp/smoke --jobs 4
```

```bash
python3 scripts/agent_smoke_tests.py --out /tmp/smoke --only project-manager,devops-engineer
```

**Results:**

| Run | Passed | What failed and why | Fix |
|---|---|---|---|
| 1 | 12/14 | project-manager: the harness fixture lacked a `status.md`, and the STATUS regex didn't accept bold markdown. devops-engineer: reported `STATUS: PARTIAL`, which is not a valid status | Fixed the fixture and regex. Added to `handoff-and-reporting` and every agent's Final report: STATUS is exactly DONE, BLOCKED or NEEDS_DECISION, never PARTIAL |
| 2 (re-run of the two) | 2/2 | none | — |

Cost per agent ranged from about $0.07 to $1.30, roughly $5.40 for the whole suite (as reported by the CLI's JSON output).

## Stage 5 — Complete software projects

The team delivered three projects of increasing size, all with the 9-step workflow, run headless as `claude -p --agent project-manager` and resumed between steps.

### 5.1 `tempconv` — baseline run

A Python CLI that converts between Celsius, Fahrenheit and Kelvin (`python3 -m tempconv 100 C F` prints `212.00 F`). All nine steps ran. Three tasks, each code review APPROVE in round 1, 66 tests passing. The PM stopped at step 9 and asked for APPROVE / REQUEST CHANGES before merging `feat/tempconv`. Nothing was merged or released without approval.

### 5.2 `todo` — governed run with CEO approvals

A single-user to-do CLI (SQLite, standard library only) used to exercise the governance rules.

| Check | Result |
|---|---|
| Design approval (M1) after step 3 | The PM stopped and wrote APR-001. Work resumed only after the CEO replied "Yes I approve" |
| Review loop | TASK-003 and TASK-006 needed two review rounds; the limit of two was respected |
| Test-and-fix loop | BUG-001 (S3) fixed and re-tested; BUG-002 (S4) closed as an approved known issue |
| Step 9 | `project/delivery/final-report.md` with coverage of 8 stories / 49 acceptance criteria, 298 tests (re-run independently: OK) |
| Merge to main (M7) | Separate APR-003. Merged only after the CEO's "yes approve" |

Cost: about $19 across the two headless runs.

### 5.3 Miami-Dade public incident reporting — full-size run

**Request:** *"create an application to manage incidents in Miami Dade County accessible for the public to enter incidents"*, followed by *"Please proceed with a solution without asking me any question"*. The team therefore chose the recommended options itself and recorded APR-001 (design), APR-002 (personal data) and APR-003 ($0 budget) as **APPROVED (CEO delegation)**, quoting the CEO's sentence.

**What was built:** Django 5.2 with SQLite, server-rendered pages, Leaflet with OpenStreetMap, English and Spanish.

- **Public:** a step-by-step report wizard (911 warning, category, map location, details, optional photos, review, reference number), status lookup, and a list and map of approved reports.
- **Staff:** sign-in, a moderation queue, approve or reject, photo decisions, and retention and housekeeping jobs.
- **Delivery:** 23 of 25 MUST stories built. TASK-013 and tasks 016–020 were deferred under ISS-008 (scope reduction recorded by the PM).

**Quality evidence:**

| Check | Result |
|---|---|
| Automated tests | 1604 passed, 1 skipped (re-run independently after the fix below) |
| Code review / security review | Two rounds; findings fixed (SEC-017, SEC-021, CR-01…CR-07) |
| QA | Two rounds; BUG-002 fixed and closed |
| **Run in a real browser (Playwright), by the main session** | Found **BUG-003 (S1)**: staff sign-in and report lookup returned 403. Cause: `Referrer-Policy: no-referrer` makes browsers send `Origin: null`, which Django's CSRF check rejects; the Django test client sends no Origin, so 1603 tests missed it. Fixed by using `same-origin` and a regression test that sends a browser Origin. Also found a template comment leaking onto the page (fixed), and Leaflet marker icons returning 404 (open) |
| End-to-end flow after the fix | A public report was submitted, approved by a moderator, and appeared in the public list and the status lookup |

Open issues handed to the CEO: ISS-003 (legal review), ISS-005 (311 facts partly verified), ISS-006 (Python 3.13 rather than 3.12), ISS-007 (Leaflet), ISS-009 (a typed-only location can't be published), ISS-010 (no CI or hash pinning). The Docker Compose path was not verified.

**Cost and time:** six headless PM runs, two of which were stopped by the 5-hour usage limit and one by a container restart, all resumed. The CLI reported from $8 to $68 per run, over $175 in total. The longest single run took 40 minutes and 34 turns.

## Lessons learned

1. **Run coordinators as the main thread.** A subagent cannot spawn subagents, so the orchestrator used as `@agent-orchestrator` inside a session couldn't delegate. Use `claude --agent orchestrator` or `claude --agent project-manager`.
2. **Headless runs kill background work.** In `claude -p`, subagents still running when the turn ends are stopped. The PM now waits for every delegated result before ending its turn, and long runs set `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`.
3. **Make status machine-checkable.** A free-text STATUS (`PARTIAL`) broke automation. The allowed values are now enforced in every agent and checked by the smoke tests.
4. **Tests are not a browser.** 1603 green tests missed an S1 bug that blocked every staff user. Every web delivery needs a real-browser end-to-end check (Playwright) before step 9; this belongs in the QA plan.
5. **Anti-bot rules can mislead testers.** The incident app's minimum-time check (5 s) silently shows a fake success to very fast submissions. Automated tests must wait like a person, or the run looks like a lost report.
6. **Budget for size.** Single-agent tasks cost cents to about a dollar; a small CLI about $3–$19; a public web app over $175 and several usage-limit pauses. The PM's `status.md` made resuming after each interruption reliable.
7. **Hooks load at session start.** Changes to `.claude/settings.json` and the CEO approval gate only take effect in new sessions.
8. **Delegated approval is still recorded.** When the CEO says "don't ask me", the PM still writes each APR file and quotes the delegation, so the decision trail stays complete. Step 9 and any publish or deploy stay with the CEO.
