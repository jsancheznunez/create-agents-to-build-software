---
id: SECREV-001
title: Security code review 1 - built prototype (branch incident-app-work)
status: IN_REVIEW
owner: security-engineer
updated: 2026-12-09
links: [SECREQ-001, TM-001, ISS-006, SEC-001, SEC-002, SEC-003, SEC-005, SEC-006, SEC-008, SEC-009]
---
# Security code review 1 - built prototype

**Scope:** `src/incident_reporting/**`, `Dockerfile`, `docker/entrypoint-web.sh`, `compose*.yaml`, `.env.example`, `.gitignore`, `requirements.lock`, against `project/security/security-requirements.md` (SR-###). Focus as assigned by the PM: SEC-001, SEC-002, SEC-003, SEC-005, SEC-006, SEC-008, SEC-009, headers/CSP, cookies, CSRF, deny-by-default, EXIF stripping, unapproved-photo access, public selectors, secrets, dependencies.

**Method:** manual code reading plus the tools below. It is a short review on a tight budget. Items marked "code" were verified by reading the code (and the existence of a matching test was checked), **not** by running that test.

## 1. Verdict

| Severity | Count | IDs |
|---|---|---|
| High | 0 | - |
| Medium | 2 new + 1 carried | SEC-018, SEC-021; SEC-005 (residual, by design) |
| Low | 3 new | SEC-017, SEC-019, SEC-020 |

No High finding. The core controls (body cap, in-memory capped uploads, token traversal guard, EXIF-free re-encode, photo visibility, lockout without enumeration, PII log scrub, headers, CSRF, deny-by-default) are implemented as specified.

## 2. Tools run

| Command | Result |
|---|---|
| `python3 -m pytest -q tests/integration/privacy` | **33 passed** in 0.85 s |
| `python3 -m pip_audit` (the shared sandbox environment) | 55 known vulnerabilities in 8 packages: `httplib2`, `oauthlib`, `opentelemetry-api`, `pip`, `pypdf`, `setuptools`, `soupsieve`, `wheel`. **None is a project dependency** (they are sandbox tooling). `pillow 13.0.0.post1` (local build) could not be audited |
| `python3 -m pip_audit -r requirements.lock --no-deps --disable-pip` (the project's runtime lock) | **No known vulnerabilities found** (Django 5.2.20, pillow 13.0.0, gunicorn 27.0.1, argon2-cffi 25.1.0, whitenoise 6.12.0, sqlparse 0.6.1, asgiref 3.13.0). Warning: the lock has no hashes |
| Secret scan by `Grep` (password/secret/token/key assignments, `DEMO_*_PASSWORD=`, AWS/GitHub/Anthropic key shapes) over the working tree, incl. untracked `run*.json/err` | No secret found. Only test markers, the `noqa: S105` dummy timing password and the Dockerfile's build-only random keys |
| `git log --all -G "(PASSWORD\|SECRET_KEY\|HMAC_KEY)=[A-Za-z0-9]{8,}"` and history search for added `.env`, `.secrets.env`, `demo-credentials.txt`, `data/*` | No hits |
| Grep for `csrf_exempt`, `mark_safe`, `\|safe`, `autoescape off`, `innerHTML`, `document.write`, `bindPopup(string)`, `raw()/extra()/RawSQL/cursor.execute`, `shell=True`, `eval(`, `pickle`, `yaml.load`, `document.cookie`, `Access-Control` | Clean. `cursor.execute` only for the constant PRAGMA at `config/database.py:47`; `ast.literal_eval` (safe) at `core/catalogue.py:30`; `bindPopup` receives a DOM node (`browse/static/browse/browse-map.js:26-52`) |
| `gitleaks`, `semgrep`, `ruff --select S` | **Not run** (not in the allowed command list for this task; no CI workflow exists to show their results) |

## 3. Findings

### Medium

| ID | Location | Finding | Evidence | Fix | Owner |
|---|---|---|---|---|---|
| SEC-018 | `requirements.lock` (all lines), `Dockerfile:20`; no `.github/workflows/` | **Supply chain controls SR-150, SR-151, SR-154 are not in place.** The lock has no hashes and the image runs `pip install -r requirements.lock` without `--require-hashes`. There is no CI pipeline, so no automatic `pip-audit`, no gitleaks scan and no `ruff --select S` gate. Already known as ISS-006 (uv not available). L2 x I2 = 4 | pip-audit warning "users are encouraged to fully hash their pinned dependencies"; Glob finds no `uv.lock` or workflow | 1) Regenerate the lock with hashes (`pip-compile --generate-hashes` or `pip hash`), install with `pip install --require-hashes -r requirements.lock`. 2) Add a CI workflow (actions pinned by SHA, `permissions: contents: read`) running `pip-audit -r requirements.lock`, `gitleaks detect`, `ruff check --select S`. 3) If not done before step 9, record an explicit deviation (M5) | devops-engineer |
| SEC-021 | `docker/entrypoint-web.sh:21`, `photos/processing.py:32,58-66`, `staff/services/auth.py:54-63`, `compose.yaml:37` | **Memory exhaustion of the web container by a few concurrent large non-JPEG photos (SEC-002 residual).** The decode semaphore (`PHOTO_CONCURRENCY=2`) and the hash semaphore are per **process**; gunicorn runs 3 workers x 4 threads, so 6 decodes and 6 Argon2 hashes can run at once. JPEG is bounded by `draft()`, but a PNG/WebP just under `PHOTO_MAX_PIXELS` (50 MP, a small file because it compresses well) is fully decoded: ~200 MB RGBA + ~150 MB RGB canvas during `_flatten`. Estimated peak 6 x ~0.5 GB = ~3 GB, plus up to 12 x 32 MiB bodies, against `mem_limit: 2g` -> OOM kill and restart (public form and staff area down). 6 files are within the `UPLOAD` limit (30/h), and in Docker every client shares one throttle key (SEC-005). Analytical estimate, **not** load-tested. L2 x I2 = 4 | Code reading; worker/thread counts and mem limit as cited | Pick one (recommended first): 1) Cap non-JPEG input lower (for example 16-24 MP for PNG/WebP) since they cannot use `draft()`; 2) Make the effective limit global: `PHOTO_CONCURRENCY=1` and document "effective = workers x PHOTO_CONCURRENCY", or use one worker with threads; 3) Add a QA test that uploads 6 concurrent 49 MP PNGs under `docker compose` and checks the container is not restarted | software-developer (1, 2), devops-engineer (2), qa-tester (3) |
| SEC-005 (carried, not new) | `core/throttle.py:76-94` | Implemented exactly as SR-016 (XFF ignored at 0 hops, n-th from the right otherwise, IPv6 /64). Residual by design: behind Docker's port proxy all clients share one key, so one abuser can exhaust `SUBMIT` (5/h) or `LOOKUP` for everyone, and the LAN override (`compose.lan.yaml:12-13`) widens that to the whole LAN | Code; tests `test_sr016_*` exist | Keep the SR-083 note in the test plan and runbook; state the limitation in the final report (R-item). No code change for the prototype | project-manager (final report), qa-tester (SR-083) |

