---
id: SECREQ-001
title: Security requirements - testable controls for developers, devops and QA
status: IN_REVIEW
owner: security-engineer
updated: 2026-12-08
links: [TM-001, NFR-001, CONTRACTS-001, ADR-004, ADR-005, ADR-006, ADR-007, ADR-008, ADR-009, ADR-012, ADR-013, ADR-014, ADR-015, REQ-110, REQ-111, REQ-112, REQ-113, REQ-114, REQ-115, REQ-116, REQ-117, REQ-118, REQ-121, REQ-122, REQ-124, REQ-156]
---
# Security requirements

Each requirement is testable. **Level**: `MUST` blocks step 9; `SHOULD` needs a tracked task if it is deferred. **WP** is the work package that builds it. **Verify** is the test or check that proves it; "unit" and "integ" tests belong to the WP owner, "e2e" and "manual" to QA in step 6. Findings are in TM-001 (`project/security/threat-model.md`).

Items marked **[pending R6]** or **[pending creds]** follow the PM's decisions in TM-001 sections 7 and 8. They are written for the recommended options.

## 1. Configuration and secrets

| ID | Requirement | Level | WP | Verify | Source |
|---|---|---|---|---|---|
| SR-010 | `config/env.py` refuses to start on a missing, short (`SECRET_KEY` < 50, `THROTTLE_HMAC_KEY` < 32) or placeholder (`change-me` prefix) secret, with a message that **does not echo the value** | MUST | WP-001 | unit: each case exits non-zero; the message has no secret | REQ-117 |
| SR-011 | `SECRET_KEY` and `THROTTLE_HMAC_KEY` are different values. Start-up refuses them if they are equal | MUST | WP-001 | unit | ADR-008 |
| SR-012 | `DEBUG` is false everywhere except the pytest settings. Start-up refuses `DEBUG=true` outside tests | MUST | WP-001 | unit; integ: a forced 500 shows no traceback | REQ-115 |
| SR-013 | `ALLOWED_HOSTS` comes from env only (default `localhost,127.0.0.1`); never `*`. Absolute URLs are built only from `SITE_BASE_URL`, never from `request.get_host()`. `USE_X_FORWARDED_HOST = False`; `SECURE_PROXY_SSL_HEADER` unset | MUST | WP-001, WP-016 | unit; a bad `Host` header gets 400; email links use `SITE_BASE_URL` | Host-header poisoning |
| SR-014 | `.env` is gitignored. `.env.example` holds only placeholders and the CI secret scan passes | MUST | WP-001, WP-004 | CI secret scan; review | REQ-117 |
| SR-015 | `DEMO_MODE=false` requires `COOKIE_SECURE=true`, otherwise start-up refuses | SHOULD | WP-001 | unit | SEC-013 |
| SR-016 | New `TRUSTED_PROXY_HOPS` (default 0). At 0, `X-Forwarded-For` is ignored and the key is `REMOTE_ADDR`. At n > 0, the network is the n-th address from the right of `X-Forwarded-For` | MUST | WP-003 | unit: spoofed XFF ignored at 0; correct pick at 1 | SEC-005 |

## 2. Demo credentials [pending creds]

| ID | Requirement | Level | WP | Verify | Source |
|---|---|---|---|---|---|
| SR-020 | No fixed demo password exists anywhere in the repo: README, docs, compose, `.env.example`, Makefile, tests, CI | MUST | all; WP-004 | CI secret scan plus a grep test for the `DEMO_*_PASSWORD=` lines; review at step 9 | SEC-008, REQ-117 |
| SR-021 | On first start, the web entrypoint generates every secret not supplied by `.env` (`SECRET_KEY`, `THROTTLE_HMAC_KEY`, three demo passwords via `secrets`). It stores them in `/data/.secrets.env` and `/data/demo-credentials.txt` with mode 0600, owned by the app user. Supplied values take precedence; placeholders are still refused | MUST | WP-004, WP-001 | `make smoke` on a fresh volume starts without editing `.env`; file modes checked; a second start reuses the values; `make reset` changes them | SEC-008, REQ-150 |
| SR-022 | `make credentials` prints the demo logins. Passwords never appear in container stdout or the JSON logs | MUST | WP-004, WP-015 | Capture `docker compose logs` after a fresh start and grep for each generated password: 0 hits | SEC-008, REQ-156 |
| SR-023 | Demo passwords pass REQ-112 validators; demo emails use `example.org` only | MUST | WP-015 | integ | REQ-112 |
| SR-024 | `seed_demo` records `details.source = "seed_demo"` on each demo account's CREATED event. With `DEMO_MODE=false`, start-up refuses while any such account is active | SHOULD | WP-015, WP-001 | integ | SEC-013 |

