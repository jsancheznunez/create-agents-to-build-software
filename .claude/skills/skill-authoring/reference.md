# Skill reference (Claude Code)

Source: https://code.claude.com/docs/en/skills (checked 2026-12). This file is not loaded automatically; it is read on demand, so the syntax shown here is safe to include.

## Locations and precedence
Enterprise (managed) > personal `~/.claude/skills/<name>/SKILL.md` > project `.claude/skills/<name>/SKILL.md`. Nested `<subdir>/.claude/skills/` load when Claude first touches files in that subdir. Plugin skills are invoked as `/plugin:skill`. Legacy `.claude/commands/*.md` still works. Reserved: the folder name `synced`, and the `anthropic-skills` prefix.

## Frontmatter fields (all optional; `description` recommended)
| Field | Meaning |
|---|---|
| `name` | Command name (defaults to the directory name). No control characters or `<` `>`. |
| `description` | What it does and when to use it. Combined with `when_to_use`, truncated at 1,536 chars in the listing. |
| `when_to_use` | Extra trigger context appended to the description. |
| `argument-hint` | Autocomplete hint, e.g. `[issue-number]`. |
| `arguments` | Named positional arguments for `$name` substitution. |
| `disable-model-invocation` | `true` = only the user can invoke it; it also **cannot be preloaded** by subagents. |
| `user-invocable` | `false` hides it from the `/` menu (Claude can still use it). |
| `allowed-tools` | Tools usable without permission prompts while the skill is active. |
| `disallowed-tools` | Tools removed while the skill is active. |
| `model` / `effort` | Model and effort for the turn when invoked with `/name`. |
| `context: fork` + `agent` | Run the skill as a forked subagent of the given type (default `general-purpose`); `background: false` waits for the result. |
| `hooks` | Hooks scoped to the skill. |
| `paths` | Globs that activate the skill only when matching files are involved. |
| `shell` | `bash` or `powershell` for injected commands. |
| `metadata`, `license`, `compatibility` | Accepted, not acted on. |

Unknown fields are ignored. Outside Claude Code (claude.ai uploads, the Skills API), only `name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools` are allowed.

## Loading behaviour
- Names and descriptions are always in context (the listing budget is ~1% of the context window); the body loads on use.
- After invocation the content stays in the conversation. On compaction, the first 5,000 tokens of each invoked skill are re-attached (25,000 total).
- Subagents preload the full content of skills listed in their `skills:` field (first 32).
- Edits apply within the session; `/reload-skills` if a new skill is not detected.

## Dynamic content in SKILL.md
- `$ARGUMENTS`: all arguments; `$ARGUMENTS[N]` or `$N`: positional (0-based); `$name`: named argument. If no placeholder is used, arguments are appended as `ARGUMENTS: <value>`.
- `${CLAUDE_SKILL_DIR}`, `${CLAUDE_PROJECT_DIR}`, `${CLAUDE_SESSION_ID}`, `${CLAUDE_EFFORT}`.
- A line with `!` followed by a backtick-quoted command is replaced by the command's output before Claude sees it; a failing command aborts the invocation (append `|| true`).
- Escape a literal dollar sign with a backslash (`\$1.00`).