### Low

| ID | Location | Finding | Fix | Owner |
|---|---|---|---|---|
| SEC-017 | `.gitignore`; repo root `run.json`, `run*.err`, `run2-6.json`, `ceo-instruction.txt` (untracked) | Agent run logs and an instruction file sit untracked in the repo root and are not ignored. A broad `git add .` would commit them; logs of this kind often carry paths, prompts or tool output. No secret found in them today | Add `run*.json`, `run*.err` and the instruction file to `.gitignore`, or move them out of the repo | devops-engineer |
| SEC-019 | `core/throttle.py:125-128,170-171` | `SIGNIN_ACCT` uses a fixed window aligned to 15-minute boundaries, so 4 failures just before a boundary and 4 just after do not lock (SR-062 says "5 failures in 15 min"). Online guessing stays capped by `SIGNIN_IP` (20 / 15 min), so impact is small | Use a sliding count (sum of the current and previous window) or a per-key "first failure" timestamp for `SIGNIN_ACCT` | software-developer |
| SEC-020 | `docker/entrypoint-web.sh:19-24` | SR-124 partly met: no access log and `--log-level warning` are set, but there is no `logconfig_dict`, so gunicorn **master** messages go to stderr in gunicorn's text format, outside the JSON handler and `PiiScrubFilter`. Worker-side `gunicorn.error` is re-routed by Django's `LOGGING` (`core/logging.py:219`). At warning level the master logs no client data today | Add a `gunicorn.conf.py` with `logconfig_dict = build_logging_config(...)` | devops-engineer |

### Observations (no finding)

- Several staff views are still stubs taking `**kwargs` (`moderation/views_edit.py`, `views_status.py`, `views_teamwork.py`, `views_search.py`, `views_export.py`, `catalog/views_*.py`, `notifications/views.py`). They are all decorated, so deny-by-default holds, but SR-136 (CSV injection) and parts of SR-072/SR-073 cannot be verified until they are built. Re-review them when implemented.
- `GET /report/check` creates a session and a draft (`wizard/views_start.py:50-58`). It is throttled by `DRAFT` (SEC-010 mitigation), so it is accepted.
- `BodySizeLimitMiddleware` caps the whole body at 32 MiB, which also bounds the multipart file total, so the handler's `StopUpload` path is a second line of defence.

## 4. Requirement coverage (SR ids)

**V** = verified in code (test present, not run), **T** = verified by a test run in this review, **P** = partly met, **X** = not met, **N** = not verified (out of budget or not built).

