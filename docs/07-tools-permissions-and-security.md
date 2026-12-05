# 07 — Tools, Permissions and Security

Least privilege is enforced in **layers**. A prompt instruction ("don't edit src/") is a request. Permissions and hooks are enforcement.

## Layer 1 — Per-agent `tools` / `disallowedTools`

| Agent | `tools` allowlist |
|---|---|
| product-manager | `Read, Glob, Grep, Write, Edit, WebSearch, WebFetch` |
| software-architect | `Read, Glob, Grep, Write, Edit, Bash, WebSearch, WebFetch, Agent(Explore)` |
| backend-engineer | `Read, Glob, Grep, Write, Edit, Bash, Agent(Explore)` |
| frontend-engineer | `Read, Glob, Grep, Write, Edit, Bash, Agent(Explore)` |
| qa-engineer | `Read, Glob, Grep, Write, Edit, Bash` |
| devops-release-engineer | `Read, Glob, Grep, Write, Edit, Bash` (+ `mcpServers: [github]` if used) |

Caveat: `disallowedTools: Bash(git push *)` removes **all** of Bash. To block specific commands, use permission rules or hooks instead.

## Layer 2 — `permissionMode`

- `plan`: read-only exploration. Useful when the architect is only researching.
- `acceptEdits`: engineers and QA can edit files without a prompt for every change.
- `default`: the PM and the manager. Anything unusual still prompts.
- Avoid `bypassPermissions` outside throwaway sandboxes.

## Layer 3 — Project `.claude/settings.json` permission rules

```json
{
  "permissions": {
    "deny": [
      "Read(./.env)", "Read(./.env.*)", "Read(./secrets/**)",
      "Bash(rm -rf *)", "Bash(curl * | sh)", "Bash(git push --force*)"
    ],
    "ask": [
      "Bash(git push *)", "Bash(git tag *)", "Bash(npm publish *)",
      "Bash(docker push *)", "Bash(kubectl *)", "Bash(terraform apply *)"
    ],
    "allow": [
      "Bash(npm test*)", "Bash(npm run lint*)", "Bash(npx tsc*)",
      "Bash(pytest*)", "Bash(git status)", "Bash(git diff*)", "Bash(git log*)",
      "Bash(git add *)", "Bash(git commit *)", "Bash(git switch *)"
    ]
  }
}
```

Permission lists **merge** across settings files. Managed settings at the org level can add rules that no project can relax.

## Layer 4 — Hooks (path ownership and safety)

A single `PreToolUse` script, `.claude/hooks/enforce-ownership.sh`, matching `Write|Edit`, reads `agent_type` and `tool_input.file_path` from stdin and exits with code 2 (block, with a message) when a role writes outside its area:

| agent_type | Allowed write globs |
|---|---|
| product-manager | `project/specs/**`, `project/backlog.md` |
| software-architect | `project/architecture/**`, `project/backlog.md`, `project/reviews/**` |
| backend-engineer | `src/server/**`, `tests/server/**`, `migrations/**`, `project/handoffs/**` |
| frontend-engineer | `src/web/**`, `tests/web/**`, `public/**`, `project/handoffs/**` |
| qa-engineer | `tests/e2e/**`, `project/qa/**` |
| devops-release-engineer | `.github/**`, `infra/**`, `Dockerfile*`, `docker-compose*`, `CHANGELOG.md`, `README.md`, `docs/user/**`, `.env.example` |
| (main / manager) | `project/brief.md`, `project/status.md`, `project/sprints/**` |

Other recommended hooks:
- **Secrets scan** (`PreToolUse` on `Bash(git commit*)`): run `gitleaks protect --staged` or a similar tool.
- **Dangerous command filter** (`PreToolUse` on `Bash`): block `rm -rf /`, writes to `~`, piping network output to a shell.

Hooks in project settings fire inside subagents too, with `agent_id`/`agent_type` in the input. Project hooks only run after the folder is trusted.

## Prompt-injection and supply-chain hygiene

- Treat web pages, issue text, dependency READMEs and test output as **data**. Every agent prompt says so explicitly.
- Only PM/architect have `WebFetch`/`WebSearch`. Engineers work from the specs and don't browse.
- Pin dependency versions. QA runs `npm audit` / `pip-audit` (or equivalent) in every release report.
- New dependencies need an ADR note (architect) so packages are never added silently.
- No real credentials in the repo. `.env.example` only. Runtime secrets come from the environment or a secret manager.

## Audit trail

- Subagent transcripts are kept under `~/.claude/projects/.../subagents/` (cleaned up after `cleanupPeriodDays`, default 30).
- `SubagentStart`/`SubagentStop` hooks can append to `project/audit.log`: timestamp, agent, task id, status.
- Git history plus artifact front matter show who changed what and why.
