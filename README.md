# create-agents-to-build-software
A team of AI synthetic employees using Claude Code to plan, develop, test, and document software applications.

## The team

There are 14 Claude Code subagents in [`.claude/agents/`](.claude/agents). They share 33 skills in [`.claude/skills/`](.claude/skills):

- **Core:** project-manager, business-analyst, software-architect, software-developer, qa-tester, documentation-specialist
- **Coordination:** orchestrator (any question goes in, one combined answer comes out) and meta-agent (creates and improves agents and skills)
- **Specialists:** ux-ui-designer, security-engineer, devops-engineer, database-engineer, code-reviewer, technical-researcher

[`CLAUDE.md`](CLAUDE.md) explains the team, the delivery pipeline and how to use it.

## Quick start

```bash
# Ask the whole team anything; the orchestrator brings in the right experts
claude --agent orchestrator

# Have the project manager deliver a product end to end (with human approval gates)
claude --agent project-manager

# Validate the agent and skill configuration
python3 scripts/validate_team.py --matrix
```

## Incident reporting prototype (product built by the team)

An independent community incident reporting app (not an official County service, fictional demo data, not for real use) lives in this repository.
Run it without Docker: `python3 scripts/devctl.py local` (details and Docker Compose: [`docs/incident-app/run-guide.md`](docs/incident-app/run-guide.md)).
Overview, user guide, technical notes and limitations: [`docs/incident-app/`](docs/incident-app/README.md); changes: [`CHANGELOG.md`](CHANGELOG.md).

## Documentation

Research and design docs for the virtual software company are in [`docs/`](docs/README.md). The implemented roster and the skill matrix are in [`docs/expert-roster.md`](docs/expert-roster.md).
