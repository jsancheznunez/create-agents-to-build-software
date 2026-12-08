"""Image pipeline: untrusted bytes in, two clean JPEGs out (ADR-007, SR-100 to SR-104).

The result is always a *new* JPEG (full size and thumbnail) written without ``exif``,
``icc_profile``, ``xmp``, ``comment`` or ``pnginfo``, so no metadata can survive by construction.
Decoding runs inside a process-wide semaphore, and the pixel count is checked from the header
before any pixel is decoded.
"""

from __future__ import annotations

import io
import threading
from dataclasses import dataclass

from django.conf import settings
from PIL import Image, ImageFile, ImageOps

from incident_reporting.photos.errors import PhotoTypeNotAllowed

ALLOWED_FORMATS = ["JPEG", "PNG", "WEBP"]
# Pillow reports phone photos with several frames as "MPO": a JPEG variant, frame 0 is the photo.
ACCEPTED_OPENED_FORMATS = frozenset({"JPEG", "MPO", "PNG", "WEBP"})
FULL_MAX_EDGE = 2560
THUMB_MAX_EDGE = 400
JPEG_QUALITY = 85
WHITE = (255, 255, 255)

# Pillow raises its own error above twice this value; our check below is the first line.
Image.MAX_IMAGE_PIXELS = settings.PHOTO_MAX_PIXELS
ImageFile.LOAD_TRUNCATED_IMAGES = False

_semaphore = threading.BoundedSemaphore(settings.PHOTO_CONCURRENCY)


@dataclass(frozen=True, slots=True)
class ProcessedImage:
    """The clean result: full-size JPEG, thumbnail JPEG and the full-size dimensions."""

    full: bytes
    thumb: bytes
    width: int
    height: int


def _open(data: bytes) -> Image.Image:
    """Open from the header only and refuse an oversized picture before it is decoded."""
    image = Image.open(io.BytesIO(data), formats=ALLOWED_FORMATS)
    if image.format not in ACCEPTED_OPENED_FORMATS:
        raise ValueError("format not allowed")
    width, height = image.size
    if width < 1 or height < 1 or width * height > settings.PHOTO_MAX_PIXELS:
        raise ValueError("too many pixels")
    return image


def _flatten(image: Image.Image) -> Image.Image:
    """RGB with any transparency flattened on white."""
    has_alpha = image.mode in {"RGBA", "LA", "PA"} or (
        image.mode == "P" and "transparency" in image.info
    )
    if not has_alpha:
        return image.convert("RGB")
    rgba = image.convert("RGBA")
    canvas = Image.new("RGB", rgba.size, WHITE)
    canvas.paste(rgba, mask=rgba.getchannel("A"))
    return canvas


def _encode(image: Image.Image) -> bytes:
    """Encode as JPEG with no metadata arguments at all."""
    image.info = {}
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=JPEG_QUALITY, optimize=True)
    return buffer.getvalue()


def _render(data: bytes) -> ProcessedImage:
    """Verify on one handle, decode on a fresh one, normalise and encode."""
    _open(data).verify()
    image = _open(data)
    if image.format in {"JPEG", "MPO"}:
        image.draft("RGB", (FULL_MAX_EDGE, FULL_MAX_EDGE))  # reduced decode for big JPEGs
    image.seek(0)  # frame 0 only (animated WebP, MPO)
    image.load()
    upright = ImageOps.exif_transpose(image)
    flat = _flatten(upright)
    flat.thumbnail((FULL_MAX_EDGE, FULL_MAX_EDGE))
    thumb = flat.copy()
    thumb.thumbnail((THUMB_MAX_EDGE, THUMB_MAX_EDGE))
    return ProcessedImage(_encode(flat), _encode(thumb), flat.width, flat.height)


def process_bytes(data: bytes, file_name: str) -> ProcessedImage:
    """Turn uploaded bytes into clean JPEGs, or raise ``PhotoTypeNotAllowed`` naming the file."""
    with _semaphore:
        try:
            return _render(data)
        except Exception as error:  # decoders raise many error types on hostile input
            raise PhotoTypeNotAllowed(file_name) from error
