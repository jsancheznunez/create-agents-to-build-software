# 08 — Model Selection, Effort and Cost

## Available models (Claude 5 family, as of Dec 2026)

| Alias | Model id | Profile |
|---|---|---|
| `fable` | `claude-fable-5-2` | Top tier: deepest reasoning, highest cost |
| `opus` | `claude-opus-5-5` | Strong reasoning and long-horizon agentic work |
| `sonnet` | `claude-sonnet-5-5` | Balanced: the workhorse for coding |
| `haiku` | `claude-haiku-5-5` | Fast and cheap: routine checks and searches |

Look up current pricing before you budget. It changes, so it isn't copied here.

## Resolution order

The model passed on the call → the agent's `model:` → `CLAUDE_CODE_SUBAGENT_MODEL` env → the parent's model. `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` makes the env var override every agent (handy for cheap test runs of the whole company).

## Recommended starting assignment

| Agent | Model | Effort | Rationale |
|---|---|---|---|
| Engineering Manager (main) | opus | medium | Routing and judgement, little token-heavy work |
| product-manager | opus | high | Ambiguity resolution and good acceptance criteria pay off downstream |
| software-architect | opus (or fable for greenfield/complex systems) | high | Design errors are the most expensive kind |
| backend-engineer | sonnet | medium | High-volume coding; escalate to opus for hard tasks |
| frontend-engineer | sonnet | medium | Same as backend |
| qa-engineer | sonnet | medium | Reasoning over coverage; reruns can use haiku |
| devops-release-engineer | sonnet | low–medium | Mostly well-trodden configuration |
| Explore (built-in) | inherits | – | Prefer it over role agents for searches |

## Cost-control levers

1. **Contracts first.** A good architecture doc stops engineers from exploring and rewriting.
2. **`maxTurns`** per agent (e.g. PM 30, architect 40, engineers 80, QA 60, DevOps 50).
3. **Summarised returns.** Final reports stay ≤200 words, so the orchestrator's context stays small.
4. **Delegate search to `Explore`** instead of reading whole trees into a role agent.
5. **Prompt caching:** stable system prompts and `CLAUDE.md` cache well. `experimental.cacheTtl: 1h` helps long sessions.
6. **Batch small tasks** into one engineer delegation when they touch the same files.
7. **Measure.** Log tokens and turns per agent per task (hook into `SubagentStop`) and review them each sprint.