## 3. Security headers

| ID | Requirement | Level | WP | Verify | Source |
|---|---|---|---|---|---|
| SR-030 | Every HTML response carries exactly: `Content-Security-Policy: default-src 'self'; img-src 'self' data: <tile origin>; script-src 'self'; style-src 'self'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; form-action 'self'; base-uri 'none'`. `<tile origin>` is scheme plus host derived from `MAP_TILE_URL` (no path, no wildcard beyond the `{s}` subdomains of that host). No `unsafe-inline` or `unsafe-eval` | MUST | WP-001 | integ: header on a public page, staff page, 404 and 500; e2e: zero CSP violation reports on every page, including maps | REQ-115, T9 |
| SR-031 | Every response (HTML, JSON, images, static): `X-Content-Type-Options: nosniff`. HTML: `X-Frame-Options: DENY`, `Cross-Origin-Opener-Policy: same-origin`, `Permissions-Policy: geolocation=(self), camera=(), microphone=(), payment=(), usb=()` | MUST | WP-001 | integ | REQ-115 |
| SR-032 | `Referrer-Policy`: `no-referrer` on `/lookup`, `/staff/*`, `/unsubscribe/*`; `strict-origin-when-cross-origin` elsewhere | MUST | WP-001 | integ per route group | contracts 14 |
| SR-033 | `Cache-Control: no-store` on `/report/*`, `/lookup`, `/staff/*`, `/unsubscribe/*`, staff and draft photos; `no-cache` on public photos and the map-points API | MUST | WP-001, WP-005, WP-009 | integ | contracts 7.2, 14 |
| SR-034 | HSTS (`max-age=31536000`, no `preload`) only when `COOKIE_SECURE=true` | MUST | WP-001 | unit both ways | ADR-005 |
| SR-035 | No CORS: no route sends `Access-Control-Allow-Origin` | MUST | WP-001 | integ on the map-points API and photos | secure-coding |
| SR-036 | Photo responses add `Cross-Origin-Resource-Policy: same-origin` | SHOULD | WP-005 | integ | hot-linking |

## 4. CSRF

| ID | Requirement | Level | WP | Verify | Source |
|---|---|---|---|---|---|
| SR-040 | `CsrfViewMiddleware` is on. **No** `@csrf_exempt` anywhere (a grep test fails the build). Every POST, public and staff, including `set_language`, sign-in, sign-out, session extend and the XHR photo upload, needs a valid token | MUST | WP-001 + every WP | integ: a POST without a token on every POST route returns 403 with the shell CSRF page, built from the resolver | REQ-115 |
| SR-041 | `CSRF_COOKIE_HTTPONLY = True`. JS reads the token from the DOM (a hidden input or `meta`), never from `document.cookie`. `X-CSRFToken` is used for `/staff/session/extend` | MUST | WP-001, WP-007, WP-010 | unit on the JS helper; e2e extend works | ADR-005 |
| SR-042 | `CSRF_COOKIE_SAMESITE = "Lax"`, `CSRF_COOKIE_SECURE = COOKIE_SECURE`. `CSRF_TRUSTED_ORIGINS` contains only the origin of `SITE_BASE_URL` | MUST | WP-001 | unit | REQ-115 |
| SR-043 | A CSRF failure on a wizard step keeps the draft (server-side) and shows the translated 403 page | MUST | WP-001, WP-006 | integ | contracts 3.1 |
| SR-044 | State never changes on GET. Unsubscribe, cancel, deactivate and retention-run GETs only show confirm pages | MUST | all | integ: GET each route, assert no DB change | ADR-014 |

## 5. Sessions and cookies

