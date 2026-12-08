---
id: TM-001
title: Threat model - community incident reporting prototype (design review, step 3)
status: IN_REVIEW
owner: security-engineer
updated: 2026-12-08
links: [ARCH-001, CONTRACTS-001, DATA-001, NFR-001, ADR-004, ADR-005, ADR-006, ADR-007, ADR-008, ADR-009, ADR-012, ADR-013, ADR-014, ADR-015, SECREQ-001]
---
# Threat model (STRIDE) - design review

Scope: the step 3 design (overview section 10, contracts, data model, ADR-004 to ADR-015). No code exists yet, so this is a design review only. Testable controls are in `project/security/security-requirements.md` (SECREQ-001).

**Rating posture.** NFR-001 section 2 says the prototype "must be built as if it could later face the internet", so ratings assume exposure. Where the local `127.0.0.1` demo lowers the risk, the **local residual** is given separately. Scale: Likelihood (1-3) x Impact (1-3). 7-9 High (fix before release), 4-6 Medium (fix or explicit acceptance), 1-3 Low (backlog).

## 1. Summary

| Severity | Count | Ids |
|---|---|---|
| High | 1 | SEC-001 |
| Medium | 8 | SEC-002 to SEC-009 |
| Low | 7 | SEC-010 to SEC-016 |

The design is strong on privacy: whitelisted selectors, metadata stripped by re-encoding, no IP with reports, deny-by-default, strict CSP, and an append-only audit trail. The weak spots are **resource limits on anonymous uploads** (SEC-001, SEC-002), **lockout design** (SEC-003 enumeration, SEC-004 = R6), **how the network key behaves inside Docker** (SEC-005), and **how demo credentials get created** (SEC-008).

### Must be fixed in the design before APR (M1) approval

| # | Finding | Change needed | Owner |
|---|---|---|---|
| 1 | SEC-001 (High) | Real request-body cap: a Content-Length gate and a capped upload handler. Correct ADR-007, which currently names settings that do not cap file uploads | software-architect (ADR-007, contracts 3.1 and 11) |
| 2 | SEC-002 | `UPLOAD` throttle scope, a decode concurrency limit, a pixel check before decode, a staging quota, a web memory limit | software-architect (ADR-007, ADR-008, contracts 9.3 and 11) |
| 3 | SEC-003 + SEC-004 | Lockout redesign (R6 decision, section 6). Failure counters keyed by email and network in `throttle_counters`, so unknown emails behave identically | PM decides R6; software-architect (ADR-005, data-model 4.1); business-analyst (STORY-019 AC3) |
| 4 | SEC-005 | `TRUSTED_PROXY_HOPS` setting (default 0) and a documented single-address Docker behaviour | software-architect (ADR-008, contracts 11) |
| 5 | SEC-006 | Contract rule: staged-photo tokens are validated by format **and** membership in the draft before any file-system call | software-architect (contracts 4.3, 9.4, 10) |
| 6 | SEC-008 | Demo credentials decision (section 7): generated per install, never a fixed password | PM decides; software-architect (contracts 11); devops-engineer (WP-004) |

The other Medium findings (SEC-007 and SEC-009) need no design change beyond what is listed. They are build requirements in SECREQ-001 and must be closed before step 9.

## 2. What are we building (data flow and trust boundaries)

