---
name: deployment-and-infrastructure
description: Environments, hosting options, infrastructure as code, deployment strategies, secrets management, observability (logs, metrics, health checks, alerts), backups and rollback. Use when planning or implementing how software is deployed and operated.
---

# Deployment and infrastructure

## Environments

| Env | Purpose | Deployed from | Data |
|---|---|---|---|
| local | Development | working tree (docker compose) | seed/fake |
| staging | Pre-release verification by QA | `main` (automatic) | anonymised/fake |
| production | Users | tagged release (after human approval) | real |

Environments differ **only in configuration** (12-factor). The same artifact (container image) is promoted from staging to production.

## Hosting decision (record it in an ADR)

| Option | Good for |
|---|---|
| PaaS (Render, Fly.io, Railway, Heroku-style, Azure App Service, Cloud Run) | Most small and medium web apps: least ops work |
| Containers on managed Kubernetes | Many services, platform team, complex scaling |
| Serverless functions | Spiky or event-driven workloads |
| Static hosting + CDN | Static frontends (SPA/SSG) |

Default to the simplest option that meets the NFRs.

## Infrastructure as code

- Define all cloud resources in code (`infra/`: Terraform/OpenTofu, Pulumi, Bicep, or the platform's config file). No hand-made production resources.
- Run `plan` (or the equivalent) in CI. Applying to production requires human approval.

## Deployment strategy

- Make deployments automated, repeatable and reversible: rolling or blue-green, with health checks gating traffic.
- Run DB migrations as an explicit step before the new code serves traffic, and keep them backwards compatible (expand/contract).
- Document a **rollback plan** for every release: previous image tag plus a migration rollback or a forward fix.

## Secrets

Keep secrets in the platform secret store or a secret manager (GitHub Secrets for CI). Inject them at runtime, rotate them periodically, and give each environment its own secrets. Never bake secrets into images.

## Observability

- **Health:** a `/healthz` liveness and a `/readyz` readiness endpoint.
- **Logs:** structured JSON to stdout, collected centrally, retention defined.
- **Metrics:** the four golden signals (latency, traffic, errors, saturation).
- **Alerts:** on SLO breaches and error spikes, routed to a human, each with a short runbook.
- **Tracing:** for multi-service systems (OpenTelemetry).

## Data protection

Automated backups, a tested restore procedure (restore at least once before go-live), and encryption at rest and in transit.

## Deliverables

The deployment view in `project/architecture/overview.md`, `infra/`, CI/CD workflows, `docs/technical/deployment.md` (with documentation-specialist) and `docs/technical/runbook.md`.