| ID | Requirement | Level | WP | Verify | Source |
|---|---|---|---|---|---|
| SR-050 | Session cookie `sid`: `HttpOnly`, `SameSite=Lax`, `Secure` when `COOKIE_SECURE=true`, `Path=/`, no `Domain`. DB backend, JSON serializer (never pickle). `SESSION_COOKIE_AGE = 86400` | MUST | WP-001 | integ: `Set-Cookie` attributes | ADR-005, ADR-006 |
| SR-051 | Language cookie: `SameSite=Lax`, `HttpOnly`, `Secure` when `COOKIE_SECURE=true` | SHOULD | WP-001 | integ | |
| SR-052 | Sign-in rotates the session key (`login()`), and the old key is no longer valid | MUST | WP-010 | integ: the old cookie value gets 302 to sign-in after login | REQ-113 |
| SR-053 | Staff middleware: idle over 30 min **or** over 12 h since `auth_at`: flush, then redirect to sign-in. `/staff/session/extend` updates only `last_activity`, never `auth_at`, and returns 401 past the absolute limit | MUST | WP-010 | integ with a frozen clock: 29/31 min, 11h59/12h01, extend at 11h59 does not pass 12 h | REQ-113 |
| SR-054 | Sign-out (POST) flushes the session and deletes the cookie | MUST | WP-010 | integ | STORY-019 AC4 |
| SR-055 | Deactivation ends the user's sessions at their next request. A password change keeps the current session (`update_session_auth_hash`) and invalidates all others | MUST | WP-010, WP-011 | integ with two clients | STORY-031 |
| SR-056 | Public drafts are discarded when `now > draft.created_at + 24 h`, regardless of the session's sliding expiry | MUST | WP-006 | unit with a frozen clock | SEC-010, ADR-006 |

## 6. Authentication and lockout [pending R6]

| ID | Requirement | Level | WP | Verify | Source |
|---|---|---|---|---|---|
| SR-060 | `PASSWORD_HASHERS[0]` is Argon2id. Validators: length 12, common list, similarity, numeric. Hashes never appear in logs, events or templates | MUST | WP-001, WP-011 | unit: stored hash starts with `argon2$argon2id$` | REQ-112 |
| SR-061 | Unknown email, wrong password and inactive account all give "Email or password is incorrect." with the same status code. A dummy Argon2 check runs for unknown emails | MUST | WP-010 | integ; timing check (median of 20 tries within 25 %) | REQ-112 |
| SR-062 | Failure counter in `throttle_counters`, scope `SIGNIN_ACCT`, key `HMAC(THROTTLE_HMAC_KEY, "SIGNIN_ACCT|" + lower(trim(email)) + "|" + network)`, kept for **every submitted email whether it exists or not**. At 5 failures in 15 min, attempts for that email from that network are refused for 15 min with 429 "Too many attempts. Try again later.", even with the right password. Success resets that key | MUST | WP-003 (scope), WP-010 | integ: **the same sequence of status codes and messages for a real and an unknown email** (6 tries each); the right password is refused while locked; another network key (injected) can sign in | SEC-003, SEC-004, REQ-113 |
| SR-063 | A per-account failure counter across all networks (50 / 24 h) does **not** lock. It logs `signin_attack_suspected` (staff id only) and writes a staff account event | SHOULD | WP-010 | integ | SEC-004 |
| SR-064 | `SIGNIN_IP` (20 / 15 min per network) and the `SIGNIN_ACCT` lock are checked **before** any password hash is computed | MUST | WP-010 | unit: the hasher is not called when throttled | SEC-002 |
| SR-065 | Sign-in `next` is accepted only if `url_has_allowed_host_and_scheme` passes and the path starts with `/staff/`; otherwise go to the queue | MUST | WP-010 | integ: `//evil.example`, `/\evil.example`, `https://evil.example`, `javascript:alert(1)`, `/staffx` all go to the queue | T14 |
| SR-066 | Sign-in, failure, lockout, permission-denied and attack-suspected events are logged with `staff_id` only (null for unknown emails); never the email, password or IP | MUST | WP-010 | log capture test | REQ-156 |

## 7. Authorisation

| ID | Requirement | Level | WP | Verify | Source |
|---|---|---|---|---|---|
| SR-070 | Every view under `/staff/` has `@staff_required` or `@admin_required`. The deny-by-default test builds its URL list **from the URL resolver** (not a hand-made list), calls GET and POST without a session (302 to sign-in, or 401 problem for `/staff/session/extend`, never 2xx), and calls admin routes as a moderator (403) | MUST | WP-001 (+ every staff WP keeps it green) | integ | REQ-110, REQ-111, T3 |
| SR-071 | The decorators set a marker attribute. A test asserts that every resolved staff view carries it | MUST | WP-001 | integ | T3 |
| SR-072 | Object checks: photo decision with a `photo_id` that does not belong to `<id>` returns 404 and changes nothing. Account routes with an unknown id return 404. The duplicate reference cannot point to the report itself | MUST | WP-011, WP-012, WP-013 | integ | IDOR |
| SR-073 | Role and status come only from the server: no hidden field or query parameter can set `role`, `actor`, `status` (other than `to_status` validated by the transition table) or `submitted_at` | MUST | WP-011, WP-012, WP-013 | integ: extra POST fields are ignored | mass assignment |
| SR-074 | No Django admin, no debug toolbar, no `MEDIA_URL` route, no `django.views.static.serve` | MUST | WP-001 | integ: `/admin/` and `/media/...` return 404 | contracts 2.3 |