```mermaid
flowchart LR
  subgraph TB0["Trust boundary 0: Internet / untrusted browser"]
    rep([Anonymous reporter / viewer])
    stf([Staff browser: moderator, admin])
    atk([Attacker / bot])
  end
  subgraph TB1["Trust boundary 1: Docker host, 127.0.0.1 only"]
    subgraph web["web container (gunicorn + Django)"]
      mw["core middleware: body cap, headers, CSRF, sessions, throttle"]
      pub["public apps: wizard, pages, browse, photos.public"]
      stv["staff apps: staff, moderation, retention, catalog"]
      img["photos.processing (Pillow)"]
    end
    wrk["worker container: retention, purges"]
    mp["mailpit: SMTP 1025, UI 8025"]
    subgraph TB2["Trust boundary 2: data at rest (volume appdata)"]
      db[("SQLite: reports, events, staff_users, django_session, throttle_counters")]
      media[("media/photos, media/staging")]
      sec[("secrets: .env or generated in volume")]
    end
  end
  osm[["Trust boundary 3: OSM tile server (third party)"]]
  rep -->|"HTTP forms, multipart photos, lookup"| mw
  atk -->|"floods, crafted images, guessing"| mw
  stf -->|"sign-in, staff forms, sid cookie"| mw
  mw --> pub
  mw --> stv
  pub --> img
  img --> media
  pub --> db
  stv --> db
  stv --> media
  wrk --> db
  wrk --> media
  stv -->|"SMTP, optional"| mp
  rep -->|"tile GETs: IP plus area viewed"| osm
  stf -->|"tile GETs: exact report area"| osm
```

Caption: actors, processes, stores and the four trust boundaries. Every arrow that crosses TB0 to TB1 carries untrusted input. The server itself makes no outbound calls.

## 3. Assets

| # | Asset | Class | Where | Worst case |
|---|---|---|---|---|
| A1 | Reporter email (optional, flag) | Personal | `reports.reporter_email`, draft session | Disclosure, spam, de-anonymisation |
| A2 | Exact location | Personal | `reports.lat/lng`, draft | Locates a reporter's home |
| A3 | Unmoderated text and photos | May hold personal data | `reports`, `media/*` | Published or leaked before moderation |
| A4 | Photo metadata (GPS, device) | Personal | Only in upload bytes in transit | Survives processing |
| A5 | Reference number | Bearer secret | `reports.reference`, emails, confirmation | Someone else reads a reporter's status |
| A6 | Staff credentials and sessions | Secret | `staff_users.password`, `django_session` | Staff takeover: sees A1-A3, publishes PII |
| A7 | Staff identities (names, emails) | Personal | `staff_users`, history | Targeted phishing or lockout |
| A8 | Audit trail integrity | Integrity | `report_events`, `staff_account_events` | Repudiation |
| A9 | `SECRET_KEY`, `THROTTLE_HMAC_KEY`, demo passwords | Secret | env or volume | Forged sessions or tokens, IP hashes reversed |
| A10 | Availability of submission and moderation | Availability | web, volume | Service down, disk full |
| A11 | 911 safety texts | Safety integrity | `site_texts`, templates | Someone is told not to call 911 |
| A12 | Network address (transient) | Pseudonymous | `throttle_counters` (HMAC) | Tracking a reporter |

## 4. Abuse cases

| # | Actor | Goal | Main controls | Findings |
|---|---|---|---|---|
| AB-1 | Spam bot | Flood the queue | SUBMIT 5/h per network, honeypot, minimum time | SEC-005, T8 |
| AB-2 | Anonymous attacker | Take the service down with large or many uploads | Body cap, pixel cap | **SEC-001**, SEC-002, SEC-010 |
| AB-3 | Curious public user | See unpublished reports, hidden photos, emails | Whitelisted selectors, photo checks, random ids | SEC-006, T5, T6 |
| AB-4 | Credential attacker | Guess, enumerate or lock out staff | Argon2id, lockout, SIGNIN_IP | SEC-003, SEC-004, SEC-007 |
| AB-5 | Malicious reporter | Stored XSS against moderators (high-value session) | Autoescape, strict CSP, `textContent` | T9 (confirmed) |
| AB-6 | Malicious reporter | Exploit a Pillow decoder with a crafted image | Three formats, re-encode, pinned Pillow | SEC-002, SECREQ dependency rules |
| AB-7 | Careless or malicious insider | Publish PII, deny actions, edit the 911 text | Audit trail, masking, roles | SEC-011, SEC-014 |
| AB-8 | Phisher | Open redirect through `next` | `url_has_allowed_host_and_scheme`, `/staff/` prefix | T14 (confirmed) |
| AB-9 | Same-Wi-Fi sniffer | Capture staff credentials in LAN demo mode | None today | SEC-007 |
| AB-10 | Developer under time pressure | Commit or document a fixed demo password | Placeholder refusal | SEC-008 |
| AB-11 | Anyone with `docker logs` | Read PII from logs | Scrub filter, no access log | SEC-009 |

