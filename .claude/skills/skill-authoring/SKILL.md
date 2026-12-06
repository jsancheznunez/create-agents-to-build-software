---
name: skill-authoring
description: How to create and improve Claude Code skills for this company - folder layout, SKILL.md frontmatter, writing a description that triggers correctly, progressive disclosure with supporting files, sharing one skill across agents, and validation. Use when adding a new skill or improving an existing one.
---

# Skill authoring

The full field and feature reference is in `.claude/skills/skill-authoring/reference.md`. Read it before you use an advanced field.

## What a skill is (in this company)

A skill is a reusable playbook: a procedure, checklist, template or body of standards that **several agents share**. It is written once in `.claude/skills/<skill-name>/SKILL.md`, and every agent that needs it lists it in its `skills:` frontmatter.

Create a skill when:
- The same instructions would otherwise be copied into two or more agents.
- An agent body or CLAUDE.md section has grown into a long procedure.
- A repeatable task needs a template or checklist.

## Layout

```
.claude/skills/<skill-name>/
  SKILL.md        required - frontmatter + concise instructions (keep under ~500 lines; ours aim for < 150)
  reference.md    optional - long reference material, read only when needed
  examples.md     optional
  templates/      optional - files to copy
  scripts/        optional - helper scripts the skill tells the agent to run
```

## SKILL.md frontmatter used in this company

```yaml
---
name: <skill-name>            # lowercase-hyphenated, same as the folder name
description: <What it provides>. Use when <situations that should load it>.
---
```

- The **description decides when the skill loads.** It is always in context, and the body loads only when the skill is used or preloaded. Say *what* it is and *when* to use it, with concrete trigger words. `description` plus `when_to_use` are truncated at 1,536 characters in total.
- **Do not** set `disable-model-invocation: true` on a skill that agents preload: such skills cannot be preloaded.
- Advanced fields (`allowed-tools`, `context: fork`, `agent`, `paths`, `arguments`, `model`, `effort`, `hooks`) are documented in the reference file. Use them only with a clear reason.

## Writing the body

1. Start with the purpose in one or two lines.
2. Then the procedure, checklists, templates and rules, concrete and with paths.
3. Explain *why* for non-obvious rules.
4. Write for every agent that will load it. Where behaviour differs per role, add a short "Per-role use" section.
5. Move long tables or examples into supporting files and reference them by relative path.
6. **Avoid substitution syntax by accident.** In SKILL.md, a dollar sign followed by a digit, by the word ARGUMENTS or by a declared argument name is replaced at load time. An exclamation mark directly followed by a backtick-quoted command **runs that command** when the skill loads. Write prices and shell variables carefully, or put such text in a supporting file.

## Wiring a skill to agents

1. Add the skill name to the `skills:` list of every agent that uses it.
2. Update the skill matrix in `docs/expert-roster.md`.
3. Run `python3 scripts/validate_team.py`. It checks that every referenced skill exists, that names match their folders, and that no skill is orphaned.

## Improving a skill

Change it when an agent repeatedly makes the same mistake that the skill should prevent, or when standards change. Keep it concise. A skill is not a textbook, and every preloaded line costs context for each agent that loads it.
