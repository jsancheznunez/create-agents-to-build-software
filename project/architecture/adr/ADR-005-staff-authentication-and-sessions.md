---
id: ADR-005
title: Staff authentication, roles and sessions with Django auth
status: PROPOSED
owner: software-architect
updated: 2026-12-08
links: [ARCH-001, ADR-001, ADR-006, ADR-008, STORY-019, STORY-031, REQ-110, REQ-111, REQ-112, REQ-113, REQ-118]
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
| A Django auth with a custom `StaffUser` (email login), Argon2id, lockout fields on the user, a middleware for idle and absolute timeouts | Upstream-maintained hashing, session rotation and CSRF. No new dependency beyond `argon2-cffi` | Lockout and timeouts are about 150 lines of our own code to test |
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
| Lockout (per account) | In one IMMEDIATE transaction: if `locked_until > now`, refuse with "Too many attempts. Try again later." (even with the right password). On failure: reset the window if `first_failed_login_at` is older than 15 min, increment `failed_login_count`, and at 5 set `locked_until = now + 15 min`. On success: reset the counters |
| Throttle (per network) | 20 sign-in POSTs per 15 min per network (`SIGNIN_IP` scope, ADR-008), so one source cannot lock out every account quickly |
| Errors | Unknown email, wrong password and deactivated account all show "Email or password is incorrect." The work done is the same in each case (a dummy hash check runs for unknown emails) |
| Session | Django DB session. `login()` rotates the session key. The session stores `auth_at` and `last_activity`. `staff.middleware.StaffSessionMiddleware` on `/staff/*`: idle more than 30 min or absolute more than 12 h, or user inactive: flush, then redirect to sign-in with `?next=` and the inactivity message |
| Extend | `POST /staff/session/extend` (204) updates `last_activity`. Used by the session warning dialog (ui-spec 3.20) |
| Authorisation | Deny by default: every staff view has `@staff_required` or `@admin_required` (`staff/decorators.py`, WP-001). No session: 302 to sign-in. Moderator on an admin route: 403 page "You do not have access to this page." A test lists every URL under `/staff/` and checks both (WP-001, extended by WP-010 and WP-011) |
| Cookies | Session cookie `sid`, HttpOnly, SameSite=Lax, `Secure` when `COOKIE_SECURE=true`. CSRF cookie HttpOnly too (forms read the token from the template) |
| Staff language | Staff pages are English only (AS-09): the middleware activates `en` on `/staff/*` |
| Audit | Account changes are written to `staff_account_events` (REQ-118). Sign-in success, failure and lockout are logged with the staff id only, never the email or IP |
| Django admin | Not installed |

## Consequences

- Positive: no new dependency beyond `argon2-cffi`. Every REQ-112 and REQ-113 rule has a single, testable place.
- Negative: **per-account lockout lets anyone who knows a staff email lock that account out for 15 minutes** (risk R6). The per-network throttle limits the rate. The security-engineer must recommend keeping it or switching to throttling without a hard lock. Keeping it needs the CEO to accept the risk (M4).
- Negative: no MFA and no TLS locally (risk R10). Both are required before any real use.
- Follow-up: WP-001 (model, decorators, settings), WP-010 (sign-in, lockout, middleware, extend, session warning), WP-011 (account management, password change, last-administrator rule).