## 5. STRIDE per element and flow

| Element / flow (boundary) | S | T | R | I | D | E |
|---|---|---|---|---|---|---|
| `POST /report/*` wizard (TB0 to TB1) | n/a (anonymous) | Form validation, CSRF, re-validation in `submit_report` | Reporter actions are recorded as actor Reporter | Draft only to its own session | **SEC-001, SEC-002, SEC-010** | n/a |
| Photo upload and processing | n/a | Re-encode, verify, formats | n/a | EXIF stripped by construction (REQ-124) | **SEC-001, SEC-002** | **SEC-006** (path) |
| Photo serving (`/photos`, `/staff/photos`, `/report/photos`) | n/a | n/a | n/a | Per-request decision checks; T5 confirmed | n/a | **SEC-006** |
| Public browse, map-points API, lookup | n/a | Query params validated | n/a | Whitelist (T6 confirmed, extra markers SECREQ) | Pagination, cap 200 | n/a |
| `POST /staff/sign-in` | **SEC-003, SEC-004** | CSRF | Sign-in events logged | **SEC-003** (enumeration) | **SEC-004**, SEC-005 | n/a |
| Staff session (`sid`) | Rotation, timeouts; **SEC-007** on LAN | n/a | n/a | HttpOnly, no-store | n/a | Session auth hash on password change |
| Staff routes | n/a | CSRF, `expected_status` | `report_events` (SEC-014) | Masked email (T16 confirmed) | n/a | Deny-by-default (T3: extend test) |
| Admin settings, texts, categories | n/a | Validation | `updated_by` | n/a | n/a | `@admin_required`; **SEC-011** |
| Worker, retention (TB1 to TB2) | n/a | Overlap guard, batches | `retention_runs` | `secure_delete`, checkpoint | One failing task does not stop the others | Same image, non-root |
| Logs (stdout) | n/a | n/a | Security events | **SEC-009** | n/a | n/a |
| Secrets and demo accounts | **SEC-008** | n/a | n/a | **SEC-008**, SEC-013 | n/a | **SEC-008** |
| Browser to OSM tiles (TB0 to TB3) | n/a | n/a | n/a | **SEC-012** | Text path always works | n/a |
| Email via Mailpit (SHOULD) | Signed unsubscribe (T12 confirmed) | GET confirms, POST acts | `EMAIL_REMOVED` | Mailpit UI on 127.0.0.1, unauthenticated | `EMAIL_TIMEOUT` 5 s | n/a |
| Containers and host | n/a | Read-only root filesystem | n/a | n/a | **SEC-015** (limits) | Non-root; SEC-015 |

## 6. Findings

