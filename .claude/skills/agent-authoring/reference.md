# Subagent frontmatter reference (Claude Code)

Source: https://code.claude.com/docs/en/sub-agents (checked 2026-12). Only `name` and `description` are required. Field names are case-sensitive camelCase. **Unknown fields are silently ignored**: run `claude --debug` and search for "does not recognize or apply" to catch typos.

| Field | Values / meaning |
|---|---|
| `name` | Unique id, max 256 chars, must not contain `:` or start with `-`. Hooks see it as `agent_type`. |
| `description` | When to delegate to this agent. Keep it short; more than ~15k tokens of custom descriptions in total triggers a warning. |
| `tools` | Allowlist (comma string or YAML list). Omitted = inherit all tools. `Agent(a, b)` restricts spawnable types only for main-thread agents (`--agent`). |
| `disallowedTools` | Denylist applied after `tools`. A specifier like `Bash(git push *)` removes the whole tool. |
| `model` | `sonnet`, `opus`, `haiku`, `fable`, a full model id, or `inherit`. |
| `permissionMode` | `default`, `acceptEdits`, `auto`, `dontAsk`, `bypassPermissions`, `plan`, `manual`. |
| `maxTurns` | Max agentic turns; output is marked partial when hit (resumable). |
| `effort` | `low`, `medium`, `high`, `xhigh`, `max` (model-dependent). |
| `skills` | Skills whose **full content** is preloaded at start (first 32 names). Not an access control: agents can still invoke other skills via the Skill tool unless `Skill` is excluded from tools. |
| `mcpServers` | Names of configured MCP servers or inline configs. |
| `hooks` | Hooks active only while this agent runs (`Stop` becomes `SubagentStop`). |
| `memory` | `user`, `project` or `local`: persistent memory for this agent (adds Read/Write/Edit). |
| `background` | `true` = always run in the background. |
| `isolation` | `worktree` = run in a temporary git worktree based on the default branch. |
| `omitClaudeMd` | `true` = skip CLAUDE.md. |
| `autoCompactWindow` | Integer >= 100000. |
| `color` | `red`, `blue`, `green`, `yellow`, `purple`, `orange`, `pink`, `cyan`. |
| `initialPrompt` | First user turn, used only when the agent runs as the main session. |
| `experimental` | Map; `cacheTtl: 5m` or `1h`. |

## Locations and precedence
Managed > `--agents` CLI JSON > `.claude/agents/` (project) > `~/.claude/agents/` (user) > plugin `agents/`. Subfolders under `.claude/agents/` are allowed and are only for organisation. A file is skipped if `---` is not on line 1, `name` or `description` is missing, or the YAML is invalid.

## Invocation
- Automatic: Claude matches the task to `description`.
- Explicit: "Use the <name> agent to ..." or `@agent-<name>`.
- Whole session: `claude --agent <name>`, or `"agent": "<name>"` in `.claude/settings.json`.
- Nesting: subagents may spawn subagents up to 3 levels below the main conversation by default (`CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH`).
- Resuming: SendMessage to the agent id or name continues it with its context intact.

## Context a subagent receives
Its system prompt (body), the task message, CLAUDE.md (unless `omitClaudeMd`), a git status snapshot, and preloaded skills. **Not** the parent conversation.
