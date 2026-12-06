---
name: technical-writing
description: Principles for clear technical writing - audience first, task-oriented structure, plain language, consistent terminology, examples, docs-as-code and review. Use when writing any documentation, specification, report, prompt or explanation meant for others to read.
---

# Technical writing

## Before writing

1. **Audience:** who reads this (end user, admin, developer, executive, another agent)? What do they already know?
2. **Purpose:** what should they be able to *do* or *decide* after reading?
3. **Type** (Diátaxis): **tutorial** (learning), **how-to** (a task), **reference** (facts), **explanation** (understanding). Don't mix types in one page.

## Structure

- Put the most important thing first: the summary, the answer or the result.
- Write headings as tasks or questions ("Install on Windows", "Why PostgreSQL?").
- Number steps when order matters, and give each step one action. Show the expected result after important steps.
- Use tables for comparisons and reference data, and code blocks for anything that is typed.

## Style

- Plain language: short sentences, active voice, second person ("you"), present tense.
- Pick one term per concept and use it everywhere. Define acronyms on first use and add them to the glossary.
- Be specific: "takes about 2 minutes", "requires Node.js 22 or later".
- Leave out marketing language and filler ("simply", "just", "obviously", "easy").
- Mark notes, warnings and prerequisites clearly (`> **Note:**`, `> **Warning:**`).

## Examples

- Every concept or API gets a realistic, runnable example. Copy-paste examples must actually work, so test them.
- Use placeholders such as `<your-api-key>` and explain them. Never use real secrets.

## Docs as code

- Docs are Markdown in the repo, reviewed like code, and updated in the same change as the behaviour they describe.
- Use relative links between docs, and check that the links resolve.
- Use Mermaid for diagrams (see diagramming-with-mermaid).

## Review checklist

Accurate against the current code? Every step tested? Audience-appropriate? Consistent terminology? No secrets? Links work? Spelling and grammar checked?
