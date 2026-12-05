# 10 — Quality Gates, Hooks and Testing Strategy

## Definition of Done per role (enforced by `SubagentStop`)

A `SubagentStop` hook matched on the agent name runs a check script. If the script exits with **code 2**, the agent is told why and **cannot stop** until it fixes the problem. This is the strongest quality lever in Claude Code.

| Agent | DoD check script verifies |
|---|---|
| product-manager | Each `STORY-*.md` has ≥1 `Given/When/Then` AC; PRD has "Open questions" |
| software-architect | `overview.md` exists; each backlog task has `owner`, `story`, `files`; ADRs have a `status` |
| backend-engineer | `npm test`/`pytest` for server passes; lint + typecheck pass; hand-off file for the task exists |
| frontend-engineer | Component tests + typecheck + lint pass; hand-off file exists |
| qa-engineer | QA report exists; every AC of the story in scope appears in the report table |
| devops-release-engineer | CI config validates; build succeeds; `CHANGELOG.md` has an entry for the version |

Guard against infinite loops: the script should allow the stop after N consecutive blocks (keep a counter in a temp file) and report `BLOCKED`.

## Example hook wiring (`.claude/settings.json`)

```json
{
  "hooks": {
    "PreToolUse": [
      { "matcher": "Write|Edit",
        "hooks": [{ "type": "command", "command": ".claude/hooks/enforce-ownership.sh" }] }
    ],
    "PostToolUse": [
      { "matcher": "Write|Edit",
        "hooks": [{ "type": "command", "command": ".claude/hooks/format-changed-file.sh" }] }
    ],
    "SubagentStop": [
      { "matcher": "backend-engineer|frontend-engineer",
        "hooks": [{ "type": "command", "command": ".claude/hooks/dod-engineer.sh" }] },
      { "matcher": "qa-engineer",
        "hooks": [{ "type": "command", "command": ".claude/hooks/dod-qa.sh" }] }
    ],
    "SubagentStart": [
      { "hooks": [{ "type": "command", "command": ".claude/hooks/audit-log.sh start" }] }
    ]
  }
}
```

Check the exact matcher syntax and JSON input/output fields against the hooks docs when implementing. Hook scripts read JSON on stdin: `agent_type`, `agent_id`, `tool_name`, `tool_input` and so on.

## Testing pyramid owned by the team

| Layer | Owner | Tooling (stack-dependent) | When it runs |
|---|---|---|---|
| Unit | BE / FE engineers | Vitest/Jest, pytest | Every task (DoD) |
| Integration / API contract | Backend engineer | Supertest, pytest + test DB, schema validation against the OpenAPI spec | Every backend task |
| Component | Frontend engineer | Testing Library | Every frontend task |
| E2E / acceptance | QA engineer | Playwright (pre-installed in cloud sessions) | Per story and per release |
| Security smoke | QA engineer | Dependency audit, secrets scan, authz checks | Per release |
| CI | DevOps | GitHub Actions running all of the above | Every push/PR |

## Independence principle

The engineer who writes the code writes the *unit* tests. QA writes the *acceptance* tests from the **stories**, not from the code, so misunderstandings get caught. QA never edits `src/`. Engineers never edit `tests/e2e/`.

## Review checklist (architect)

1. Implements the referenced story/ACs, and nothing more (no scope creep).
2. Matches the contracts and ADRs. No undocumented new dependencies.
3. Error handling, input validation, authz on every endpoint.
4. Tests are meaningful (not just snapshots), and the edge cases are covered.
5. Readability: naming, small functions, no dead code.
6. Performance red flags: N+1 queries, unbounded lists, sync I/O in hot paths.
7. Security: injection, XSS, secrets, insecure defaults.

## Metrics to track per sprint

- Stories done vs planned. Review rounds per task. Bugs found by QA vs after release.
- Turns and tokens per agent. Number of escalations to the human.
- DoD hook blocks per agent (a high count means the prompt or skill needs tuning).
