---
name: backend-development
description: Building server-side functionality - API endpoints, request validation, business logic layering, authentication and authorisation, data access, background jobs and integration tests. Use when implementing or fixing backend code.
---

# Backend development

## Default stack

Python 3.12+ with FastAPI, Pydantic v2 for validation, SQLAlchemy 2.x + Alembic for data, and pytest + httpx for tests. This is the tech-stack-selection language policy. Use another stack only if an ADR says so.

## Layering (per feature module)

```
routes/controllers -> validate input, call service, map result/errors to HTTP
services           -> business rules and transactions; no HTTP objects
repositories/db    -> data access only; parameterised queries / ORM
domain/types       -> entities, value objects, shared types (often generated from contracts)
```

## Implementing an endpoint (checklist)

1. Read the story ACs and the OpenAPI operation in `project/architecture/contracts/`.
2. Write or extend tests first: a service unit test plus an API integration test (happy path, validation, authz, not found).
3. Validate the request body, params and query against a schema (Pydantic models by default), matching the contract exactly.
4. **Authenticate, then authorise:** check that the caller may act on *this* resource (object-level authz), not just that they are logged in.
5. Implement the business logic in the service. Use transactions for multi-step writes.
6. Return the documented status codes and the problem-details error format.
7. Paginate lists and cap their size.
8. Add structured logs for key business events, with no PII.
9. Run the formatter, linter, type check and tests.

## Authentication and sessions

- Use a proven library or provider. Never implement crypto yourself.
- Hash passwords with Argon2id or bcrypt. Make tokens short-lived. Use cookies with `HttpOnly`, `Secure`, `SameSite`.
- Rate-limit login, password reset and other abuse-prone endpoints.

## Background jobs and integrations

- Make jobs idempotent and retryable with backoff. Record failures for inspection.
- Put timeouts on every outbound call. Wrap third-party APIs behind an adapter interface so they can be mocked in tests.
- Read secrets for integrations from the environment only.

## Testing

- **Unit:** services and domain logic, with fast tests and no network.
- **Integration:** real HTTP layer plus a test database (container or SQLite equivalent), reset between tests.
- **Contract:** validate responses against the OpenAPI schema where tooling allows.
- Put tests under `tests/unit/` and `tests/integration/`, mirroring the `src/` structure.