## 8. Rate limits and abuse

| Scope | Limit (env default) | Counted | Over the limit | Status |
|---|---|---|---|---|
| `SUBMIT` | 5 / 3600 s per network | Each submit POST that passes the honeypot and time checks | 429 review page, draft kept | in design |
| `LOOKUP` | 20 / 600 s | Each non-empty lookup POST | 429 `lookup.limit` | in design |
| `SIGNIN_IP` | 20 / 900 s | Each sign-in POST | 429 generic | in design |
| `SIGNIN_ACCT` **(new)** | 5 / 900 s per (email, network), lock 900 s | Each failed sign-in | 429 generic | SEC-003/004 |
| `UPLOAD` **(new)** | 30 files / 3600 s per network (`UPLOAD_LIMIT_PER_HOUR`) | Each file received at step 3, **before decoding** | 429 on step 3, message `details.photos.limit` (NEW), draft and staged photos kept | SEC-002 |

| ID | Requirement | Level | WP | Verify | Source |
|---|---|---|---|---|---|
| SR-080 | The five scopes above are implemented with the values from env, and checked **before** the expensive or protected action | MUST | WP-003, WP-007, WP-008, WP-010 | integ per scope: request n+1 gets 429; the expensive function is not called | ADR-008, SEC-002 |
| SR-081 | Throttle rows store only the HMAC key, never a raw IP or email. Rows older than 24 h are purged hourly | MUST | WP-003, WP-014 | integ: inspect the table after hits | REQ-122 |
| SR-082 | Honeypot or too-fast submit: no report, no photo moved, a random unstored reference, `honeypot_triggered` logged without data | MUST | WP-007 | integ | STORY-011 |
| SR-083 | The QA test plan and the perf script document that, in Docker, all clients share one network key (SEC-005), and raise the limits through env for load and e2e runs | MUST | QA, WP-004 | review of the test plan | SEC-005 |

## 9. Upload handling (SEC-001, SEC-002)

| ID | Requirement | Level | WP | Verify | Source |
|---|---|---|---|---|---|
| SR-090 | A body-size middleware is **first** in `MIDDLEWARE`. A POST with `Content-Length` over the route cap (32 MiB on `/report/details`, 1 MiB elsewhere) gets 413 (`err.413` page) **without reading the body**. A POST without `Content-Length` gets 411 | MUST | WP-001 | integ: a 33 MiB declared length gets 413 and the view is not called; chunked gets 411; 31 MiB passes | SEC-001 |
| SR-091 | `FILE_UPLOAD_HANDLERS = ["...CappedUploadHandler", "django...MemoryFileUploadHandler"]` and `FILE_UPLOAD_MAX_MEMORY_SIZE = 32 MiB`. The capped handler raises `StopUpload(connection_reset=True)` past 32 MiB total and skips (`SkipFile`) any single file over `PHOTO_MAX_BYTES`, reporting it as `details.photos.size` with the file name. **No upload byte is written to disk before processing** | MUST | WP-005 | integ: an 11 MiB file is skipped with the message while the other fields and files are kept; no file appears in `/tmp` or `FILE_UPLOAD_TEMP_DIR` during the request | SEC-001, ADR-007 |
| SR-092 | `DATA_UPLOAD_MAX_NUMBER_FILES = 10`, `DATA_UPLOAD_MAX_NUMBER_FIELDS = 200`, `DATA_UPLOAD_MAX_MEMORY_SIZE = 1 MiB` (non-file data) | MUST | WP-001 | unit on settings; integ: 11 files gets 400 | SEC-001 |
| SR-093 | At most 3 staged photos per draft (staged plus new); the 4th file gets `details.photos.max` | MUST | WP-007 | integ | REQ-114 |
| SR-094 | Decode and encode run inside a process-wide `threading.BoundedSemaphore(PHOTO_CONCURRENCY=2)`. Password hashing uses its own semaphore of 2 | MUST | WP-005, WP-010 | unit: the third concurrent call waits | SEC-002 |
| SR-095 | Staging quota: when `media/staging` holds more than `STAGING_MAX_BYTES` (default 1 GiB), new photos are refused with 503 and a retry message; the draft is kept | SHOULD | WP-005, WP-007 | integ with a small quota | SEC-002 |
| SR-096 | Staged tokens: every client-supplied token (`remove_photo`, `/report/photos/<token>`) must match `^[0-9a-f]{32}$` **and** be in `session["draft"]["photos"]` before any file-system call. `photos.storage` builds paths only from validated hex and asserts `path.resolve().is_relative_to(root.resolve())` | MUST | WP-005, WP-007 | integ: `../x`, `..%2Fx`, an absolute path, another session's valid token, an upper-case hex: all 404 or ignored, no file touched | SEC-006 |
| SR-097 | URL converters: `<token>` is `[0-9a-f]{32}`; `<photo_public_id>` is `[A-Za-z0-9_-]{22}`; `<public_id>` is `[2-9A-HJ-NP-Z]{10}`; `<id>`/`<photo_id>` is `int` | MUST | WP-001 | route contract test | SEC-006 |

