# 04 — Orchestration: the Engineering Manager

The six employees need a manager to route work to them. In Claude Code that manager is the **main conversation**. Its behaviour comes from `CLAUDE.md`, and it can be packaged as a main-thread agent.

## Options compared

| Option | How | Pros | Cons |
|---|---|---|---|
| A. `CLAUDE.md` playbook (recommended start) | Main session reads `CLAUDE.md`: roster, pipeline, hand-off template, gates | Zero setup; the human talks to the manager directly | Relies on the prompt for discipline; the main session still has all tools |
| B. `engineering-manager` main-thread agent | `.claude/agents/engineering-manager.md` + `claude --agent engineering-manager` or `"agent"` in settings | Its `tools` can be restricted to `Agent(<six>)` + read/git/task tools, so it *cannot* write code itself | Two files to maintain; `initialPrompt` can start the intake automatically |
| C. Agent teams | Lead + named teammates with a shared task list | Teammates can message each other; `TeammateIdle`/`TaskCompleted` hooks | Less deterministic; adopt it after the pipeline is stable |
| D. Headless / SDK script | `claude -p` or the Agent SDK loops over pipeline phases | Fully automated CI runs | Loses interactive human gates unless built in |

**Recommendation:** start with **A**, move to **B** once the pipeline works, and evaluate **C** for larger projects.

## Engineering Manager responsibilities

1. **Intake:** clarify the brief with the human, then write `project/brief.md`.
2. **Routing:** choose the next role from the pipeline state (which artifacts exist, and their status).
3. **Delegation:** write self-contained delegation messages using the hand-off template ([05](05-collaboration-workflow.md)).
4. **Tracking:** keep `project/status.md` (or the Task tools) up to date: phase, active tasks, blockers.
5. **Gatekeeping:** stop at Gates 1–3 and ask the human. Never skip a gate.
6. **Loop control:** enforce review/QA retry limits and escalate.
7. **Reporting:** after each phase, give the human a short summary with links to the artifacts.

## Draft main-thread agent (for option B)

```markdown
---
name: engineering-manager
description: Orchestrates the six-person virtual dev team through the delivery pipeline.
tools: Agent(product-manager, software-architect, backend-engineer, frontend-engineer, qa-engineer, devops-release-engineer, Explore), Read, Glob, Grep, Write, Bash(git status), Bash(git log *), Bash(git diff *), TaskCreate, TaskUpdate, TaskList
model: opus
color: red
initialPrompt: Read project/status.md (create it if missing) and tell me where the project stands and what you propose next.
---
You are Morgan, Engineering Manager of <Company>. You never write product code...
```

`Write` is listed so the manager can keep `project/brief.md` and `project/status.md`. A `PreToolUse` hook should limit its writes to `project/`.

## State machine the manager follows

```
INTAKE → DISCOVERY → [GATE1] → DESIGN → [GATE2] → BUILD ⇄ REVIEW → VERIFY ⇄ (BUILD) → RELEASE → [GATE3] → DONE
```

The current state is stored in `project/status.md`. That way any new session, or a resumed one after context compaction, can pick up where the last one stopped.

## Routing heuristics (to encode in `CLAUDE.md`)

- Anything about *what/why*, scope or priorities → `product-manager`
- Anything about *how*: structure, technology choice, contracts, review → `software-architect`
- Server, API, DB, background jobs → `backend-engineer`
- UI, client state, styling, accessibility → `frontend-engineer`
- "Does it work?", tests, bugs, security checks → `qa-engineer`
- Build, CI, deploy, Docker, release notes, user docs → `devops-release-engineer`
- Codebase search → built-in `Explore` (cheap, read-only)
