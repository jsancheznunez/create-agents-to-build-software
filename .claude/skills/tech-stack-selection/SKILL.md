---
name: tech-stack-selection
description: Criteria and process for choosing languages, frameworks, databases, hosting and third-party libraries, and recording the choice. Use when a technology decision is needed or when comparing alternatives.
---

# Tech stack selection

## Process

1. **List the requirements that matter:** platform, NFRs, team and AI familiarity, hosting constraints, licence, budget, integration needs.
2. **Shortlist 2-4 candidates.** Always include the "boring, mainstream" option.
3. **Score them** in a weighted matrix (below), using evidence: docs, release history, issue activity, benchmarks. Note the source of each fact.
4. **Decide and record** in an ADR (see the architecture-and-adr skill).
5. **Pin versions** in the manifest and note them in the ADR.

## Scoring matrix

| Criterion | Weight | Notes |
|---|---|---|
| Fit to requirements and NFRs | 5 | Does it do the job without heroics? |
| Maturity and stability | 4 | Version >= 1.0, release cadence, breaking-change history |
| Ecosystem and community | 4 | Libraries, answers, maintainers, recent activity |
| AI/team familiarity | 4 | Mainstream stacks mean fewer hallucinated APIs and faster delivery |
| Security track record | 3 | CVE history, security policy |
| Operability | 3 | Hosting options, observability, ease of deployment |
| Licence and cost | 3 | OSI licence compatible with the product, pricing at scale |
| Performance | 2 | Usually only matters if an NFR demands it |

## Sensible defaults (when the requirements don't demand otherwise)

| Need | Default |
|---|---|
| Web app (full-stack TypeScript) | Node.js LTS + TypeScript, React (Vite or Next.js), Express/Fastify or Next API routes |
| Python backend / data-heavy | Python 3.12+, FastAPI, SQLAlchemy, Pydantic |
| Relational data | PostgreSQL (SQLite for prototypes and single-user tools) |
| Testing | Vitest/Jest + Testing Library, pytest, Playwright for e2e |
| Packaging | Docker + docker compose for local and dev |
| CI | GitHub Actions |

## Dependency rules

- Each new runtime dependency needs a reason. Prefer the standard library or an existing dependency.
- Avoid abandoned packages (no release in more than 12 months, unanswered security issues).
- Check the licence: avoid AGPL/GPL in closed-source products unless the human approves.
- Check the exact package name for typosquatting before installing.
