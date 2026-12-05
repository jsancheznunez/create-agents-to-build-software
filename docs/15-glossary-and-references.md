# 15 — Glossary and References

## Glossary

| Term | Meaning |
|---|---|
| **Subagent** | A Claude Code agent defined in `.claude/agents/*.md`, run in its own context window via the `Agent` tool |
| **Orchestrator / Engineering Manager** | The main session that routes work to subagents and enforces gates |
| **Frontmatter** | The YAML block at the top of an agent file that configures it |
| **Hand-off** | A file-based transfer of work between roles (`project/handoffs/`) |
| **Gate** | A pipeline checkpoint that needs human approval (scope, design, release) |
| **DoD** | Definition of Done: executable checks, enforced by `SubagentStop` hooks |
| **ADR** | Architecture Decision Record |
| **AC** | Acceptance Criterion (Given/When/Then) |
| **Worktree** | A separate git checkout used for parallel work (`isolation: worktree`) |
| **Skill** | A reusable playbook in `.claude/skills/` that agents can preload |
| **Fast lane** | A shortcut pipeline for trivial changes (one engineer + QA) |
| **Agent teams** | A Claude Code feature where named teammates coordinate under a lead |

## References

- Claude Code — Subagents: https://code.claude.com/docs/en/sub-agents
- Claude Code — Hooks: https://code.claude.com/docs/en/hooks
- Claude Code — Settings and permissions: https://code.claude.com/docs/en/settings
- Claude Code on the web (cloud sessions): https://code.claude.com/docs/en/claude-code-on-the-web
- Conventional Commits: https://www.conventionalcommits.org
- Keep a Changelog: https://keepachangelog.com
- Architecture Decision Records: https://adr.github.io
- OWASP Top 10: https://owasp.org/www-project-top-ten/
- WCAG 2.2: https://www.w3.org/TR/WCAG22/

## Research notes and verification

- Frontmatter fields, file locations, precedence, built-in agents and hook events were taken from the official docs on 2026-12-05 and checked against Claude Code 2.1.337.
- Some details (nesting depth, background defaults, `SendMessage` resumption, `SubagentStop` blocking) came from secondary summaries of the docs pages. **Verify them against the live docs when implementing.**
- Unknown frontmatter keys are silently ignored, so validate the agent files with `claude --debug` after writing them.
