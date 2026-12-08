---
id: ADR-005
title: Staff authentication, roles and sessions with Django auth
status: PROPOSED
owner: software-architect
updated: 2026-12-08
links: [ARCH-001, ADR-001, ADR-004, ADR-006, ADR-008, TM-001, SECREQ-001, SEC-003, SEC-004, SEC-007, SEC-013, STORY-019, STORY-031, REQ-110, REQ-111, REQ-112, REQ-113, REQ-118]
---
# ADR-005: Staff authentication, roles and sessions with Django auth

Approval type: **M1** (auth approach). PROPOSED until the CEO approves the design. The security-engineer reviews it (overview section 10.1, T1 and T2).

## Context

- Only staff sign in. Public users are anonymous (D4).
- Two roles: moderator and administrator (REQ-015, REQ-111). Admin-only: staff accounts, categories, settings.
- Passwords at least 12 characters, checked against a common-password list, salted slow hash, generic errors (REQ-112).
- Lockout after 5 failures in 15 minutes, for 15 minutes. Idle timeout 30 minutes. Absolute session lifetime 12 hours (REQ-113).
- Deactivated accounts: sign-in refused with the generic error; open sessions end at the next action (STORY-031 AC3).
- No external services and no cost. MFA is out of scope for the prototype (PRD section 8, OQ-07).

## Options considered

| Option | Pros | Cons |
|---|---|---|
| A Django auth with a custom `StaffUser` (email login), Argon2id, lockout counters keyed by email and network in the throttle table (revised from "fields on the user" after TM-001), a middleware for idle and absolute timeouts | Upstream-maintained hashing, session rotation and CSRF. No new dependency beyond `argon2-cffi` | Lockout and timeouts are about 150 lines of our own code to test |
| B Option A + `django-axes` for lockout | Ready-made lockout | New dependency (M3). Logs IP addresses by default (conflicts with REQ-122, REQ-156) |
| C External identity provider (OIDC, e.g. Keycloak container) | MFA, SSO | A heavy extra container or an external service (M3). Overkill for 3 demo accounts |
| D Option A + MFA (`django-otp`) | Stronger auth | Out of scope (PRD 8). A later decision before any real use |

## Decision

We will use **option A**.

