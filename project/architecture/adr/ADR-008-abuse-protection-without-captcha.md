---
id: ADR-008
title: Abuse protection without CAPTCHA (hashed-network throttle, honeypot, minimum time)
status: PROPOSED
owner: software-architect
updated: 2026-12-08
links: [ARCH-001, DATA-001, TM-001, SECREQ-001, SEC-002, SEC-003, SEC-004, SEC-005, SEC-010, DBREV-001, ADR-004, ADR-005, ADR-006, ADR-007, STORY-011, STORY-012, STORY-019, REQ-010, REQ-105, REQ-122, AS-05, AS-06]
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
| Network | `core.throttle.network_of(request)`. With `TRUSTED_PROXY_HOPS = 0` (default): `REMOTE_ADDR`, and `X-Forwarded-For` is ignored. With `n > 0`: the n-th address from the right of `X-Forwarded-For` (each trusted proxy appends one entry, so entries further left are client-controlled and ignored); a missing or malformed header falls back to `REMOTE_ADDR`. IPv4: the full address; IPv6: the /64 prefix (SEC-005, SR-016). Setting it above 0 is required before any non-local exposure behind a proxy |
| Stored key | `HMAC-SHA256(THROTTLE_HMAC_KEY, <scope> + "|" + <parts>)`, hex (64). The raw address or email is never written to the DB or to logs. `THROTTLE_HMAC_KEY` must differ from `SECRET_KEY` (SR-011) |

Scopes (all values from env, `contracts.md` section 11; checked **before** the expensive or protected action, SR-080):

| Scope | Key parts | Limit (default) | Counted | Over the limit |
|---|---|---|---|---|
| `SUBMIT` | network | 5 / 3600 s | Each submit POST that passes the honeypot and time checks | 429 review page `review.limit`, draft kept |
| `LOOKUP` | network | 20 / 600 s | Each non-empty lookup POST | 429 `lookup.limit` |
| `DRAFT` (new, SEC-010) | network | 60 / 3600 s | Each new draft created by `GET /report/check` | 429 check page `review.limit`, nothing created |
| `UPLOAD` (new, SEC-002) | network | 30 files / 3600 s | Each file received at step 3, before decoding (amount = files) | 429 step 3 `details.photos.limit`, draft and staged photos kept |
| `SIGNIN_IP` | network | 20 / 900 s | Each sign-in POST | 429 generic "Too many attempts. Try again later." |
| `SIGNIN_ACCT` (new, R6 B) | lower(trim(email)), network | 5 / 900 s | Each failed sign-in, **for every submitted email** | At the limit a `SIGNIN_LOCK` row is written |
| `SIGNIN_LOCK` (new) | as `SIGNIN_ACCT` | lock 900 s from `window_start` | - | 429 generic, even with the right password |
| `SIGNIN_ACCT_ALL` (new) | lower(trim(email)) | 50 / 86400 s | Each failed sign-in | No lock: `signin_attack_suspected` log and account event (ADR-005) |

| Item | Rule |
|---|---|
| Counting | ORM only, in one short `atomic()`: `update(count=F("count") + n)`; if 0 rows, `create`; one retry on `IntegrityError` (DBREV-001 C-4). No raw `ON CONFLICT` SQL |
| Purge | The worker deletes rows whose `window_start` is older than 24 h, every hour (SR-081) |
| Docker behaviour (SEC-005) | With ports published on `127.0.0.1`, Docker presents one gateway address for every client, so every per-network limit is **global on the laptop**. Accepted for the local demo and documented; the QA test plan and the perf script raise the limits through env (SR-083); WP-004's smoke test records the observed address behaviour |
| No global ceiling | No hard all-network ceiling on submit (TM-001 T8): it would turn spam into a denial of service for everyone. `rate_limited` is logged; revisit before exposure |
| Honeypot | The review form has a text input `website`, hidden with a CSS class (`display: none` in the stylesheet, so screen readers do not announce it), `tabindex="-1"`, `autocomplete="off"`. If it is filled in: no report is created, and the person is redirected to a normal-looking confirmation with a random reference that is not stored (STORY-011 AC2) |
| Minimum time | Submit within `MIN_SUBMIT_SECONDS` (default 5) of the draft's creation is treated like a filled honeypot. No person can finish four steps in 5 s |
| Logging | Rate-limit hits are logged at `warning` with the scope only (no address, no hash) |

## Consequences

- Positive: invisible to people; nothing personal stored with reports; nothing to configure.
- Negative: many people behind one shared address (NAT, campus Wi-Fi) share the limit. Acceptable for a prototype; the values are configurable.
- Negative: an attacker who rotates addresses bypasses the limits. Accepted (TM-001 T7, T8): references are 2^60, and a global ceiling would harm everyone.
- Negative: the HMAC key must stay secret, or the hashes of IPv4 addresses (and typed emails in the sign-in scopes) could be brute-forced. It comes from `.env` or is generated per install into the data volume with mode 0600 (ADR-004); start-up refuses placeholders and a key equal to `SECRET_KEY`.
- Follow-up: WP-003 (`core.throttle` with all scopes, `network_of`, `TRUSTED_PROXY_HOPS`), WP-006 (`DRAFT`), WP-007 (`SUBMIT`, `UPLOAD`), WP-008 (`LOOKUP`), WP-010 (sign-in scopes), WP-014 (purge).
