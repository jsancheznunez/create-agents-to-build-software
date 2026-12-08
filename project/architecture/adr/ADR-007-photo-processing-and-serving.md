---
id: ADR-007
title: Photo processing (Pillow re-encode), storage and permission-checked serving
status: PROPOSED
owner: software-architect
updated: 2026-12-08
links: [ARCH-001, DATA-001, TM-001, SECREQ-001, SEC-001, SEC-002, SEC-006, ADR-006, ADR-008, ADR-013, STORY-008, STORY-016, STORY-022, REQ-114, REQ-124, REQ-132, BR-01]
---
# ADR-007: Photo processing (Pillow re-encode), storage and permission-checked serving

Approval type: **M3** (Pillow, a new major library) and **M4** (photos are personal data). PROPOSED until the CEO approves the design.

## Context

- 0-3 photos per report, JPEG/PNG/WebP by content, at most 10 MB each (REQ-114, STORY-008 AC1-AC3).
- No EXIF, GPS, XMP or IPTC metadata in anything stored or served (REQ-124, STORY-008 AC4).
- No photo is public until a moderator approves that photo, and hidden photos are never served publicly (BR-01, STORY-008 AC5, STORY-022 AC2-AC3).
- Uploads are never executed or served from a location that could run code (REQ-114).
- Untrusted image decoding is an attack surface (decompression bombs, decoder CVEs).

## Options considered

| Option | Pros | Cons |
|---|---|---|
| A Pillow: decode, apply orientation, re-encode to a new JPEG without copying any metadata; original bytes never written to disk | Metadata cannot survive (nothing is copied). Normalised format and size. Pure Python dependency already needed for demo photos | CPU cost per upload. Pillow decoders are an attack surface |
| B Strip metadata in place (exiftool or piexif), keep the original encoding | Faster, original quality | Easy to miss a metadata block (XMP in PNG chunks, WebP RIFF chunks). exiftool is a Perl binary |
| C Store originals, strip when serving | Keeps originals | Originals with GPS stay on disk: breaks REQ-124 |

## Decision

We will use **option A**, in `photos/processing.py` (WP-005).

| Step | Rule |
|---|---|
Revised 2026-12-08 for TM-001 SEC-001 (High) and SEC-002. The earlier "Size" row named `DATA_UPLOAD_MAX_MEMORY_SIZE` and `FILE_UPLOAD_MAX_MEMORY_SIZE` as the body cap. That was wrong: the first excludes file data and the second is only the spill-to-disk threshold, and gunicorn has no body limit.

**Request size limits: three layers, all before any decoding (SEC-001, SR-090 to SR-092):**

| Layer | Where | Rule |
|---|---|---|
| 1 Web server / WSGI edge | `core.middleware.BodySizeLimitMiddleware`, **first** in `MIDDLEWARE` (Django does not read the body before a view or middleware touches it). Gunicorn keeps its header limits (`--limit-request-line 4094`, `--limit-request-fields 100`, `--limit-request-field_size 8190`) | POST with `Content-Length` over the route cap (`BODY_CAP_DETAILS` = 32 MiB on `/report/details`, `BODY_CAP_DEFAULT` = 1 MiB elsewhere) gets **413** (`err.413` shell page, draft kept) **without reading the body**. POST without `Content-Length` (chunked) gets **411**. Logged as `request_too_large` (route name only). If a reverse proxy is ever added, it sets the same cap (`client_max_body_size 32m`) |
| 2 Upload handler | `FILE_UPLOAD_HANDLERS = ["incident_reporting.photos.upload.CappedUploadHandler", "django.core.files.uploadhandler.MemoryFileUploadHandler"]`; `FILE_UPLOAD_MAX_MEMORY_SIZE = 32 MiB` | The capped handler counts bytes as they stream: past 32 MiB in total it raises `StopUpload(connection_reset=True)`; a single file past `PHOTO_MAX_BYTES` (10 MiB) is skipped (`SkipFile`) and reported as `details.photos.size` with its file name, while the other fields and files are kept. **No upload byte is written to disk** (no `TemporaryFileUploadHandler`); the original bytes, with their EXIF, live only in memory |
| 3 Django parsing limits | settings | `DATA_UPLOAD_MAX_NUMBER_FILES = 10` (11 files gives 400), `DATA_UPLOAD_MAX_NUMBER_FIELDS = 200`, `DATA_UPLOAD_MAX_MEMORY_SIZE = 1 MiB` (non-file fields). The container's `/tmp` is a size-limited tmpfs (64 MiB) as a backstop (WP-004) |

**Resource limits around decoding (SEC-002, SR-080, SR-093 to SR-095, SR-101, SR-102):**

