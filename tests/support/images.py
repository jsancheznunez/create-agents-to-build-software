"""Generated image samples for the photo tests (no binary fixtures in the repository).

Every sample that carries metadata carries the same marker strings, so one byte search proves that
nothing survived the pipeline (SR-104).
"""

from __future__ import annotations

import io
import struct
import zlib

from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image, PngImagePlugin

MARKER_MAKE = "MarkerMakeAcme"
MARKER_MODEL = "MarkerCam9000"
MARKER_XMP = "MarkerXmpValue"
MARKER_IPTC = "MarkerIptcCaption"
MARKER_ICC = "MarkerIccProfile"
MARKER_COMMENT = "MarkerCommentText"
MARKER_TEXT = "MarkerPngText"
MARKERS = (
    MARKER_MAKE,
    MARKER_MODEL,
    MARKER_XMP,
    MARKER_IPTC,
    MARKER_ICC,
    MARKER_COMMENT,
    MARKER_TEXT,
)
# Block signatures that must not appear in any output (SR-104).
FORBIDDEN_SIGNATURES = (
    b"Exif\x00\x00",
    b"http://ns.adobe.com/xap/",
    b"Photoshop 3.0",
    b"ICC_PROFILE",
    b"eXIf",
    b"iTXt",
    b"tEXt",
    b"XMP ",
    b"EXIF",
)
RED = (200, 30, 30)
BLUE = (30, 30, 200)


def metadata_found(data: bytes) -> list[str]:
    """Every marker string and block signature present in ``data`` (empty means clean)."""
    found = [marker for marker in MARKERS if marker.encode() in data]
    found += [
        signature.decode("latin-1") for signature in FORBIDDEN_SIGNATURES if signature in data
    ]
    return found


def exif_bytes(orientation: int = 1) -> bytes:
    """EXIF with camera make and model, an orientation and a GPS position."""
    exif = Image.Exif()
    exif[0x010F] = MARKER_MAKE
    exif[0x0110] = MARKER_MODEL
    exif[0x0112] = orientation
    gps = exif.get_ifd(0x8825)
    gps[1] = "N"
    gps[2] = (25.0, 45.0, 40.5)
    gps[3] = "W"
    gps[4] = (80.0, 11.0, 30.25)
    return exif.tobytes()


def _segment(marker: int, payload: bytes) -> bytes:
    return bytes([0xFF, marker]) + struct.pack(">H", len(payload) + 2) + payload


def jpeg_bytes(
    size: tuple[int, int] = (64, 48), *, metadata: bool = True, orientation: int = 1
) -> bytes:
    """A JPEG. With ``metadata``: EXIF with GPS, ICC profile, XMP, IPTC and a COM comment."""
    image = Image.new("RGB", size, RED)
    buffer = io.BytesIO()
    if not metadata:
        image.save(buffer, format="JPEG")
        return buffer.getvalue()
    image.save(
        buffer,
        format="JPEG",
        exif=exif_bytes(orientation),
        icc_profile=b"ICC_PROFILE fake " + MARKER_ICC.encode(),
    )
    data = buffer.getvalue()
    xmp = b"http://ns.adobe.com/xap/1.0/\x00<x:xmpmeta>" + MARKER_XMP.encode() + b"</x:xmpmeta>"
    iptc = b"Photoshop 3.0\x008BIM\x04\x04" + MARKER_IPTC.encode()
    extra = _segment(0xE1, xmp) + _segment(0xED, iptc) + _segment(0xFE, MARKER_COMMENT.encode())
    return data[:2] + extra + data[2:]


def png_bytes(size: tuple[int, int] = (64, 48), *, metadata: bool = True) -> bytes:
    """A PNG. With ``metadata``: an eXIf chunk, an iTXt XMP packet and a tEXt comment."""
    image = Image.new("RGB", size, RED)
    buffer = io.BytesIO()
    if not metadata:
        image.save(buffer, format="PNG")
        return buffer.getvalue()
    info = PngImagePlugin.PngInfo()
    info.add_text("Comment", MARKER_TEXT)
    info.add_itxt("XML:com.adobe.xmp", f"<x:xmpmeta>{MARKER_XMP}</x:xmpmeta>")
    image.save(buffer, format="PNG", exif=exif_bytes(), pnginfo=info)
    return buffer.getvalue()


def png_with_alpha_bytes() -> bytes:
    """A fully transparent PNG: flattened on white it must come out white."""
    buffer = io.BytesIO()
    Image.new("RGBA", (32, 32), (255, 0, 0, 0)).save(buffer, format="PNG")
    return buffer.getvalue()


def webp_bytes(size: tuple[int, int] = (64, 48), *, metadata: bool = True) -> bytes:
    """A WebP. With ``metadata``: EXIF and XMP chunks."""
    image = Image.new("RGB", size, RED)
    buffer = io.BytesIO()
    if metadata:
        xmp = f"<x:xmpmeta>{MARKER_XMP}</x:xmpmeta>".encode()
        image.save(buffer, format="WEBP", exif=exif_bytes(), xmp=xmp)
    else:
        image.save(buffer, format="WEBP")
    return buffer.getvalue()


def animated_webp_bytes() -> bytes:
    """Two frames: frame 0 is red, frame 1 is blue."""
    buffer = io.BytesIO()
    first = Image.new("RGB", (40, 30), RED)
    first.save(
        buffer,
        format="WEBP",
        save_all=True,
        append_images=[Image.new("RGB", (40, 30), BLUE)],
        duration=100,
    )
    return buffer.getvalue()


def mpo_bytes() -> bytes:
    """A multi-picture JPEG as phones produce: two frames, the first one is the photo."""
    buffer = io.BytesIO()
    Image.new("RGB", (40, 30), RED).save(
        buffer, format="MPO", save_all=True, append_images=[Image.new("RGB", (40, 30), BLUE)]
    )
    return buffer.getvalue()


def truncated_jpeg_bytes() -> bytes:
    """A real JPEG cut in half: the header is fine, the pixel data is not."""
    noisy = Image.effect_noise((200, 200), 80).convert("RGB")
    buffer = io.BytesIO()
    noisy.save(buffer, format="JPEG")
    data = buffer.getvalue()
    return data[: len(data) // 2]


def bomb_png_bytes(width: int, height: int) -> bytes:
    """A tiny PNG whose header claims ``width`` x ``height`` pixels (a decompression bomb)."""

    def chunk(kind: bytes, payload: bytes) -> bytes:
        body = kind + payload
        return struct.pack(">I", len(payload)) + body + struct.pack(">I", zlib.crc32(body))

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(b"\x00" * 64))
        + chunk(b"IEND", b"")
    )


def not_an_image_samples() -> dict[str, bytes]:
    """Files that must be refused by content, whatever their name says."""

    def save(fmt: str) -> bytes:
        buffer = io.BytesIO()
        Image.new("RGB", (16, 16), RED).save(buffer, format=fmt)
        return buffer.getvalue()

    return {
        "pdf": b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\ntrailer\n<< /Root 1 0 R >>\n",
        "svg": b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
        "gif": save("GIF"),
        "bmp": save("BMP"),
        "tiff": save("TIFF"),
        "html_polyglot": b"\xff\xd8\xff\xe0<html><script>alert(1)</script></html>",
        "empty": b"",
        "text": b"just some text",
    }


def upload(
    data: bytes, name: str = "photo.jpg", content_type: str = "image/jpeg"
) -> SimpleUploadedFile:
    return SimpleUploadedFile(name, data, content_type=content_type)