## 10. EXIF stripping and image processing (REQ-114, REQ-124)

| ID | Requirement | Level | WP | Verify | Source |
|---|---|---|---|---|---|
| SR-100 | `Image.open(fp, formats=["JPEG", "PNG", "WEBP"])`; `verify()` on one handle, decode on a fresh handle. The browser's file name and content type are ignored | MUST | WP-005 | integ: renamed PDF, SVG, GIF, HEIC, TIFF, BMP and a JPEG-header-plus-HTML polyglot are refused with `details.photos.type` | ADR-007 |
| SR-101 | `width * height <= PHOTO_MAX_PIXELS` (50,000,000) is checked right after `open()` (header only) and **before** `load()`. `Image.MAX_IMAGE_PIXELS` is also set so Pillow raises its own error above that. No reliance on a process-global `warnings` filter. `ImageFile.LOAD_TRUNCATED_IMAGES` stays `False` | MUST | WP-005 | integ: decompression-bomb PNG (huge dimensions, tiny file) is refused quickly and memory stays low; a truncated JPEG is refused | SEC-002 |
| SR-102 | JPEG decode uses `img.draft("RGB", (2560, 2560))`. Multi-frame images (animated WebP, MPO from phone JPEGs) use frame 0 only | MUST | WP-005 | integ: animated WebP and MPO samples give one still JPEG | SEC-002 |
| SR-103 | Pipeline: `exif_transpose`, then RGB (alpha flattened on white), then the long edge at most 2560 (thumbnail 400), then `save(format="JPEG", quality=85, optimize=True)` with **no** `exif`, `icc_profile`, `xmp`, `comment` or `pnginfo` arguments | MUST | WP-005 | unit | ADR-007 |
| SR-104 | No metadata survives in the full image **or** the thumbnail. Output `getexif()` is empty; `info` has no `exif`, `xmp`, `icc_profile`, `photoshop`, `comment`. **Byte check:** the output contains none of `Exif\0\0`, `http://ns.adobe.com/xap/`, `Photoshop 3.0`, `ICC_PROFILE`, or the sample's marker strings (camera model, GPS values) | MUST | WP-005 | integ with generated samples: JPEG with GPS EXIF, IPTC (APP13), XMP (APP1), ICC and a COM comment; PNG with eXIf, iTXt XMP and tEXt; WebP with EXIF and XMP chunks; an MPO | REQ-124 |
| SR-105 | Seeded demo photos go through the same pipeline (`process_image_bytes`) | MUST | WP-015 | integ | REQ-124 |
| SR-106 | Stored files have random names (`uuid4().hex`), mode 0640, are owned by the app user, and live under `DATA_DIR/media` (outside static). Files move from staging to final only on commit | MUST | WP-005 | integ | ADR-007 |

## 11. Photo serving and public data