| Control | Rule |
|---|---|
| Upload throttle | `UPLOAD` scope: `UPLOAD_LIMIT_PER_HOUR` (30) files per network per hour, counted in the view **before** any decode (amount = number of files received). Over the limit: 429 on step 3 with `details.photos.limit` (**NEW**), draft and staged photos kept |
| Per-draft cap | At most 3 staged photos (staged plus new); the 4th file gets `details.photos.max` |
| Concurrency | Decode and encode run inside a process-wide `threading.BoundedSemaphore(PHOTO_CONCURRENCY=2)`; a third concurrent upload waits |
| Pixel check | `width * height <= PHOTO_MAX_PIXELS` (50,000,000) checked right after `Image.open()` (header only), **before** `load()`. `Image.MAX_IMAGE_PIXELS` is also set to the same value so Pillow raises its own error above it. No reliance on a process-global `warnings` filter. `ImageFile.LOAD_TRUNCATED_IMAGES` stays `False` |
| Reduced decode | JPEG uses `img.draft("RGB", (2560, 2560))`. Multi-frame images (animated WebP, MPO) use frame 0 only |
| Staging quota | When `media/staging` holds more than `STAGING_MAX_BYTES` (1 GiB), new photos are refused with 503 and a retry message; the draft is kept |
| Memory ceiling | Compose `mem_limit`: web 2 GiB, worker 512 MiB; `pids_limit` (WP-004, SR-143) |

**Pipeline (unchanged in intent, tightened per SR-100 to SR-106):**

| Step | Rule |
|---|---|
| Type | `Image.open(fp, formats=["JPEG", "PNG", "WEBP"])`, then `verify()` on one handle and decode on a fresh handle. The browser's file name and content type are ignored |
| Orientation | `ImageOps.exif_transpose()` before the metadata is dropped |
| Normalise | RGB (alpha flattened on white). Long edge at most 2560 px; thumbnail 400 px |
| Encode | `save(format="JPEG", quality=85, optimize=True)` with **no** `exif`, `icc_profile`, `xmp`, `comment` or `pnginfo` arguments. Tests check `getexif()` is empty, `info` has no `exif`, `xmp`, `icc_profile`, `photoshop`, `comment`, and a byte search finds none of `Exif\0\0`, `http://ns.adobe.com/xap/`, `Photoshop 3.0`, `ICC_PROFILE` or the sample's marker strings, in the full image and the thumbnail |
| Store | Names `uuid4().hex` (32 lower-case hex): staging `/data/media/staging/<hex>.jpg` (+ `_t.jpg`); final `/data/media/photos/<2-char prefix>/<hex>.jpg` (+ `_t.jpg`); mode 0640, owned by the app user. Paths are built only from validated hex, and `photos.storage` asserts `path.resolve().is_relative_to(root.resolve())` (SEC-006). No `MEDIA_URL` route. Files move from staging to final in the submit transaction's on-commit hook |
| Serve | Only through Django views with `FileResponse`, `Content-Type: image/jpeg`, `nosniff`, `Content-Disposition: inline`, `Cross-Origin-Resource-Policy: same-origin`. Public: only if `decision = APPROVED`, the report is published and `anonymised_at IS NULL`; the check runs **before** any conditional-GET (304) handling; the 404 is identical for "unknown" and "not allowed" (SR-110). Staff: `@staff_required`. Draft thumbnails: only for a validated token in the session's draft |
| Delete | `photos.services.delete_for_report()` removes rows and files (ADR-013). Hidden photos are kept until retention |
| Where | In the `web` request (synchronous), within the semaphore. 3 x 10 MB takes about 1-3 s, within the 120 s gunicorn timeout. Upload progress by JS (REQ-132) |

## Consequences

- Positive: metadata removal is guaranteed by construction and is easy to test with a GPS-tagged sample.
- Positive: random names, no static route and per-request checks make URL guessing and path traversal ineffective.
- Negative: re-encoding loses some quality and all colour profiles. Acceptable for issue photos.
- Positive: one anonymous POST can no longer fill the disk or memory: the body is refused before it is read, nothing is spooled to disk, decodes are bounded in number and size, and uploads are throttled (SEC-001 closed in design; SEC-002 reduced to Low locally).
- Negative: Pillow CVEs (risk R5). Mitigation: latest Pillow pinned, `pip-audit` clean in CI and before step 9, three formats only, pixel cap. Processing stays in `web` for the prototype (TM-001 T4); a sandboxed subprocess with rlimits is to be revisited before any real use.
- Negative: in Docker every client shares one network key (SEC-005), so the 30 files/h limit is global on the laptop; QA and perf runs raise it through env (SR-083).
- Follow-up: WP-001 (body-size middleware, parsing settings), WP-003 (`UPLOAD` scope), WP-004 (tmpfs size, `mem_limit`), WP-005 (handler, pipeline, semaphore, quota, serving), WP-007 (photo input, upload throttle, per-draft cap, token checks), WP-012 (decisions), WP-015 (demo photos through `process_image_bytes`).