| Topic | Design |
|---|---|
| User model | `staff.StaffUser(AbstractBaseUser)`, `USERNAME_FIELD = "email"`, fields in data-model 4.1. No `PermissionsMixin`: roles come from `role`, not Django permissions. `AUTH_USER_MODEL = "staff.StaffUser"` is set in WP-001, and the model ships in the very first migration (Django requires this) |
| Hashing | `PASSWORD_HASHERS = [Argon2PasswordHasher, PBKDF2PasswordHasher]` (PBKDF2 only to verify, never as first choice) |
| Password rules | `MinimumLengthValidator(12)`, `CommonPasswordValidator`, `UserAttributeSimilarityValidator`, `NumericPasswordValidator` |
| Lockout (per email **and** network; R6 option B, PM decision 2026-12-08) | Kept in `throttle_counters` (ADR-008), **not** on `staff_users` (the lockout columns are dropped). Key `HMAC(THROTTLE_HMAC_KEY, "SIGNIN_ACCT|" + lower(trim(email)) + "|" + network)`, counted for **every submitted email, whether an account exists or not**, so known and unknown emails get exactly the same sequence of responses (SEC-003). At `LOCKOUT_THRESHOLD` (5) failures in a `LOCKOUT_MINUTES` (15) window, a `SIGNIN_LOCK` row refuses that email from that network for 15 min with 429 "Too many attempts. Try again later.", even with the right password. A success deletes the key's failure rows. The owner can still sign in from another network (SEC-004). Locally all clients share one address (SEC-005), so on the laptop it behaves like a per-account lock, which only the laptop user can trigger |
| Cross-network detection (alert only) | `SIGNIN_ACCT_ALL` key `HMAC("SIGNIN_ACCT_ALL|" + lower(trim(email)))`, window 24 h. At `SIGNIN_ALERT_PER_DAY` (50) failures it **does not lock**: it logs `signin_attack_suspected` (staff id only, null for unknown emails) and, if the account exists, writes a `SIGNIN_ATTACK_SUSPECTED` account event once per window (SR-063) |
| Throttle (per network) | 20 sign-in POSTs per 15 min per network (`SIGNIN_IP`). Order in the view: `SIGNIN_IP` hit, then the `SIGNIN_LOCK` check, **then** the password hash, so throttled or locked attempts never cost a hash (SR-064) |
| Hash cost | Password hashing runs inside a process-wide `BoundedSemaphore(PASSWORD_HASH_CONCURRENCY=2)` (SR-094): Argon2 uses about 100 MiB per hash |
| Errors | Unknown email, wrong password and deactivated account all show "Email or password is incorrect." with the same status code. A dummy Argon2 check runs for unknown emails (timing within 25 %, SR-061) |
| `next` | Accepted only if `url_has_allowed_host_and_scheme` passes and the path starts with `/staff/`; otherwise the queue (SR-065) |
| Session | Django DB session, JSON serializer. `login()` rotates the session key. The session stores `auth_at` and `last_activity`. `staff.middleware.StaffSessionMiddleware` on `/staff/*`: idle more than 30 min or absolute more than 12 h, or user inactive: flush, then redirect to sign-in with `?next=` and the inactivity message. A password change keeps the current session (`update_session_auth_hash`) and ends all others (SR-055). `SESSION_SAVE_EVERY_REQUEST` stays off (C-8); the middleware saves only on staff requests |
| Extend | `POST /staff/session/extend` (204, `X-CSRFToken` read from the DOM) updates `last_activity` only, never `auth_at`; past the 12 h absolute limit it returns 401 (SR-053) |
| Staff area switch | `STAFF_AREA_ENABLED` (default true). When false, every `/staff/*` route returns 404. The LAN override sets it false, so staff sign in only over `localhost` (SEC-007, SR-144) |
| Demo accounts | Created by `seed_demo` with passwords generated per install (ADR-004). Start-up refuses `DEMO_MODE=false` unless `COOKIE_SECURE=true`, and refuses it while any active account created by `seed_demo` exists (SEC-013, SR-015, SR-024) |
| Authorisation | Deny by default: every staff view has `@staff_required` or `@admin_required` (`staff/decorators.py`, WP-001). No session: 302 to sign-in. Moderator on an admin route: 403 page "You do not have access to this page." A test lists every URL under `/staff/` and checks both (WP-001, extended by WP-010 and WP-011) |
| Cookies | Session cookie `sid`, HttpOnly, SameSite=Lax, `Secure` when `COOKIE_SECURE=true`. CSRF cookie HttpOnly too (forms read the token from the template) |
| Staff language | Staff pages are English only (AS-09): the middleware activates `en` on `/staff/*` |
| Audit | Account changes are written to `staff_account_events` (REQ-118). Sign-in success, failure, lock, permission-denied and attack-suspected are logged with the staff id only (null for unknown emails), never the email, password or IP (SR-066) |
| Django admin | Not installed |

## Consequences

- Positive: no new dependency beyond `argon2-cffi`. Every REQ-112 and REQ-113 rule has a single, testable place.
- Positive (R6 resolved by option B): no email enumeration through lockout, and no targeted lockout of a staff member from other networks. The attacker still sees the REQ-113 numbers (5 / 15 min / 15 min). REQ-113 allows "lockout or throttling", so no deviation; STORY-019 AC3 wording changes (CHANGE REQUEST to the business-analyst, SECREQ-001 section 16). No CEO risk acceptance is needed (TM-001 section 7).
- Negative: guessing is limited per network, not globally; an attacker with many networks gets 5 tries per 15 min per network. Argon2id and 12+ character passwords keep that slow, and the cross-network alert makes it visible.
- Negative: no MFA and no TLS locally (risk R10). Both are required before any real use.
- Follow-up: WP-001 (model without lockout columns, decorators, settings, start-up guards, `STAFF_AREA_ENABLED`), WP-003 (throttle scopes and keys), WP-010 (sign-in order, lock, alert, middleware, extend, session warning), WP-011 (account management, password change, last-administrator rule).