| ID | Element / flow | STRIDE | Threat (evidence) | L | I | Risk | Mitigation (summary; detail in SECREQ) | ADR / WP | Owner | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| **SEC-001** | `POST /report/details` multipart | D | **Upload body size is not actually capped.** ADR-007 and overview section 6 cap the body with `DATA_UPLOAD_MAX_MEMORY_SIZE` and `FILE_UPLOAD_MAX_MEMORY_SIZE`. Per the Django docs, the first **excludes file-upload data** and the second is only the spill-to-disk threshold. Gunicorn has no body-size limit. One anonymous POST can stream gigabytes into `/tmp` or memory, filling the disk shared with SQLite and taking down web and worker. The documented 413 never fires. The default `TemporaryFileUploadHandler` also writes original bytes, with EXIF, to `/tmp`, which contradicts ADR-007's "original bytes never written to disk" | 3 | 3 | **9 High** | `core` middleware **first in the stack** refuses POSTs whose `Content-Length` is over the route cap (32 MiB on `/report/details`, 1 MiB elsewhere) with 413, **before reading the body**, and refuses POSTs without `Content-Length` with 411. `FILE_UPLOAD_HANDLERS = [CappedUploadHandler, MemoryFileUploadHandler]`: the capped handler counts bytes, raises `StopUpload` past 32 MiB and skips any single file over 10 MiB. `FILE_UPLOAD_MAX_MEMORY_SIZE` = 32 MiB so nothing touches disk. `DATA_UPLOAD_MAX_NUMBER_FILES = 10`, `DATA_UPLOAD_MAX_NUMBER_FIELDS = 200`. `/tmp` as a size-limited tmpfs | ADR-007; WP-001 (middleware), WP-005 (handler), WP-004 (tmpfs) | software-architect (design), software-developer, devops-engineer | OPEN |
| SEC-002 | Pillow processing, staging | D | **Image decode and staging resource exhaustion.** Processing is synchronous in web (ADR-007). A 50 MP image decodes to about 150 MB RGB, and transpose, convert and resize add copies. 3 workers x 4 threads = 12 concurrent decodes, so several GB is possible. **No throttle applies to `/report/details`** (ADR-008 has SUBMIT, LOOKUP and SIGNIN_IP only), so a loop of fresh drafts stages unlimited photos for 24 h. Related: Django's default Argon2 uses about 100 MiB per hash, so sign-in floods are also memory-heavy | 3 | 2 | 6 Med (local 2) | New throttle scope `UPLOAD` (e.g. 30 files/h per network) counted **before** decoding. A process-wide `BoundedSemaphore(2)` around decode and encode, and around password hashing. Pixel check (`width*height <= PHOTO_MAX_PIXELS`) right after `Image.open`, before `load()`, without relying on a process-global warnings filter. JPEG `draft()` decode at reduced scale. Frame 0 only. Staging quota (`STAGING_MAX_BYTES`, then 503 with the draft kept). Compose `mem_limit` on web. Throttle and lock checks run before any hash | ADR-007, ADR-008; WP-003, WP-005, WP-007, WP-004 | software-architect, software-developer, devops-engineer | OPEN |
| SEC-003 | Sign-in | I, S | **Staff email enumeration through lockout.** Lockout fields live on `staff_users` (ADR-005, data-model 4.1), so only existing accounts ever lock. Five wrong passwords followed by a 429 "Too many attempts" proves the email exists, while an unknown email keeps returning the generic error. This breaks REQ-112 and STORY-019 AC2 | 3 | 2 | 6 Med | Count failures in `throttle_counters` under `HMAC(key, "SIGNIN_ACCT|" + lower(email) + "|" + network)` for **every** submitted email, whether or not the account exists, so lock behaviour is identical. Keep the dummy hash. Test: the sequence of status codes and messages is the same for real and unknown emails | ADR-005, ADR-008; WP-003, WP-010 | software-architect, software-developer | OPEN |
| SEC-004 | Sign-in (R6) | D | **Targeted lockout of staff.** A hard per-account lock lets anyone who knows a staff email lock that account for 15 min, repeatable indefinitely. That stops moderation | 2 | 2 | 4 Med (local 2) | Recommendation in section 7 (option B: lock per account and network, plus detection) | ADR-005; WP-010 | PM decision; software-architect | OPEN - decision |
| SEC-005 | Throttle network key | D | **All clients share one address inside Docker.** ADR-008 keys on `REMOTE_ADDR`. With ports published on `127.0.0.1`, Docker Desktop and the Linux `docker-proxy` (loopback) present the gateway address for every client. This is expected Docker behaviour; verify it in the WP-004 smoke test. SUBMIT 5/h, LOOKUP 20/10 min and SIGNIN_IP 20/15 min then become **global** limits: one abuser, the REQ-131 load script or six demo testers block everyone. The same happens behind any future reverse proxy | 3 | 2 | 6 Med | Document it as known local behaviour. QA and perf runs raise the limits through env. Add `TRUSTED_PROXY_HOPS` (default 0, `X-Forwarded-For` ignored, as today). When it is above 0, take the network from the right-most untrusted XFF entry. Required before any non-local exposure | ADR-008; WP-003, WP-004; QA test plan | software-architect, devops-engineer, qa-tester | OPEN |
| SEC-006 | `remove_photo`, `/report/photos/<token>`, `photos.storage` | E, T, I | **Path traversal through client-supplied staged token.** Contracts 4.3 and 9.4 pass a client value to `discard_staged(token)` and `staged_thumbnail_path(token)`. Nothing requires a format check or membership in the draft before the path `/data/media/staging/<token>.jpg` is built. `../photos/<xx>/<hex>` could delete or read other users' photos | 2 | 2 | 4 Med | Tokens must match `^[0-9a-f]{32}$` **and** be in `session["draft"]["photos"]` before any file-system call. Storage builds paths only from validated hex and asserts `resolved.is_relative_to(root)`. URL converters with strict regexes for `<token>` and `<photo_public_id>`. Tests with `../`, encoded and absolute payloads | contracts 4.3, 9.4; WP-005, WP-007 | software-architect, software-developer | OPEN |
| SEC-007 | LAN override (phone demo) | S, I | **Staff password and session in clear text on Wi-Fi.** Overview section 9 documents an optional LAN bind with no TLS. Signing in as staff from any device on shared Wi-Fi exposes credentials | 2 | 2 | 4 Med | The LAN override file also sets `STAFF_AREA_ENABLED=false` (`/staff/*` returns 404), so staff work only through `localhost`. Runbook warning: never use the LAN mode on untrusted Wi-Fi. Rotate demo passwords after a LAN demo | ADR-004; WP-004, WP-001 | devops-engineer, software-architect | OPEN |
| SEC-008 | Demo credentials | S, E | **Nothing defines how a fresh clone gets demo passwords.** Contracts 11 require `DEMO_*_PASSWORD` and refuse placeholders, and REQ-150 wants one command. The likely shortcut is a fixed password in the README, `.env.example`, compose or tests. That gives known staff credentials (exact locations, unmoderated text) and a pattern that carries into real use. Demo accounts also survive `DEMO_MODE=false` | 2 | 3 | 6 Med | Recommendation in section 8 (generate per install, show only on demand, never log) | contracts 11, ADR-004; WP-004, WP-015, WP-001 | PM decision; software-architect, devops-engineer | OPEN - decision |
| SEC-009 | Logging | I | **PII and bearer tokens can reach logs outside the scrub list.** The scrub keys are only `email, description, lat, lng, location_text, note`. Django's `django.request` and `django.security.*` loggers and gunicorn's error log ("Error handling request <uri>", which includes the query string) bypass the event design. The `path` field logs `/unsubscribe/<token>` and `/report/photos/<token>`. Exception messages can embed user input | 2 | 2 | 4 Med | Attach the JSON formatter and `PiiScrubFilter` to **handlers**, covering root, `django.*`, `gunicorn.error` and `py.warnings`. Log the URL **name** instead of the raw path for tokenised routes. Exceptions: type and location, no locals, scrubbed message. Extend the key list and add regex masks for references and coordinates (SECREQ section 12). Gunicorn: `--log-level warning`, no access log, logconfig through the same handler | overview 6; WP-001, WP-004 | software-developer, devops-engineer | OPEN |
| SEC-010 | Anonymous sessions | D, I | Every `GET /report/check` writes a `django_session` row (unthrottled). Django resets `expire_date` on each save, so an active draft can outlive the 24 h promised in ADR-006 | 2 | 1 | 2 Low | Wizard discards drafts older than `created_at + 24 h`. Draft creation counts against the `UPLOAD` scope, or a light `DRAFT` scope | ADR-006; WP-006 | software-developer | OPEN |
| SEC-011 | 911 texts (T13) | T | An admin edit can remove or garble the 911 instruction | 1 | 3 | 3 Low | `tel:911` and the word "911" are template constants, not `site_texts`. `save_texts` requires "911" in `emergency_line1_<lang>` | WP-001, WP-019 | software-developer, business-analyst (AC) | OPEN |
| SEC-012 | Browser to OSM | I | Tile requests reveal the viewer's IP and the area viewed to a third party, including staff viewing the exact location of unpublished reports | 3 | 1 | 3 Low | Privacy notice (STORY-018) names OpenStreetMap as receiving the IP and the map area. Accept for the prototype (D7) | ADR-009; WP-008 | business-analyst | OPEN - accept with notice |
| SEC-013 | Real-use drift (R10) | S, I | No TLS, MFA, field encryption or backups. Turning `DEMO_MODE=false` keeps the seeded accounts | 1 | 3 | 3 Low | Start-up refuses `DEMO_MODE=false` unless `COOKIE_SECURE=true`, and refuses it while any active account created by `seed_demo` exists (account event `details.source = "seed_demo"`). R10 is listed in the final report | ADR-004, ADR-005; WP-001, WP-015 | software-architect, software-developer | OPEN |
| SEC-014 | Audit trail (T10) | R | Append-only is enforced only by "no code path" | 1 | 2 | 2 Low | SQLite `BEFORE UPDATE ... RAISE(ABORT)` triggers on `report_events`, `staff_account_events` and `report_internal_notes` (recommended: yes) | ADR-012; WP-002 | database-engineer | OPEN |
| SEC-015 | Containers, CI | E, D | Hardening not specified beyond non-root and a read-only root filesystem | 1 | 2 | 2 Low | `cap_drop: [ALL]`, `no-new-privileges`, `mem_limit`, `pids_limit`, tmpfs `/tmp`. Mailpit UI on `127.0.0.1` and SMTP not published. Image tags pinned. CI actions pinned by SHA, `permissions: contents: read` | ADR-004; WP-004 | devops-engineer | OPEN |
| SEC-016 | CSV export (COULD) | I | STORY-038 AC1 exports the **reference**, the reporter's lookup secret, in a file meant to be shared outside | 2 | 1 | 2 Low | Export `public_id` instead of the reference | STORY-038; WP-020 | business-analyst | OPEN |