| ID | Requirement | Level | WP | Verify | Source |
|---|---|---|---|---|---|
| SR-110 | Public photo views return 200 only when `decision = APPROVED`, the report is in the published set and `anonymised_at IS NULL`. The check runs **before** any conditional-GET (304) handling. The 404 is identical for "does not exist" and "not allowed" | MUST | WP-005 | integ: PENDING, HIDDEN, SUBMITTED, REJECTED, anonymised and unknown all give an identical 404; hide-after-publish gives 404 on the next request, also with `If-None-Match`/`If-Modified-Since` | STORY-022 AC3, T5 |
| SR-111 | Photo responses: `Content-Type: image/jpeg`, `Content-Disposition: inline`, `nosniff`, cache headers per SR-033 | MUST | WP-005 | integ | contracts 7.2 |
| SR-112 | The privacy harness (`make_private_report`) also seeds: the reference (both formats), staff name and staff email, submission token, the hidden photo's `public_id` and storage hex, the integer report id, the masked-email form, and a distinctive description on a SUBMITTED and on a REJECTED report. `assert_no_private_data` fails on any of them in **every** public HTML page, the map-points JSON, lookup results (except the reference itself on its own lookup) and emails | MUST | WP-003 (+ each public WP) | integ | REQ-121, T6 |
| SR-113 | Map-points JSON validates against contracts section 6 with `additionalProperties: false` | MUST | WP-009 | contract test | REQ-121 |
| SR-114 | Staff pages show the email only masked | MUST | WP-012 | integ | UQ-13 |
| SR-115 | The stored report has no IP, user agent or other device id | MUST | WP-007 | integ: inspect the row | REQ-122 |

## 12. Logging without PII (SEC-009)

| ID | Requirement | Level | WP | Verify | Source |
|---|---|---|---|---|---|
| SR-120 | `LOGGING` attaches the JSON formatter and `PiiScrubFilter` to the **handler** (not only to loggers), so every record from root, `django`, `django.request`, `django.security.*`, `django.db.backends` (level WARNING), `gunicorn.error` and `py.warnings` passes through it | MUST | WP-001, WP-004 | integ: a record from each named logger is scrubbed | REQ-156 |
| SR-121 | Scrubbed keys (dropped): `email`, `reporter_email`, `description`, `lat`, `lng`, `location_text`, `note`, `body`, `public_note`, `internal_note`, `reason`, `reference`, `duplicate_reference`, `password`, `current_password`, `new_password`, `new_password_confirm`, `password_confirm`, `token`, `submission_token`, `website`, `name`, `csrfmiddlewaretoken`, `sid`, `cookie`, `authorization`, `next`, `remote_addr`, `ip`. Masked by regex in any message: email-like strings, references (`[2-9A-HJ-NP-Z]{4}-?[2-9A-HJ-NP-Z]{4}-?[2-9A-HJ-NP-Z]{4}`), coordinates (`-?\d{1,3}\.\d{4,}`), IPv4 and IPv6 | MUST | WP-001 | unit per key and pattern | T11 |
| SR-122 | The request log field is the URL **name** (`wizard:draft_thumb`), not the raw path, for routes with secrets in the path (`/report/photos/<token>`, `/unsubscribe/<token>`). No query strings anywhere | MUST | WP-001 | unit | SEC-009 |
| SR-123 | Exceptions are logged with type, module and line, and a scrubbed message; no frame locals and no request body | MUST | WP-001 | integ: a forced exception whose message contains a marker email does not show it | SEC-009 |
| SR-124 | Gunicorn: no access log, `--log-level warning`, error log through the same JSON handler (`logconfig_dict`) | MUST | WP-004 | `make smoke` log capture | ADR-004 |
| SR-125 | End-to-end log check: run the privacy fixture through every public and staff flow, including a forced 500, a CSRF failure, a bad `Host`, a 413 and a sign-in failure, capture all logs, and assert that no marker (SR-112 list plus the test IP) appears | MUST | WP-015 (harness), QA | integ / e2e | REQ-156 |

## 13. Injection, output encoding and redirects

