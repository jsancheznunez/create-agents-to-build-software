---
name: frontend-development
description: Building user interfaces - component structure, state management, calling APIs, forms and validation, loading/error/empty states, responsive layout, performance and component tests. Use when implementing UI or reviewing a UI design for feasibility.
---

# Frontend development

## When to write a JavaScript frontend at all

For simple UIs (forms, tables, dashboards), prefer server-rendered Python templates (Jinja2 with FastAPI or Django, optionally HTMX). That follows the Python-first language policy. Use the React + TypeScript structure below only when the UI needs rich client-side interactivity, and when the architect's ADR says so.

## Structure

```
src/web/
  app/ or pages/        routes / screens
  features/<feature>/   components, hooks, api calls, tests for one feature
  components/ui/        shared presentational components (buttons, inputs, modals)
  lib/                  api client, utils, config
  styles/               tokens, global styles
```

## Components

- Prefer small, typed function components. Separate presentational components from container/data components.
- Props are explicit and typed. Avoid passing huge objects "just in case".
- Reuse the design system from `project/design/` and `components/ui`. Don't invent one-off styles.
- Keep side effects in hooks, not in render logic.

## State

- Server state goes in a data-fetching library (TanStack Query, SWR, RTK Query), with caching and invalidation.
- Local UI state goes in the component. Shared client state goes in a small store (Context, Zustand), only when it is really shared.
- Derive values instead of duplicating state.

## Calling the API

- Use one typed API client in `lib/`, generated from or matched to the OpenAPI contract.
- Every request has four UI states: **loading, success, empty, error**. Design and implement all four.
- Show helpful error messages. Never render raw server errors or stack traces.
- Before the backend is ready, use mocks (MSW or fixtures) based on the contract.

## Forms

- Use labelled inputs, client-side validation that mirrors the server rules, inline error messages linked with `aria-describedby`, a submit button that is disabled while pending, and protection against double submission.

## Responsive design and performance

- Mobile-first CSS. Test widths of 360, 768 and 1280 px.
- Lazy-load routes and heavy components. Optimise images with proper sizes and modern formats.
- Avoid unnecessary re-renders (memoise only when measured).

## Security in the browser

- No secrets in client code or env vars exposed to the bundle.
- Don't use `dangerouslySetInnerHTML` or `innerHTML` with untrusted content. Sanitise if unavoidable.
- Store auth tokens in HttpOnly cookies, not localStorage.

## Testing

- Component tests with Testing Library: query by role or label, assert behaviour, not implementation.
- Cover the loading, empty and error states, form validation and keyboard interaction.
- Put tests in `tests/unit/web/` or next to the components, following the project convention.
