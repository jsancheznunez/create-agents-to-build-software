---
id: ADR-007
title: Photo processing (Pillow re-encode), storage and permission-checked serving
status: PROPOSED
owner: software-architect
updated: 2026-12-08
links: [ARCH-001, DATA-001, ADR-006, ADR-013, STORY-008, STORY-016, STORY-022, REQ-114, REQ-124, REQ-132, BR-01]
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
| Size | Reject over `PHOTO_MAX_BYTES` (10 MiB) from the uploaded file size before decoding. Request body cap 32 MiB on `/report/details` (`DATA_UPLOAD_MAX_MEMORY_SIZE`, `FILE_UPLOAD_MAX_MEMORY_SIZE`), 1 MiB elsewhere |
| Type | `Image.open(fp, formats=["JPEG", "PNG", "WEBP"])`, then `img.verify()` on one handle and decode on a fresh handle. The browser's file name and content type are ignored |
| Bombs | `Image.MAX_IMAGE_PIXELS = 50_000_000`; `DecompressionBombWarning` is turned into an error. Animated images: first frame only |
| Orientation | `ImageOps.exif_transpose()` before the metadata is dropped, so photos stay upright |
| Normalise | Convert to RGB (alpha flattened on white). Long edge capped at 2560 px. Thumbnail 400 px long edge |
| Encode | `save(format="JPEG", quality=85, optimize=True)` with **no** `exif=`, `icc_profile=` or `xmp` arguments. Result checked in tests: `Image.open(out).getexif()` is empty and `info` has no `exif`, `xmp` or `icc_profile` |
| Store | Random names `uuid4().hex`: staging `/data/media/staging/<hex>.jpg` (+ `_t.jpg`); final `/data/media/photos/<2-char prefix>/<hex>.jpg` (+ `_t.jpg`). `MEDIA_ROOT` is **not** served as static and has no `MEDIA_URL` route. Files are moved from staging to final inside the submit transaction's on-commit hook |
| Serve | Only through Django views (`contracts.md` section 7) with `FileResponse`, `Content-Type: image/jpeg`, `X-Content-Type-Options: nosniff`, `Content-Disposition: inline`. Public: only if `decision = APPROVED` and the report is published and not anonymised, otherwise 404. Staff: `@staff_required`. Draft thumbnails: only to the session that owns the draft |
| Delete | `photos.services.delete_for_report()` removes files and rows (retention, ADR-013). Hidden photos are kept (a moderator can re-approve them) until retention |
| Where | Processing runs in the `web` request (synchronous). 3 x 10 MB takes about 1-3 s on a laptop, within the 120 s gunicorn timeout. Upload progress is shown by JS (REQ-132) |

## Consequences

- Positive: metadata removal is guaranteed by construction and is easy to test with a GPS-tagged sample.
- Positive: random names, no static route and per-request checks make URL guessing and path traversal ineffective.
- Negative: re-encoding loses some quality and all colour profiles. Acceptable for issue photos.
- Negative: Pillow CVEs (risk R5). Mitigation: pin, `pip-audit` in CI, three formats only, pixel cap. The security-engineer asked whether to process in the worker instead: not now (it would complicate "never lose input"), revisit before any real use.
- Follow-up: WP-005 (pipeline, serving), WP-007 (photo input in step 3), WP-012 (decisions), WP-015 (generated demo photos go through the same pipeline).