| ID | Requirement | Level | WP | Verify | Source |
|---|---|---|---|---|---|
| SR-130 | ORM only. No `raw()`, `extra()`, `RawSQL` or `cursor.execute` except constant PRAGMAs in `config/database.py`. `order_by`, `annotate` aliases and `FilteredRelation` never take user input (recent Django SQL-injection advisories hit these APIs) | MUST | all | ruff `S608`; grep test; review | REQ-115 |
| SR-131 | Template autoescape on. `|safe`, `mark_safe`, `format_html` with unescaped input and `{% autoescape off %}` banned outside the reviewed `core` template tags (ruff `S308` plus a template grep test) | MUST | all | lint and test | T9 |
| SR-132 | JS never uses `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write` or Leaflet `bindPopup(string)`; popups are DOM nodes built with `textContent`. Data goes to JS through `data-*` attributes or `json_script` only | MUST | WP-001, WP-006, WP-009, WP-013 | grep test on `static/**/*.js`; e2e XSS payload | T9 |
| SR-133 | Stored XSS test: the description, location text, public and internal notes, category names, site texts and staff name, each set to `<img src=x onerror=alert(1)>` and `"><svg onload=alert(1)>`, render escaped on every public and staff page and in map popups | MUST | WP-009, WP-012, WP-013, QA | integ plus e2e (no dialog fired) | REQ-115 |
| SR-134 | No `subprocess` with a shell, `eval`, `exec`, `pickle` or `yaml.load` in `src/` | MUST | all | ruff `S` rules | secure-coding |
| SR-135 | The `set_language` `next` is checked by Django's helper; the test covers the SR-065 payloads | MUST | WP-001 | integ | T14 |
| SR-136 | CSV export (COULD): cells starting with `=`, `+`, `-`, `@`, tab or CR get a leading `'`; every field is quoted. Exports `public_id`, not the reference | MUST if built | WP-020 | integ | T18, SEC-016 |
| SR-137 | The 911 `tel:911` link and the word "911" in the banner are template constants. `save_texts` refuses an `emergency_line1_<lang>` without "911" | MUST (constants); SHOULD (validator) | WP-001, WP-019 | integ | SEC-011 |

## 14. Data protection, retention and containers

| ID | Requirement | Level | WP | Verify | Source |
|---|---|---|---|---|---|
| SR-140 | `PRAGMA secure_delete=ON` on every connection. After redaction and retention, a WAL checkpoint runs and the old text or email is absent from the bytes of `db.sqlite3` and `-wal` | MUST | WP-002, WP-013, WP-014 | integ (byte search) | ADR-012, ADR-013 |
| SR-141 | Housekeeping purges: throttle rows > 24 h, expired sessions, staging > 24 h, submission-token hashes > 24 h, orphan photos | MUST | WP-014 | integ with a frozen clock | REQ-122, ADR-013 |
| SR-142 | Append-only triggers on `report_events`, `staff_account_events` and `report_internal_notes` (UPDATE raises; DELETE only through the report cascade) | SHOULD | WP-002 | integ | SEC-014 |
| SR-143 | Containers: non-root UID, `read_only: true`, tmpfs `/tmp` (size-limited, e.g. 64 MiB), `cap_drop: [ALL]`, `security_opt: [no-new-privileges:true]`, `mem_limit` (web 2 GiB, worker 512 MiB), `pids_limit` | MUST | WP-004 | `docker inspect` check in `make smoke` | SEC-015, SEC-002 |
| SR-144 | Ports: web on `127.0.0.1:8000`, Mailpit UI on `127.0.0.1:8025`, Mailpit SMTP **not** published. The LAN override file sets `STAFF_AREA_ENABLED=false` (`/staff/*` returns 404) and the runbook warns against untrusted Wi-Fi | MUST | WP-004, WP-001 | compose review; integ for the flag | SEC-007 |
| SR-145 | `/healthz` and `/readyz` reveal nothing beyond the documented JSON | MUST | WP-001 | integ | |

## 15. Dependencies and supply chain

| ID | Requirement | Level | WP | Verify | Source |
|---|---|---|---|---|---|
| SR-150 | `uv.lock` pins every package with hashes. The image installs with `uv sync --frozen` | MUST | WP-001, WP-004 | CI | supply chain |
| SR-151 | `pip-audit` (against `uv.lock` or the installed environment) runs in CI and fails on **any** known vulnerability. Any ignore needs a `SEC-###` entry with a justification and an expiry date. It runs again before step 9 | MUST | WP-004 | CI log; step 9 report | R5 |
| SR-152 | Minimum versions at build time: **Django latest 5.2.x** (at least 5.2.14, released 2026-05-05; verify for newer), **Pillow latest release** (2026 advisories fixed up to 13.0.0 per third-party trackers; verify on the Pillow advisories page), **gunicorn >= 23.0.0**, argon2-cffi latest | MUST | WP-001 | `pip-audit` clean | TM-001 section 10 |
| SR-153 | Licence check: a stdlib script (`importlib.metadata`, no new dependency) lists every installed distribution's licence into `THIRD_PARTY.md` and fails on GPL or AGPL. Leaflet and axe-core are vendored with their licence files and a recorded SHA-256 | MUST | WP-004, WP-001 | CI | REQ-151 |
| SR-154 | The CI secret scan uses the MIT-licensed `gitleaks` binary (the `gitleaks-action` wrapper has separate licence terms for organisation accounts). Actions are pinned by commit SHA; `permissions: contents: read` | MUST | WP-004 | CI | SEC-015 |
| SR-155 | `ruff check --select S` passes. Each `noqa: S...` carries a reason and is reviewed by the security-engineer | MUST | all | CI | ADR-015 |
| SR-156 | Base images and the Mailpit image are pinned by tag (a digest before any real use); no `latest` | MUST | WP-004 | compose review | ADR-004 |

