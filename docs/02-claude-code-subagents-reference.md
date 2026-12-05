# 02 — Claude Code Subagents: Technical Reference

Researched against the official docs (`code.claude.com/docs/en/sub-agents`, `/hooks`, `/settings`) and Claude Code **2.1.337**. Where a feature needs a minimum version, it is noted.

## What a subagent is

A subagent is a Markdown file with YAML frontmatter. The **frontmatter** configures it (name, tools, model and so on). The **body** is its system prompt. When the main session delegates to it (through the `Agent` tool), it runs in a **fresh context window**. It gets:

- its own system prompt (the file body)
- the task message written by the caller
- `CLAUDE.md` (unless `omitClaudeMd: true`)
- a git status snapshot
- any skills listed in `skills:`, preloaded

It does **not** see the parent conversation. Anything it needs must be in the task message or in files it can read. When it finishes, only its final report goes back to the caller.

## File locations and precedence

Highest priority wins when two definitions share a `name`:

1. Managed settings (organisation-wide)
2. `--agents '<json>'` CLI flag (current session only)
3. `.claude/agents/` in the project ← **we will use this**
4. `~/.claude/agents/` (all of a user's projects)
5. A plugin's `agents/` directory

Notes:
- `.claude/agents/` is scanned recursively. Subfolders are only for organisation, because identity comes from `name`.
- Files hot-reload within seconds.
- A file is **skipped** if: there is no `name`; `---` is not on line 1; `name` contains `:`, starts with `-` or is over 256 chars; `description` is missing; or the YAML is invalid. `/doctor` reports duplicates.
- Plugin-provided agents ignore `hooks`, `mcpServers` and `permissionMode`. Keep our team as **project agents** so those fields work.

## Frontmatter fields

Only `name` and `description` are required. Field names are case-sensitive camelCase, and **unknown fields are silently ignored**. To find a typo, run `claude --debug` and search for `does not recognize or apply`.

| Field | Values | Use in our company |
|---|---|---|
| `name` | unique id, no `:` | `product-manager`, `software-architect`, … |
| `description` | text | Tells the orchestrator **when** to delegate. Keep it short, start with the trigger, and add "Use proactively when…" |
| `tools` | allowlist (comma string or YAML list) | Least-privilege per role. Leave it out to inherit all tools (avoid this) |
| `disallowedTools` | denylist | E.g. remove `Write`/`Edit` from reviewers. Note: `Bash(git push *)` here removes **all** of Bash |
| `model` | `opus`, `sonnet`, `haiku`, `fable`, full id, `inherit` | Per-role model choice (see [08](08-model-selection-and-cost.md)) |
| `permissionMode` | `default`, `acceptEdits`, `auto`, `dontAsk`, `bypassPermissions`, `plan`, `manual` | `plan` for read-only roles, `acceptEdits` for engineers |
| `maxTurns` | int | Stops runaway loops. Output is marked partial and can be resumed |
| `effort` | `low` … `max` | Higher for architect, lower for routine QA reruns |
| `skills` | list of skill names | Preload company playbooks (e.g. `coding-standards`) |
| `mcpServers` | names or inline configs | E.g. GitHub MCP only for DevOps |
| `hooks` | hook config | Hooks that apply only while this agent runs (e.g. auto-lint after edits) |
| `memory` | `user`, `project`, `local` | Persistent per-agent memory. Adds Read/Write/Edit |
| `background` | bool | Always run in the background |
| `isolation` | `worktree` | Run in a temporary git worktree. **Base is the default branch**, not HEAD |
| `omitClaudeMd` | bool (≥2.1.271) | Skip CLAUDE.md for very narrow agents |
| `autoCompactWindow` | int ≥ 100000 (≥2.1.296) | Tune when long-running agents compact their context |
| `color` | `red` `blue` `green` `yellow` `purple` `orange` `pink` `cyan` | Display only. Gives each employee a visual identity |
| `initialPrompt` | text | Only when the agent is the **main** session (`--agent`) |
| `experimental.cacheTtl` | `5m` / `1h` (≥2.1.248) | Prompt-cache TTL for long-lived agents |

### Minimal example

```markdown
---
name: qa-engineer
description: QA engineer. Use proactively after any feature is implemented to write/run tests and produce a QA report.
tools: Read, Grep, Glob, Bash, Write, Edit
model: sonnet
permissionMode: acceptEdits
maxTurns: 60
color: yellow
---
You are Quinn, the QA Engineer at <company>. ...
```

## How delegation works

- **Automatic:** the orchestrator picks a subagent by matching the task against each agent's `description`.
- **Explicit:** "Use the qa-engineer subagent to …", or an @-mention: `@agent-qa-engineer`.
- **Whole session as an agent:** `claude --agent engineering-manager`, or `"agent": "engineering-manager"` in `.claude/settings.json`. The CLI flag overrides the setting.
- **Restricting which agents can be spawned:** a main-thread agent can list `tools: Agent(product-manager, software-architect, …), Read, Bash`.
- **Nesting:** subagents can spawn subagents up to **3 levels** below the main conversation by default (`CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH`; `1` disables nesting). Concurrency defaults to ≥20 (`CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS`).
- **Foreground vs background:** a foreground agent blocks the caller and passes permission prompts through. A background agent runs concurrently. Custom subagents start in the background by default.
- **Resuming:** `SendMessage` to the agent id/name continues it with its context intact. Transcripts are stored at `~/.claude/projects/{project}/{sessionId}/subagents/agent-{id}.jsonl`.
- **Forks:** `/subtask` (or `subagent_type: "fork"`) inherits the full conversation. Useful for side quests, but they are *not* our role agents.

## Built-in subagents (useful alongside the team)

| Agent | Purpose |
|---|---|
| `Explore` | Fast read-only codebase search (no Edit/Write). Skips CLAUDE.md |
| `Plan` | Read-only research for plan mode |
| `general-purpose` | All tools, inherits the model |
| `claude`, `claude-code-guide`, `statusline-setup`, `web-fetch` | Utility agents |

Our role agents can call `Explore` themselves, so they don't fill their own context with search results.

Built-ins can be disabled with `permissions.deny: ["Agent(Explore)"]`, or with `CLAUDE_CODE_DISABLE_EXPLORE_PLAN_AGENTS=1`.

## Multi-agent features beyond subagents

- **Agent teams:** coordinated teammates that a lead supervises. When teams are enabled, a subagent spawned with a `name` becomes a teammate (unless it is a fork or uses isolation). Hooks: `TeammateIdle`, `TaskCreated`, `TaskCompleted`.
- **`SendMessage`:** named agents can message each other directly.
- **Background agents / agent view:** many independent sessions, monitored from one place.
- **Task tools** (`TaskCreate`, `TaskUpdate`, `TaskList`): a shared task list, a natural fit for the company backlog.

We start with **plain subagents plus file-based hand-offs** because that is the most deterministic setup. Agent teams are an upgrade path (see [14](14-implementation-roadmap.md)).

## Hooks relevant to the team

Events: `SessionStart`, `UserPromptSubmit`, `PreToolUse`, `PostToolUse`, `PostToolUseFailure`, `SubagentStart`, `SubagentStop`, `TaskCreated`, `TaskCompleted`, `TeammateIdle`, `Stop`, `PreCompact`, `WorktreeCreate`, `SessionEnd`, and others.

- `SubagentStart` / `SubagentStop` match on the agent's `name`. A `SubagentStop` hook that exits with code 2 (or returns `decision: "block"`) **prevents the agent from finishing**. This is our main tool for enforcing a Definition of Done.
- A `Stop` hook inside an agent's frontmatter is converted to `SubagentStop`.
- Hook input carries `agent_id` and `agent_type`, so one global script can apply rules per role.

## Settings and environment variables

- Settings precedence: managed → `--settings` → `.claude/settings.local.json` → `.claude/settings.json` → `~/.claude/settings.json`. Permission lists **merge** across files.
- Model resolution order: the model passed on the call → the agent's `model` field → `CLAUDE_CODE_SUBAGENT_MODEL` → the parent's model.
- Useful env vars: `CLAUDE_CODE_SUBAGENT_MODEL`, `CLAUDE_CODE_SUBAGENT_EFFORT`, `CLAUDE_CODE_EFFORT_LEVEL`, `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH`, `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS`.

## Official best practices (summarised)

- Design focused subagents. Each should excel at one thing.
- Keep `description` short. More than ~15k tokens of custom descriptions in total triggers a startup warning. Put detail in the body.
- Grant only the tools a role needs.
- Check project agents into version control.
- Use subagents when output is verbose or you need enforced restrictions. Keep tasks that need back-and-forth with the human in the main thread.
- Enforce hard limits with real controls (permissions, hooks), not only prompt instructions.