## 7. R6 recommendation: per-account lockout vs DoS of staff accounts (SEC-003 + SEC-004)

| Option | How | Security | Availability | Effort |
|---|---|---|---|---|
| A Keep the hard per-account lock (ADR-005 as written) | 5 failures / 15 min, then lock 15 min for everyone | Strong against distributed guessing | Anyone who knows a staff email can lock it indefinitely. Also leaks account existence (SEC-003) unless fixed separately | 0 |
| **B Lock per account and network, plus detection (recommended)** | Counter key `HMAC("SIGNIN_ACCT" + lower(email) + network)` in `throttle_counters`, for every submitted email. 5 failures / 15 min from one network lock **that network** for that account for 15 min, even with the right password. `SIGNIN_IP` 20 / 15 min per network stays. A per-account counter across all networks (e.g. 50 / 24 h) **does not lock**: it logs `signin_attack_suspected` (staff id only) and writes an account event for admins | Guessing is limited to 5 per 15 min per network per account; Argon2id and 12+ character passwords make that slow. Fixes SEC-003 | The owner can still sign in from another network. Locally (one address, SEC-005) it behaves exactly like option A, which is acceptable because only the laptop user can reach it | Small: the counters move from `staff_users` to the existing throttle table |
| C Throttle only (progressive delay, no lock) | Delay grows with failures | Weaker; delays tie up workers (DoS) | Good | Small |

