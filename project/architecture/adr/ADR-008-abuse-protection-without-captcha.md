---
id: ADR-008
title: Abuse protection without CAPTCHA (hashed-network throttle, honeypot, minimum time)
status: PROPOSED
owner: software-architect
updated: 2026-12-08
links: [ARCH-001, DATA-001, ADR-005, ADR-006, STORY-011, STORY-012, STORY-019, REQ-010, REQ-105, REQ-122, AS-05, AS-06]
---
# ADR-008: Abuse protection without CAPTCHA (hashed-network throttle, honeypot, minimum time)

Approval type: **M4** (transient processing of network addresses). PROPOSED until the CEO approves the design.

## Context

- Limits: 5 submissions per hour and 20 lookups per 10 minutes per network address (AS-05, STORY-011 AC1, AC4). Sign-in also needs a per-network limit (ADR-005).
- No CAPTCHA, puzzle or time limit for people (REQ-105, STORY-011 AC3). No third-party service (REQ-010).
- Network addresses are never stored with a report, and are held for at most 24 h (REQ-122, AS-06).
- Gunicorn runs several worker processes, so counters must be shared between them.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| A Fixed-window counters in the database, keyed by an HMAC of the network address; plus a honeypot field and a minimum elapsed time | Shared across processes. No raw IP stored. No new container. Easy to purge | One small write per protected request (SQLite can handle this load) |
| B Third-party CAPTCHA (reCAPTCHA, hCaptcha) | Strong against bots | External service, tracking, a11y barrier. Breaks REQ-010 and REQ-105 |
| C JavaScript proof-of-work | No puzzle for people | Needs JS (breaks the no-JS baseline). Slow on low-end phones |
| D In-memory counters per process | No DB writes | Not shared between gunicorn workers: the limits multiply |
| E Redis | Fast shared counters | Extra container for no measured need |

## Decision

We will use **option A**, in `core/throttle.py` (interface in `contracts.md` section 9, built in WP-003).

| Item | Rule |
|---|---|
| Network key | IPv4: the full address. IPv6: the /64 prefix. Taken from `REMOTE_ADDR` (no proxy in front locally; `X-Forwarded-For` is ignored) |
| Stored key | `HMAC-SHA256(THROTTLE_HMAC_KEY, scope + "|" + network)`, hex. The raw address is never written to the DB or to logs |
| Windows | `SUBMIT` 5 per 3600 s; `LOOKUP` 20 per 600 s; `SIGNIN_IP` 20 per 900 s. Values come from environment settings (`contracts.md` section 11) |
| Counting | `INSERT ... ON CONFLICT (scope, key_hash, window_start) DO UPDATE SET count = count + 1`, in its own short transaction, before the protected action runs |
| Purge | The worker deletes rows whose `window_start` is older than 24 h, every hour |
| Over the limit | Submit: the review page is re-rendered with status 429 and "Too many reports from your connection. Please try again later."; the draft is kept. Lookup: 429 with "Too many lookups. Please try again in a few minutes." Sign-in: 429 with the generic lockout message |
| Honeypot | The review form has a text input `website`, hidden with a CSS class (`display: none` in the stylesheet, so screen readers do not announce it), `tabindex="-1"`, `autocomplete="off"`. If it is filled in: no report is created, and the person is redirected to a normal-looking confirmation with a random reference that is not stored (STORY-011 AC2) |
| Minimum time | Submit within `MIN_SUBMIT_SECONDS` (default 5) of the draft's creation is treated like a filled honeypot. No person can finish four steps in 5 s |
| Logging | Rate-limit hits are logged at `warning` with the scope only (no address, no hash) |

## Consequences

- Positive: invisible to people; nothing personal stored with reports; nothing to configure.
- Negative: many people behind one shared address (NAT, campus Wi-Fi) share the limit. Acceptable for a prototype; the values are configurable.
- Negative: an attacker who rotates addresses bypasses the limits. The security-engineer decides whether a global ceiling is needed (overview section 10.1, T8).
- Negative: the HMAC key must stay secret, or the hashes of IPv4 addresses could be brute-forced. It comes from `.env` and start-up refuses the placeholder value.
