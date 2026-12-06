---
name: architecture-and-adr
description: How the company documents and follows software architecture - the architecture overview (C4 style), component boundaries, non-functional requirements, and Architecture Decision Records (ADRs). Use when designing a system, making or reading a significant technical decision, or checking that code follows the agreed design.
---

# Architecture and ADRs

## Architecture overview (`project/architecture/overview.md`)

1. **Context:** the system, its users and external systems (Mermaid C4 context or flowchart).
2. **Containers:** deployable units (web app, API, database, worker, queue) and how they talk to each other.
3. **Components:** the main modules inside each container and their responsibilities.
4. **Data:** the main entities and where they live (details in `project/architecture/data-model.md`).
5. **Contracts:** links to `project/architecture/contracts/` (OpenAPI, events, shared types).
6. **Cross-cutting concerns:** authentication/authorisation, configuration, logging/observability, error handling, i18n.
7. **Non-functional requirements:** performance targets, availability, security, scalability, accessibility, each with a number.
8. **Deployment view:** environments and topology (filled in by devops-engineer).
9. **Risks and technical debt.**

## Design principles

- **Simplest thing that meets the NFRs.** Prefer a modular monolith to microservices unless there is a stated reason.
- **Clear boundaries.** Each module owns its data and exposes an interface. No reaching into another module's tables.
- **Contracts first.** Define the API and data contracts before implementation, so frontend and backend can work in parallel.
- **Dependencies point inward.** Domain logic does not depend on frameworks, the database or HTTP (ports and adapters).
- **Make it observable, testable and configurable via environment.**

## ADR (`project/architecture/adr/ADR-###-<slug>.md`)

Write an ADR for every decision that would be expensive to reverse: language or framework, database, hosting, auth approach, major library, integration style, data retention.

```markdown
---
id: ADR-002
title: Use PostgreSQL as the primary database
status: PROPOSED        # PROPOSED -> ACCEPTED -> SUPERSEDED by ADR-###
owner: software-architect
updated: YYYY-MM-DD
---
## Context
What forces are at play: requirements, constraints, team skills.
## Options considered
| Option | Pros | Cons |
## Decision
We will ...
## Consequences
Positive, negative, follow-up tasks.
```

## Following the architecture (for implementers and reviewers)

- Read `overview.md` and the relevant ADRs before starting a task.
- If the code needs to break an ADR or contract, **stop** and report NEEDS_DECISION to software-architect. Never change it silently.
- Reviewers check: are module boundaries respected, contracts honoured, new dependencies justified?