**Recommendation: option B.** It keeps the REQ-113 numbers (5 / 15 min / 15 min) from the attacker's point of view, closes the SEC-003 enumeration leak, and removes the targeted-DoS problem. REQ-113 already says "lockout **or** throttling", so B fits within it. Only STORY-019 AC3's wording changes (CHANGE REQUEST below). Risk after B: Low. CEO risk acceptance is **not** needed for B. Option A is a Medium risk; ADR-005 routes accepting it to the CEO as M4.

Consequences of B: the `failed_login_count`, `first_failed_login_at` and `locked_until` columns on `staff_users` become unnecessary (database-engineer, WP-001 migration). The counters contain an HMAC of a typed email, purged after 24 h with the other throttle rows (REQ-122).

## 8. Demo default credentials recommendation (SEC-008)

| Option | How | Pros | Cons |
|---|---|---|---|
| **1 Generated per install, inside the volume (recommended)** | The web entrypoint, on first start, generates any secret **not supplied by `.env`**: `SECRET_KEY` (>= 50 chars), `THROTTLE_HMAC_KEY` (>= 32), three demo passwords (`secrets.token_urlsafe(16)`, which passes REQ-112). It stores them in `/data/.secrets.env` and `/data/demo-credentials.txt`, mode 0600, owned by the app user. `make credentials` prints the demo logins on request. Values supplied in `.env` take precedence; placeholders are still refused | Real one command (REQ-150) with Docker only. Unique per laptop. `make reset` rotates everything. Nothing secret in the repo or the docs | The contract changes from "required" to "required or generated". Secrets sit in the same volume as the data (acceptable locally, not for real use) |
| 2 `make init` writes `.env` on the host | A script fills `.env` from `.env.example` with random values | Familiar | Needs Python or a container run on the host; one more step |
| 3 Fixed documented demo passwords | README lists e.g. a known admin password | Simplest | Known staff credentials; copied into real use. **Not acceptable** |

