# 09 — Memory and Context Management

Subagents start with an **empty conversation**. What they know comes from the sources below, in roughly this order of reliability.

| Source | Scope | Use it for |
|---|---|---|
| Agent file body (system prompt) | One role, always | Identity, responsibilities, procedures, output format |
| `CLAUDE.md` | Every agent (unless `omitClaudeMd`) | Company handbook: roster, pipeline, conventions, commands |
| Preloaded `skills:` | Named agents | Longer playbooks, e.g. `coding-standards`, `adr-writing`, `test-strategy` |
| The delegation message | One task | Task-specific context (hand-off template) |
| Repo artifacts | Shared, persistent | Specs, ADRs, hand-offs: the **real** team memory |
| `memory:` field (`project`/`user`/`local`) | One agent, across sessions | Lessons learned per role, e.g. "this repo's tests need `--runInBand`" |

## Guidelines

- **Keep `CLAUDE.md` lean** (under a few hundred lines). Every agent loads it. Put role-specific detail in the agent body or in skills.
- **Use `memory: project`** for engineers and QA, so they keep repo-specific know-how. Review those memory files periodically, like any other team docs. `memory` adds Read/Write/Edit, so check this against role restrictions (the ownership hook still applies).
- **Durable state goes in files.** `project/status.md` lets work survive context compaction, session restarts and handing over between humans.
- **Short final reports.** Subagent results land in the orchestrator's context. Many long reports fill it quickly.
- **Resume instead of restart.** When an agent hit `maxTurns` or needs a follow-up, `SendMessage` to it keeps its context. Use a new agent when you want a fresh, unbiased view (e.g. a re-review).
- **Compaction:** long-running agents can tune `autoCompactWindow`. A `PreCompact` hook can ensure `project/status.md` is up to date before compaction.

## Suggested skills to author (in `.claude/skills/`)

| Skill | Preloaded by | Content |
|---|---|---|
| `company-conventions` | all | Naming, artifact front matter, status vocabulary, hand-off/report format |
| `prd-and-stories` | product-manager | PRD structure, INVEST, Given/When/Then examples |
| `architecture-and-adr` | software-architect | ADR template, C4/Mermaid conventions, review checklist |
| `coding-standards` | backend, frontend | Language style, error handling, logging, testing pyramid, commit format |
| `test-strategy` | qa-engineer | Risk-based testing, AC→test mapping, bug template, security smoke list |
| `release-checklist` | devops-release-engineer | CI requirements, semver, changelog (Keep a Changelog), docs checklist |
