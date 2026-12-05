# 14 — Implementation Roadmap (Building the Team Next)

This is the build plan for the expert agents. Each step is small and testable.

## Step 1 — Company foundation
- [ ] `CLAUDE.md`: company handbook (roster table, routing heuristics, pipeline state machine, hand-off and report templates, gates, fast lane, conventions). Keep it under ~300 lines.
- [ ] `templates/`: story, ADR, hand-off, review, QA report, bug (from [06](06-shared-workspace-and-artifacts.md)).
- [ ] `project/` skeleton with an empty `status.md` and `backlog.md`.

## Step 2 — The six agents
- [ ] `.claude/agents/product-manager.md`
- [ ] `.claude/agents/software-architect.md`
- [ ] `.claude/agents/backend-engineer.md`
- [ ] `.claude/agents/frontend-engineer.md`
- [ ] `.claude/agents/qa-engineer.md`
- [ ] `.claude/agents/devops-release-engineer.md`

Each one follows the blueprint in [11](11-agent-prompt-design.md), with the frontmatter values from [03](03-team-roster-and-roles.md) and [08](08-model-selection-and-cost.md).

## Step 3 — Guardrails
- [ ] `.claude/settings.json`: permission rules ([07](07-tools-permissions-and-security.md)) and hook wiring ([10](10-quality-gates-hooks-and-testing.md)).
- [ ] `.claude/hooks/enforce-ownership.sh`, `dod-*.sh`, `audit-log.sh`, `secrets-scan.sh`, made executable and tested with sample JSON on stdin.
- [ ] A `scripts/lint-agents.sh` that checks every agent file has `name`, `description`, `tools`, `model` and only known frontmatter keys.

## Step 4 — Skills
- [ ] `.claude/skills/company-conventions`, `prd-and-stories`, `architecture-and-adr`, `coding-standards`, `test-strategy`, `release-checklist` ([09](09-memory-and-context-management.md)).

## Step 5 — Orchestrator upgrade (optional)
- [ ] `.claude/agents/engineering-manager.md` as a main-thread agent with `Agent(...)` restrictions ([04](04-orchestration-and-engineering-manager.md)).
- [ ] Document how to start it: `claude --agent engineering-manager`.

## Step 6 — Pilot project (acceptance test for the company)
Build a small but realistic app end to end, e.g. a **task-tracker web app** (REST API + SPA + SQLite + Docker + CI):
- [ ] Gate 1 → PRD with ~5 stories
- [ ] Gate 2 → architecture + ADRs + backlog
- [ ] Parallel BE/FE build, reviews, QA report, release v0.1.0
- [ ] Retrospective: metrics from [10](10-quality-gates-hooks-and-testing.md), and updates to prompts and skills

## Step 7 — Scale-up options
- Agent teams for teammates that message each other.
- Headless pipeline runs (`claude -p` / Agent SDK) triggered from CI or scheduled tasks.
- Package the company as a **plugin** (agents + skills + templates) to reuse it across product repos. Remember that plugin agents ignore `hooks`, `mcpServers` and `permissionMode`, so put those in project settings.
- More roles when needed: Security Engineer, UX Designer, Data Engineer, Technical Writer.

## Acceptance criteria for "team built"
1. `/agents` (or `claude --debug`) lists all six agents with no ignored-field warnings.
2. Each agent passes 3 smoke tasks against its DoD.
3. Ownership hook blocks an out-of-scope write for every role (tested).
4. The pilot project reaches v0.1.0 with green CI and the human approving each gate.