| Area | Verified | Partly / not met / not verified |
|---|---|---|
| Config and secrets | V: SR-010/011 (`config/env.py:149,234-235`), SR-012 (`env.py:239-241`), SR-013 (`settings_base.py:67-68`, `env.py:215-218`), SR-014 (`.gitignore`, `.env.example` placeholders only), SR-015 (`env.py:244-245`), SR-016 | - |
| Demo credentials (SEC-008) | V: SR-020 (grep, history and `test_source_rules.py:86`), SR-021 (`bootstrap.py:80-131`, mode 0600, `O_EXCL`), SR-022 code path (`bootstrap.py:146` prints names only) | N: SR-022 runtime `docker compose logs` capture (no Docker); SR-023, SR-024 |
| Headers | V: SR-030 (`core/security.py:22-36`, applied by outermost header middleware so WhiteNoise and the 413 page are covered), SR-031, SR-032, SR-033, SR-034, SR-035 (no `Access-Control` anywhere), SR-036 | - |
| CSRF | V: SR-040 (no `csrf_exempt`), SR-041, SR-042 (`settings_base.py:139-143`) | N: SR-043, SR-044 (only spot-checked: cancel and retention run are POST-only for changes) |
| Sessions and cookies | V: SR-050, SR-051 (`settings_base.py:127-137`), SR-052 (`login()` at `staff/services/auth.py:111`), SR-053 (`staff/middleware.py:33-62`), SR-054 (`views_auth.py:75-82`) | N: SR-055, SR-056 code seen (`wizard/draft.py:66-73`) but not tested |
| Auth and lockout (SEC-003) | V: SR-060, SR-061 (dummy hash at `auth.py:87-93`), SR-062 (failures counted for every submitted email, same outcome for real, unknown and inactive), SR-063, SR-064 (`auth.py:101-105` before hashing), SR-065 (`views_auth.py:25-34`), SR-066 (`staff_id` only) | P: SR-062 window semantics (SEC-019) |
| Authorisation | V: SR-070/071 (every `/staff/` view has `@staff_required`/`@admin_required`; resolver-based test exists), SR-072 photo decision (`photos/services.py:142-146`), SR-074 | N: SR-072/073 on stub views |
| Rate limits (SEC-005) | V: SR-080 for SUBMIT, LOOKUP, DRAFT, UPLOAD (counted before decode, `wizard/views_details.py:79-84`), SIGNIN_IP, SIGNIN_ACCT; SR-081 HMAC only; SR-082 | P: SEC-005 residual |
| Uploads (SEC-001, SEC-002, SEC-006) | V: SR-090 (`core/middleware.py:36-90`, first in `MIDDLEWARE`), SR-091 (`photos/upload.py`, no temp-file handler), SR-092, SR-093, SR-095, SR-096 (`wizard/draft.py:128-136`, `photos/storage.py:42-54`), SR-097 (`core/converters.py`) | P: SR-094 is per process (SEC-021) |
| EXIF and image pipeline | V: SR-100, SR-101 (header pixel check before `load()`), SR-102, SR-103, SR-104 (new JPEG with `info` cleared and no metadata kwargs, `photos/processing.py:69-74`), SR-106 | N: SR-105 |
| Photo serving and public data | V: SR-110 (`photos/selectors.py:64-80`: one query for APPROVED + published + not anonymised; no conditional-GET middleware; unapproved, hidden and unknown give the same 404), SR-111, SR-113 field list (`reports/selectors/public.py:181-218`, no private column), public selectors use explicit `values()` lists. T: SR-112 (privacy suite 33 passed) | N: SR-114, SR-115 |
| Logging (SEC-009) | V: SR-120 (filter on the handler), SR-121, SR-122 (path replaced by URL name), SR-123 | P: SR-124 (SEC-020). N: SR-125 end-to-end capture |
| Injection and output | V: SR-130, SR-131, SR-132, SR-134 (grep) | N: SR-133 (e2e), SR-136 (stub), SR-137 |
| Containers | V (compose review): SR-143 (non-root, read-only, tmpfs 64m, cap_drop, no-new-privileges, mem and pids limits), SR-144 (web and Mailpit UI on 127.0.0.1; LAN override disables staff) | N: SR-140 to SR-142, SR-145 |
| Dependencies | V: SR-152 (versions in lock; pip-audit clean) | X: SR-150, SR-151, SR-154 (SEC-018). N: SR-153, SR-155, SR-156 (Python base tag pinned to minor only, `Dockerfile:7`) |

## 5. Security tests proposed for QA (step 6)

- SEC-021: with `docker compose`, send 6 concurrent `POST /report/details` each with one 7000x7000 PNG (fits in 10 MB); expect no container restart (`docker inspect` RestartCount unchanged) and a 200/429/503 answer for each.
- SEC-019: 4 failed sign-ins just before a 15-minute boundary and 2 just after for the same email; expect the 6th refused once the fix is in.
- Re-run the checklist in `security-requirements.md` section 17 on the release candidate, including gitleaks and pip-audit once CI exists.
