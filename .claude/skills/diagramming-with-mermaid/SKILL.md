---
name: diagramming-with-mermaid
description: Drawing clear diagrams as code with Mermaid - context, flowchart, sequence, ER, state and deployment diagrams, kept next to the docs they explain. Use whenever a picture would explain structure, flow or data better than text.
---

# Diagramming with Mermaid

Diagrams live in Markdown as fenced `mermaid` blocks, so they are versioned, diffable and render on GitHub.

## Pick the right diagram

| Question it answers | Diagram | Typical owner |
|---|---|---|
| What is the system and who uses it? | `flowchart` (C4 context style) | software-architect |
| How does a request flow between parts? | `sequenceDiagram` | software-architect, documentation-specialist |
| What are the entities and relations? | `erDiagram` | database-engineer, software-architect |
| What steps does a user or business process take? | `flowchart` or `journey` | business-analyst, ux-ui-designer |
| What states can an object be in? | `stateDiagram-v2` | business-analyst, software-architect |
| How is it deployed? | `flowchart` with subgraphs per environment | devops-engineer |
| When does what happen? | `gantt` | project-manager |

## Examples

```mermaid
flowchart LR
  user([Customer]) -->|HTTPS| web[Web App]
  web -->|REST /api/v1| api[API Service]
  api --> db[(PostgreSQL)]
  api -->|SMTP| mail[[Email Provider]]
```

```mermaid
sequenceDiagram
  actor U as User
  participant W as Web
  participant A as API
  U->>W: Submit reset form
  W->>A: POST /v1/password-resets
  A-->>W: 202 Accepted
  W-->>U: "Check your email"
```

## Style rules

- One diagram, one question. Aim for 12 nodes or fewer, and split if larger.
- Label every arrow with what flows (protocol, message, data).
- Shapes: `([actor])`, `[service]`, `[(database)]`, `[[external system]]`.
- Use the same names as the code and docs.
- Add a one-line caption under the diagram saying what it shows.
- Check the syntax: unbalanced brackets and special characters in labels break rendering. Wrap labels with punctuation in quotes.