**Recommendation: option 1**, with these rules in every option:

- Demo staff emails only on `example.org`. **No** password in the README, docs, compose, `.env.example`, tests or CI. Tests create their own users with fixture passwords that never match a demo login.
- Passwords are never printed to stdout or the JSON logs. The seed logs `staff_id` only.
- `seed_demo` writes `details.source = "seed_demo"` on each account's CREATED event, and SEC-013's start-up guard uses it.
- The final report tells the CEO how to read the credentials (`make credentials`) and that `make reset` rotates them.

## 9. Answers to the architect's review questions (overview 10.1)

| # | Question | Answer |
|---|---|---|
| T1 | Keep the per-account lockout? | Change to option B (section 7). See SEC-003 and SEC-004 |
| T2 | Session without TLS acceptable locally? MFA? | Yes on `localhost` only. Not on the LAN (SEC-007). **MFA (OQ-07): defer for the prototype; required before any real use** (R10, SEC-013). Adding `django-otp` later is an M3 |
| T3 | Is the URL enumeration test enough? | Almost. Build the URL list **from the resolver** (not by hand), so SHOULD routes are covered automatically. Test both GET and POST without a session (302 or 401, never 2xx). Assert that each staff view carries the decorator's marker attribute. Add object checks: photo-decision POST with a `photo_id` from another report returns 404 |
| T4 | Pillow risk; process in the worker? | Keep it in web for the prototype, with SEC-001 and SEC-002 applied. Revisit a sandboxed subprocess with rlimits before real use |
| T5 | Is `no-cache` enough for "disappears at once"? | **Yes.** `no-cache` forces revalidation, the view re-checks and returns 404. Rule: the permission check must run before any conditional-GET (304) handling. Images already rendered in an open tab stay until reload; that is inherent |
| T6 | More privacy-test markers? | Yes: reference (both formats), staff name and staff email, submission token, photo storage hex and the hidden photo's `public_id`, integer report id in `data-*` and URLs, the masked-email form, and the description of a SUBMITTED and of a REJECTED report (must not appear in browse or map) |
| T7 | Accept IP-rotation bypass of lookup? | **Accept.** At 2^60, even 10^9 guesses succeed with probability of about 9e-5 at 100,000 reports |
| T8 | Global submit ceiling? | **No hard global ceiling.** It turns spam into a DoS for everyone (SEC-005 already makes the limit global locally). Log `rate_limited`, watch queue size; revisit before exposure |
| T9 | CSP with Leaflet? | Confirmed. Leaflet 1.9.4 sets styles via CSSOM, which `style-src 'self'` allows. Add `object-src 'none'` and `X-Frame-Options: DENY`. The e2e suite asserts zero CSP violation reports on map pages. The attribution string (rendered as HTML by Leaflet) comes from env only, never from the DB |
| T10 | Append-only triggers? | Yes (SEC-014) |
| T11 | Scrub key list | Extend it (SEC-009, SECREQ section 12) |
| T12 | Signed unsubscribe | Confirmed: purpose salt, GET confirms and POST acts (safe against mail scanners), no expiry is acceptable. Log the route name, never the token |
| T13 | 911 line editable? | Partly: the `tel:911` link and "911" are fixed in templates (SEC-011) |
| T14 | `next` redirects | Confirmed. Test `//evil.example`, `/\evil.example`, `https://evil.example`, `javascript:` and a `/staff` lookalike such as `/staffx` |
| T15 | Drafts in `django_session` | Accept for the prototype, with `secure_delete`, hourly `clearsessions` and the 24 h-from-creation rule (SEC-010) |
| T16 | Masked email for staff | Confirmed sufficient. Full display stays an M4 decision |
| T17 | Demo credentials | Section 8 (SEC-008) |
| T18 | CSV formula injection | Confirmed. Also prefix tab and CR, quote every field, and export `public_id` instead of the reference (SEC-016) |
| 10.1 | Field-level encryption of `reporter_email` | Agree: not for the local prototype; required before any real use (with disk or volume encryption and backups) |

