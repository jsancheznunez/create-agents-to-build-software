---
name: tech-stack-selection
description: Criteria and process for choosing languages, frameworks, databases, hosting and third-party libraries, and recording the choice. Use when a technology decision is needed or when comparing alternatives.
---

# Tech stack selection

## Language policy: Python first

**Use Python when it is appropriate**, which is the default for this company. Python is the first choice for:
- backends and APIs
- command-line tools
- scripts and automation, including the company's own tooling
- data processing, integrations and AI/ML work
- tests and test tooling

Choose another language only for a concrete reason, and record the reason in the stack ADR:
- **Browser UI:** client-side code must be JavaScript/TypeScript. Prefer server-rendered Python (Jinja2 templates, optionally with HTMX) when the UI is simple. Use React with TypeScript only when the UI needs rich client-side interactivity.
- **Platform requirements:** mobile apps, browser extensions, or an existing codebase in another language.
- **Measured requirements:** a performance or concurrency NFR that Python demonstrably cannot meet, or a client mandate.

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
| Backend / REST API | **Python 3.12+**, FastAPI, Pydantic v2, SQLAlchemy 2.x + Alembic |
| Web app with a simple UI | Python (FastAPI or Django) with server-rendered Jinja2 templates (+ HTMX) |
| Web app with a rich client-side UI | Python API backend + React with TypeScript (Vite) frontend |
| CLI tool | Python with `argparse` (standard library) or Typer; packaged with `pyproject.toml` |
| Scripts, automation, data | Python (standard library first; pandas/polars for tabular data) |
| Relational data | PostgreSQL (SQLite for prototypes and single-user tools) |
| Testing | pytest (unittest if the project must be stdlib-only); Playwright for Python for e2e; Vitest + Testing Library only for a TypeScript frontend |
| Python tooling | `uv` (or venv + pip) for environments, Ruff for lint and format, mypy for types, `pyproject.toml` as the single config file |
| Packaging | Docker + docker compose for local and dev |
| CI | GitHub Actions |

## Dependency rules

- Each new runtime dependency needs a reason. Prefer the standard library or an existing dependency.
- Avoid abandoned packages (no release in more than 12 months, unanswered security issues).
- Check the licence: avoid AGPL/GPL in closed-source products unless the human approves.
- Check the exact package name for typosquatting before installing.
