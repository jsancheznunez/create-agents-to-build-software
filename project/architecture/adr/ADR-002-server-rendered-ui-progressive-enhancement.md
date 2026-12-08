---
id: ADR-002
title: Server-rendered HTML with progressive enhancement, no front-end build step
status: PROPOSED
owner: software-architect
updated: 2026-12-08
links: [ARCH-001, ADR-001, ADR-009, ADR-011, UISPEC-001, REQ-101, REQ-102, REQ-103, REQ-106, REQ-130, REQ-155]
---
# ADR-002: Server-rendered HTML with progressive enhancement, no front-end build step

Approval type: **M1** (UI architecture; one non-Python language). PROPOSED until the CEO approves the design.

## Context

- ui-spec DEC-01: real links and forms; JavaScript only enhances (map, geolocation, thumbnails and upload progress, copy button, counters, staff session warning).
- WCAG 2.2 AA, keyboard-only map use, a full no-map path, 320 px reflow (REQ-101 to REQ-106). Submission must work without the map (REQ-155).
- LCP at most 2.5 s on a mid-range phone (REQ-130).
- PM direction: no build step; Leaflet vendored, no CDN at runtime.
- Company rule: any non-Python component needs a stated reason.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| A Django templates + small plain JavaScript (ES2020 modules) + vendored Leaflet, no bundler | Works without JS. Nothing to build. Small pages. CSP without `unsafe-inline` | Hand-written JS has no type checker |
| B Option A + HTMX | Partial page updates | A new dependency (M3) with no story that needs it. The PRG pattern already covers every flow |
| C React + TypeScript SPA (Vite) | Rich interactivity, typed UI code | Build step and Node toolchain. JSON API for every screen. Client-side routing and focus management are a11y risks. Breaks the no-JS baseline |

## Decision

We will use **option A**.

- Every page is a Django template that extends `core/base_public.html` or `core/base_staff.html` (WP-001). Every state change is an HTML `<form method="post">` with CSRF, followed by a 303 redirect (post-redirect-get). Validation errors re-render the same form with status 400.
- **JavaScript is plain ES2020 in small files with no bundler and no inline scripts.** Each file is loaded with `<script type="module" src=...>` from `static/`. Scripts must keep page function intact when they fail or do not load. List of files and owners: `work-packages.md` section 1.
- **Reason for the non-Python language:** browser behaviour (map, geolocation, XHR upload progress, clipboard, live counters, `<dialog>` session warning) can only run in the browser. We use JavaScript, not TypeScript, because TypeScript needs a compile step, which the PM excluded. Every script stays under about 250 lines.
- Text for scripts comes from the template through `data-*` attributes (already translated), so there is no JS translation catalogue.
- CSS: one token and component stylesheet in `core` (ui-spec sections 2 and 3), plus optional per-app page stylesheets. No web fonts, no icon fonts, no CSS framework.
- Vendored assets: Leaflet 1.9.4 under `core/static/vendor/leaflet-1.9.4/`, with its licence file and a recorded SHA-256. Served by WhiteNoise with hashed names.

## Consequences

- Positive: the no-JS baseline is the default, so a11y and REQ-155 come almost free. Pages are small and fast. CSP can be strict (`script-src 'self'`, `style-src 'self'`).
- Negative: there is no type checking for JS. Mitigation: small files, Playwright e2e tests (ADR-015), and code review against ui-spec.
- Negative: popups and dynamic text must be built with `textContent`, never `innerHTML` (code-review rule).
- Follow-up: if a future story needs rich interactivity, revisit with a new ADR (HTMX first, SPA last).
