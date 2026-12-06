---
name: api-contract-design
description: Designing and honouring API contracts - REST resource design, OpenAPI specs, status codes, error format, pagination, versioning, and the rule that contracts are frozen during a build. Use when designing, implementing, testing, securing or documenting an API.
---

# API contract design

## Where contracts live

`project/architecture/contracts/`. Examples: `openapi.yaml`, `events.md`, `shared-types.ts`. The software-architect owns them. Other roles **read** them and propose changes through NEEDS_DECISION.

## REST conventions

- Resources are plural nouns: `/api/v1/orders`, `/api/v1/orders/{id}/items`.
- Methods: `GET` (read, safe), `POST` (create or action), `PUT` (replace), `PATCH` (partial update), `DELETE`.
- JSON in and out, with `camelCase` field names (or the project's documented choice, used consistently).
- Timestamps are ISO-8601 in UTC. Money is a string or an integer in minor units plus a currency.
- Idempotency: `PUT`/`DELETE` are idempotent. For retryable `POST`s, accept an `Idempotency-Key` header.

## Status codes

| Code | Use |
|---|---|
| 200 / 201 / 204 | OK / Created (with `Location` header) / No content |
| 400 | Malformed request or validation failure |
| 401 / 403 | Not authenticated / authenticated but not allowed |
| 404 | Not found, also used to hide resources the caller may not see |
| 409 | Conflict (duplicate, version mismatch) |
| 422 | Semantically invalid (if the project distinguishes it from 400) |
| 429 | Rate limited |
| 500 | Unexpected server error (never leak stack traces) |

## Error format (RFC 9457 problem details)

```json
{ "type": "https://example.com/problems/validation", "title": "Validation failed",
  "status": 400, "detail": "email is invalid", "errors": [{"field": "email", "message": "must be a valid email"}] }
```

## Pagination, filtering and sorting

`GET /orders?limit=50&cursor=abc&status=open&sort=-createdAt`, returning `{ "data": [...], "nextCursor": "..." }`. Always cap `limit`.

## Versioning and change rules

- Version in the path (`/v1`). Additive changes (new optional fields, new endpoints) are non-breaking.
- Removing or renaming fields, changing types or making something required is **breaking**: it needs a new version or a deprecation period, plus an ADR.
- **Contracts are frozen during a build sprint.** Developers implement them exactly. Changes go back to software-architect.

## Per-role use

- **Developer:** validate every input against the contract, return the documented errors, and add a contract test.
- **QA:** test every endpoint for happy path, validation, authz (401/403/404) and pagination limits.
- **Security:** check that authn/authz is declared per operation and that no sensitive fields are over-exposed.
- **Docs:** generate or write the API reference from the OpenAPI file, with examples.
