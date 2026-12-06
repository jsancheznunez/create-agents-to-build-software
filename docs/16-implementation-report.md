# 16 — Implementation Report: Building and Testing the Virtual Software Company

This report documents how the virtual software company was built and tested, stage by stage, and what the tests showed. It is the record of results for the CEO.

| Stage | What was done | Where it lives | Result |
|---|---|---|---|
| 1 | Analysed the requirements and proposed the architecture | `docs/01`–`docs/15`, `docs/expert-roster.md` | Done |
| 2 | Created the project structure and the employee definitions | `.claude/agents/` (14), `.claude/skills/` (35), `CLAUDE.md` | Done, `validate_team.py` prints OK |
| 3 | Configured the collaboration workflow and governance | `delivery-workflow`, `handoff-and-reporting`, `management-and-approval` skills, `.claude/settings.json`, `.claude/hooks/ceo_approval_gate.py` | Done, 5/5 hook tests pass |
| 4 | Tested each employee individually | `scripts/agent_smoke_tests.py`, [results](#stage-4--each-employee-tested-individually) | STAGE4_SUMMARY |
| 5 | Ran complete software projects with the team | [results](#stage-5--complete-software-projects) | STAGE5_SUMMARY |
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

STAGE4_SECTION

STAGE5_SECTION

LESSONS_SECTION
