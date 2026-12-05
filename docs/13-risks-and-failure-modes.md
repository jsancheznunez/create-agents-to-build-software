# 13 — Risks, Failure Modes and Mitigations

| # | Failure mode | Symptom | Mitigation |
|---|---|---|---|
| 1 | **Context loss between agents** | Engineer builds the wrong thing; repeats questions | Self-contained hand-off template; artifacts referenced by id; `project/status.md` |
| 2 | **Role bleed** | QA "fixes" code; PM designs DB schemas | `tools` allowlists, ownership hook, a "Not your job" section in prompts |
| 3 | **Routing ambiguity** | Wrong agent picked, or none | Sharp, non-overlapping `description`s with anti-triggers; explicit delegation from the manager |
| 4 | **Review/QA ping-pong** | Endless fix → reject cycles | Round limits (2 review, 3 QA), then human escalation |
| 5 | **Runaway cost** | Huge token usage on one task | `maxTurns`, effort levels, Explore for search, per-agent metrics |
| 6 | **Hallucinated APIs / dependencies** | Code uses non-existent libs or methods | Architect pins stack in an ADR; engineers verify via docs/tests; DoD requires tests to pass |
| 7 | **False "done"** | Agent claims success but tests fail | `SubagentStop` DoD hooks run the real checks |
| 8 | **Merge conflicts in parallel work** | Broken builds after integration | Worktrees, non-overlapping `files`, frozen contracts |
| 9 | **Prompt injection** (web pages, deps, issues) | Agent follows instructions found in content | "Data not instructions" rule; web tools only for PM/architect; deny/ask permission rules |
| 10 | **Secrets leakage** | Keys in commits/logs | Deny reading `.env`; secrets-scan hook; `.env.example` only |
| 11 | **Silent config errors** | Misspelled frontmatter field ignored | `claude --debug` check (`does not recognize or apply`); `/doctor`; a lint script for agent files |
| 12 | **Over-orchestration** | Simple changes take 6 agent hops | "Fast lane" in `CLAUDE.md`: trivial fixes go straight to one engineer + QA |
| 13 | **Stale memory** | Agent repeats outdated lessons | Review `memory:` files each sprint; date entries |
| 14 | **Human bottleneck at gates** | Work stalls | Batch gate questions; clearly state the default decision proposed |

## Pre-mortem questions before each project

- Is the scope small enough for an MVP in 1–3 sprints?
- Is the tech stack one the models know well (mainstream frameworks reduce hallucination)?
- Can the full test suite run headless in the environment (cloud session/CI)?
- Who is the human approver for each gate, and how quickly will they respond?