## 10. Tool results

| Tool | Command | Result |
|---|---|---|
| gitleaks, semgrep, pip-audit, bandit | `which gitleaks semgrep pip-audit bandit` | **Not installed** in this environment; not run |
| ruff | present (`/root/.local/bin/ruff`) | Not run: no Python source exists yet (`src/` absent) |
| Manual secret scan (substitute for gitleaks) | Grep over the repo (excluding `.git`) for key, password and token assignments, AWS key ids, private key headers, GitHub and Slack tokens | 1 hit: `scripts/agent_smoke_tests.py:29` is AWS's **documented example key** (AK...LE), part of company tooling and not a secret. No action. No secrets in `project/` |
| Dependency CVE review | No `uv.lock` yet, so pip-audit is not applicable. Advisory lookup on the web (third-party trackers, to verify) | Django 5.2 had security releases through **5.2.14** (2026-05-05) at least. Pillow had several 2026 advisories (PSD, PDF, JPEG2000, McIdas, GD, MPO), fixed up to **13.0.0** per trackers. Gunicorn needs **>= 23.0.0** (request-smuggling fixes). The rule in SECREQ section 15 is the real gate: **pip-audit clean at build and before step 9** |
| Licence review (architect asked) | From package knowledge; not tool-verified | Django BSD-3, Pillow MIT-CMU, argon2-cffi MIT, gunicorn MIT, WhiteNoise MIT, Leaflet BSD-2, Mailpit MIT, pytest MIT, pytest-django BSD-3, ruff MIT, mypy MIT, django-stubs MIT, pip-audit Apache-2.0, uv MIT/Apache-2.0, Playwright Apache-2.0, axe-core MPL-2.0 (file-level copyleft: vendored unmodified with its licence, test-only, OK). OSM ODbL (attribution), Census public domain. **No GPL or AGPL.** WP-004 verifies from installed metadata (SECREQ SR-153) |

## 11. Hand-offs

- **software-architect:** CHANGE REQUESTS (listed in the final report) for ADR-005, ADR-007, ADR-008, contracts 3.1, 4.3, 9.3, 9.4, 10 and 11, data-model 4.1.
- **business-analyst:** proposed ACs in SECREQ section 16.
- **qa-tester:** security test checklist in SECREQ section 17.
- **PM / CEO:** R6 option (section 7) and demo-credential option (section 8).
