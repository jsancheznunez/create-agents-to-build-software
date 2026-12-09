"""The image pipeline: no metadata survives, hostile files are refused (SR-094, SR-100-104)."""

from __future__ import annotations

import io
import threading
import time

import pytest
from PIL import Image, ImageFile

from incident_reporting.photos import processing
from incident_reporting.photos.errors import PhotoTypeNotAllowed
from tests.support import images

CLEAN_INFO_KEYS = {"exif", "xmp", "icc_profile", "photoshop", "comment"}


def assert_clean(data: bytes) -> Image.Image:
    assert images.metadata_found(data) == []
    reopened = Image.open(io.BytesIO(data))
    assert reopened.format == "JPEG"
    assert dict(reopened.getexif()) == {}
    assert not CLEAN_INFO_KEYS & set(reopened.info)
    return reopened


@pytest.mark.parametrize(
    "make",
    [images.jpeg_bytes, images.png_bytes, images.webp_bytes, images.mpo_bytes],
    ids=["jpeg", "png", "webp", "mpo"],
)
def test_sr104_no_metadata_in_the_full_image_or_the_thumbnail(make: object) -> None:
    source = make()  # type: ignore[operator]
    if make is not images.mpo_bytes:
        assert images.metadata_found(source), "the sample must carry metadata to prove anything"
    result = processing.process_bytes(source, "sample")
    assert_clean(result.full)
    assert_clean(result.thumb)


def test_the_samples_really_carry_every_kind_of_metadata() -> None:
    jpeg = images.jpeg_bytes()
    for marker in (
        images.MARKER_MODEL,
        images.MARKER_XMP,
        images.MARKER_IPTC,
        images.MARKER_ICC,
        images.MARKER_COMMENT,
    ):
        assert marker.encode() in jpeg
    assert images.MARKER_TEXT.encode() in images.png_bytes()
    assert images.MARKER_XMP.encode() in images.webp_bytes()


def test_sr103_orientation_is_applied_before_the_metadata_is_dropped() -> None:
    result = processing.process_bytes(images.jpeg_bytes((40, 20), orientation=6), "tilted")
    assert (result.width, result.height) == (20, 40)
    assert_clean(result.full)


def test_sr103_a_transparent_png_is_flattened_on_white() -> None:
    result = processing.process_bytes(images.png_with_alpha_bytes(), "alpha")
    pixel = Image.open(io.BytesIO(result.full)).convert("RGB").getpixel((5, 5))
    assert isinstance(pixel, tuple)
    assert min(pixel) >= 250


def test_sr103_the_long_edge_is_capped_and_the_thumbnail_is_400() -> None:
    result = processing.process_bytes(images.jpeg_bytes((3000, 1000), metadata=False), "wide")
    assert (result.width, result.height) == (2560, 853)
    thumb = Image.open(io.BytesIO(result.thumb))
    assert max(thumb.size) == 400


@pytest.mark.parametrize("make", [images.animated_webp_bytes, images.mpo_bytes])
def test_sr102_multi_frame_images_give_one_still_from_frame_zero(make: object) -> None:
    result = processing.process_bytes(make(), "frames")  # type: ignore[operator]
    output = Image.open(io.BytesIO(result.full))
    assert getattr(output, "n_frames", 1) == 1
    red, _green, blue = output.convert("RGB").getpixel((5, 5))  # type: ignore[misc]
    assert red > blue  # frame 0 is the red one


@pytest.mark.parametrize("kind", sorted(images.not_an_image_samples()))
def test_sr100_files_that_are_not_jpeg_png_or_webp_are_refused_by_content(kind: str) -> None:
    data = images.not_an_image_samples()[kind]
    with pytest.raises(PhotoTypeNotAllowed) as caught:
        processing.process_bytes(data, "photo.jpg")  # the name and type claim a JPEG
    assert caught.value.file_name == "photo.jpg"


def test_sr101_a_truncated_jpeg_is_refused() -> None:
    assert ImageFile.LOAD_TRUNCATED_IMAGES is False
    with pytest.raises(PhotoTypeNotAllowed):
        processing.process_bytes(images.truncated_jpeg_bytes(), "cut.jpg")


@pytest.mark.filterwarnings("ignore::PIL.Image.DecompressionBombWarning")
@pytest.mark.parametrize("side", [8000, 20000], ids=["over-limit", "over-twice-the-limit"])
def test_sr101_a_decompression_bomb_is_refused_before_any_pixel_is_decoded(
    side: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    def forbidden(self: object, *args: object, **kwargs: object) -> None:
        raise AssertionError("load() was called on an oversized image")

    monkeypatch.setattr(ImageFile.ImageFile, "load", forbidden)
    started = time.monotonic()
    with pytest.raises(PhotoTypeNotAllowed):
        processing.process_bytes(images.bomb_png_bytes(side, side), "bomb.png")
    assert time.monotonic() - started < 2
    assert Image.MAX_IMAGE_PIXELS == 20_000_000  # SEC-021


def test_sr094_the_third_concurrent_decode_waits(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(processing, "_semaphore", threading.BoundedSemaphore(2))
    release = threading.Event()
    lock = threading.Lock()
    state = {"running": 0, "peak": 0}

    def slow_render(data: bytes) -> processing.ProcessedImage:
        with lock:
            state["running"] += 1
            state["peak"] = max(state["peak"], state["running"])
        release.wait(timeout=5)
        with lock:
            state["running"] -= 1
        return processing.ProcessedImage(b"f", b"t", 1, 1)

    monkeypatch.setattr(processing, "_render", slow_render)
    threads = [
        threading.Thread(target=processing.process_bytes, args=(b"x", "n")) for _ in range(3)
    ]
    for thread in threads:
        thread.start()
    time.sleep(0.4)
    with lock:
        assert state["running"] == 2  # the third one is waiting for the semaphore
    release.set()
    for thread in threads:
        thread.join(timeout=5)
    assert state["peak"] == 2


def test_the_output_is_a_new_jpeg_even_for_a_clean_valid_html_tail() -> None:
    source = images.jpeg_bytes(metadata=False) + b"<html><script>alert(1)</script></html>"
    result = processing.process_bytes(source, "tail.jpg")
    assert b"<script>" not in result.full
    assert_clean(result.full)