## 16. Proposed acceptance criteria (for the business-analyst)

| Story | Proposed change | Finding |
|---|---|---|
| STORY-019 AC3 (replace) | "Given 5 failed sign-ins for one email from one network within 15 minutes, when a sixth attempt is made from that network, even with the correct password, then it is refused for 15 minutes with 'Too many attempts. Try again later.'" [pending R6] | SEC-004 |
| STORY-019 AC8 (new) | "Given an email that has no account, when 6 sign-ins fail within 15 minutes, then the messages and refusals are exactly the same as for an existing account." | SEC-003 |
| STORY-019 AC9 (new) | "Given an account locked from one network, when its owner signs in with the correct password from a different network, then sign-in succeeds." (verified at unit level; locally all clients share one network) | SEC-004 |
| STORY-008 AC7 (new) | "Given an upload larger than the total limit, when it is sent, then it is refused with the 'upload is too large' page before it is stored, and my draft is kept." | SEC-001 |
| STORY-008 AC8 (new) | "Given many photo uploads from one connection within an hour, when the limit is reached, then further photos are refused with a message and the draft is kept." (new key `details.photos.limit` for UX) | SEC-002 |
| STORY-018 (add) | The privacy notice states that map images are loaded from OpenStreetMap, which receives the visitor's network address and the map area viewed | SEC-012 |
| STORY-033 (add) | "Given the emergency text, when an administrator saves a line 1 that does not contain '911', then it is refused." The `tel:911` link cannot be edited | SEC-011 |
| STORY-035 (add) | "Given a fresh install, when it starts, then the demo staff passwords are generated for that install and shown only by `make credentials`; no fixed demo password exists in the repository or documentation." [pending creds] | SEC-008 |
| STORY-038 AC1 (change) | Replace "reference" with the public report id | SEC-016 |

## 17. Security test checklist (for the qa-tester, step 6)

- [ ] Headers on a public page, staff page, 404, 500, JSON and photo responses (SR-030 to SR-036); zero CSP violations in the console on every page (Playwright).
- [ ] POST without a CSRF token on every POST route returns 403 (SR-040).
- [ ] Upload abuse: a declared 33 MiB body gets 413 and nothing is stored; a chunked POST gets 411; an 11 MiB file is skipped with a message; 11 files get 400; 31 photo files in an hour get 429 (SR-090 to SR-093, SR-080).
- [ ] Crafted images: decompression bomb, polyglot, renamed PDF, truncated JPEG, animated WebP, MPO (SR-100 to SR-102).
- [ ] Metadata: download each served full image and thumbnail and inspect them with a metadata viewer; no GPS, EXIF, XMP, IPTC or ICC data (SR-104).
- [ ] Photo visibility: for each photo state, the public URL gives an identical 404; hiding a published photo removes it on the next request (SR-110).
- [ ] Traversal: `remove_photo` and `/report/photos/` with `../` payloads and another session's token (SR-096).
- [ ] Sign-in: identical behaviour for real and unknown emails over 6 attempts; locked even with the right password; the idle 30 min and absolute 12 h limits; extend cannot pass 12 h; open-redirect payloads (SR-061 to SR-065, SR-053).
- [ ] Authorisation: the resolver-based deny test is green; a moderator gets 403 on every admin route; photo decision with a foreign `photo_id` gets 404 (SR-070 to SR-072).
- [ ] Stored XSS payloads in every free-text field, on public pages, staff pages and map popups (SR-133).
- [ ] Privacy markers absent from every public response and from the captured logs (SR-112, SR-125).
- [ ] Demo credentials: a fresh clone starts with one command; the passwords are not in the repo, docs or `docker compose logs` (SR-020 to SR-022).
- [ ] `pip-audit` clean and the secret scan clean on the release candidate (SR-151, SR-154).
- [ ] Rate-limit note: in Docker, every client shares one key (SEC-005). Raise the limits through env for load and e2e runs (SR-083).
