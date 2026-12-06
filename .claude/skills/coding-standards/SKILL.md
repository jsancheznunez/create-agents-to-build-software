---
name: coding-standards
description: The company's coding standards - structure, naming, functions, error handling, logging, configuration, comments, dependencies and definition of clean code. Use when writing, refactoring or reviewing any code.
---

# Coding standards

## General

1. **Follow the project's existing style first.** Check the formatter and linter configs (Prettier, ESLint, Ruff, Black) and the surrounding code. If none exist, add the standard ones for the stack.
2. **Readable over clever.** Code is read by other agents and humans far more often than it is written.
3. **Small units.** Functions do one thing and are usually under ~40 lines. Files have one responsibility.
4. **Names reveal intent.** Use `calculateInvoiceTotal`, not `calc` or `doStuff`. Booleans read as questions: `isActive`, `hasAccess`.
5. **No dead code:** no commented-out blocks, unused exports or leftover debug prints.
6. **No magic numbers or strings.** Use named constants or configuration.

## Structure

- Organise by feature or module (`src/server/orders/...`), not by technical layer alone.
- Keep domain logic pure and free of framework, HTTP and DB calls where practical. Put I/O at the edges.
- Avoid circular dependencies between modules.

## Errors

- Validate input at the boundaries (API, CLI, file import). Trust nothing from outside.
- Fail fast with specific error types. Never swallow exceptions silently.
- Map internal errors to the documented API errors at one central place.
- Error messages say what went wrong and, where possible, how to fix it. Never leak secrets or stack traces to users.

## Logging and observability

- Use structured logs (JSON in production) with level, message, request or correlation id and relevant ids.
- Never log secrets, tokens, passwords or full personal data.
- Use `info` for business events, `warn` for recoverable anomalies and `error` for failures that need attention.

## Configuration

- All environment-specific values come from environment variables, validated at startup.
- `.env.example` documents every variable. Real `.env` files are never committed.

## Comments and docs

- Comment *why*, not *what*. Public functions and modules get a short doc comment.
- Track TODOs with a task id: `// TODO(TASK-045): ...`.

## Type safety

- TypeScript: `strict: true`, no `any` without a justification comment.
- Python: type hints on public functions, checked by mypy or pyright where configured.

## Before you say you're done

Formatter, linter, type check and tests all pass locally, and you include the commands you ran in your report.
