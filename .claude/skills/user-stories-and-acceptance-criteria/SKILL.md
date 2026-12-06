---
name: user-stories-and-acceptance-criteria
description: Writing the product specification (PRD), INVEST user stories, Given/When/Then acceptance criteria, and prioritisation (MoSCoW / P0-P2). Use when writing, reading, implementing or testing against stories.
---

# User stories and acceptance criteria

## PRD outline (`project/specs/prd.md`)

1. Overview and problem statement
2. Users and personas
3. Goals and success metrics
4. Scope: MVP vs later (MoSCoW)
5. Functional requirements (`REQ-###`) mapped to stories
6. Non-functional requirements
7. Constraints and assumptions
8. Out of scope
9. Open questions (answered, or listed for the PM to ask the client, before step 3 starts)

## Story template (`project/specs/stories/STORY-###.md`)

```markdown
---
id: STORY-004
title: Reset forgotten password
status: DRAFT
owner: business-analyst
priority: P0
links: [REQ-007]
---
As a registered user, I want to reset my password by email so that I can regain access without contacting support.

## Acceptance criteria
- AC1: Given a registered email, when I request a reset, then I receive a link valid for 30 minutes.
- AC2: Given an unknown email, when I request a reset, then I see the same confirmation message (no account enumeration).
- AC3: Given an expired link, when I open it, then I am told it expired and can request a new one.

## Out of scope
## Notes / UX references / open questions
```

## INVEST check

Each story must be: **I**ndependent, **N**egotiable, **V**aluable, **E**stimable, **S**mall (fits one sprint, ideally one or two tasks), **T**estable.

## Acceptance criteria rules

- Write them in Given / When / Then form. Each one is testable by one automated test.
- Cover the happy path, validation errors, permissions and edge cases (empty, max length, duplicates, concurrency).
- Use concrete values: "30 minutes", not "a short time".
- Describe observable behaviour only, not implementation.

## Priority

| Level | Meaning |
|---|---|
| P0 / Must | MVP cannot ship without it |
| P1 / Should | Important, can slip one release |
| P2 / Could | Nice to have |
| Won't (this time) | Recorded as out of scope |

## Using stories in other roles

- **Developers** implement exactly the ACs. If an AC is impossible or contradicts a contract, report NEEDS_DECISION.
- **QA** maps every AC to at least one test and reports PASS/FAIL per AC.
- **Docs** writes user-manual sections from the stories, not from the code.
