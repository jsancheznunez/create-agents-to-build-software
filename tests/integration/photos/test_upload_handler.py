"""The capped upload handler, driven by Django's real multipart parser (SR-091, SR-092)."""

from __future__ import annotations

import io
import tempfile
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.http import HttpRequest
from django.http.multipartparser import MultiPartParser
from django.test import RequestFactory
from django.test.client import encode_multipart

from incident_reporting.core import limits
from incident_reporting.photos import upload
from incident_reporting.photos.upload import (
    CappedUploadHandler,
    skipped_uploads,
    upload_was_stopped,
)
from incident_reporting.reports.domain.rules import PHOTO_MAX_BYTES
from tests.support import images

BOUNDARY = "testboundary"


def parse(fields: dict[str, object]) -> tuple[HttpRequest, object, object]:
    """Run ``fields`` through MultiPartParser with the real handler chain from the settings."""
    body = encode_multipart(BOUNDARY, fields)
    request = RequestFactory().post("/report/details", data=b"", content_type="text/plain")
    handlers = [CappedUploadHandler(request), *_memory_handler(request)]
    parser = MultiPartParser(
        {
            "CONTENT_TYPE": f"multipart/form-data; boundary={BOUNDARY}",
            "CONTENT_LENGTH": str(len(body)),
        },
        io.BytesIO(body.encode("latin-1") if isinstance(body, str) else body),
        handlers,
        "utf-8",
    )
    post, files = parser.parse()
    return request, post, files


def _memory_handler(request: HttpRequest) -> list[object]:
    from django.core.files.uploadhandler import MemoryFileUploadHandler

    return [MemoryFileUploadHandler(request)]


def test_sr091_the_handler_chain_has_no_temporary_file_handler(settings: object) -> None:
    assert settings.FILE_UPLOAD_HANDLERS == [  # type: ignore[attr-defined]
        "incident_reporting.photos.upload.CappedUploadHandler",
        "django.core.files.uploadhandler.MemoryFileUploadHandler",
    ]
    assert settings.FILE_UPLOAD_MAX_MEMORY_SIZE == limits.UPLOAD_TOTAL_CAP  # type: ignore[attr-defined]


def test_sr091_a_file_over_10_mib_is_skipped_and_named_while_the_rest_is_kept() -> None:
    small = SimpleUploadedFile("small.jpg", images.jpeg_bytes(), content_type="image/jpeg")
    big = SimpleUploadedFile("big one.jpg", b"x" * (PHOTO_MAX_BYTES + 1), "image/jpeg")
    request, post, files = parse({"description": "a pothole", "photos": [big, small]})
    assert skipped_uploads(request) == ["big one.jpg"]
    assert upload_was_stopped(request) is False
    assert post["description"] == "a pothole"  # type: ignore[index]
    kept = files.getlist("photos")  # type: ignore[attr-defined]
    assert [file.name for file in kept] == ["small.jpg"]
    assert kept[0].read() == images.jpeg_bytes()


def test_sr091_a_file_of_exactly_10_mib_is_accepted_by_the_handler() -> None:
    exact = SimpleUploadedFile("exact.jpg", b"x" * PHOTO_MAX_BYTES, "image/jpeg")
    request, _post, files = parse({"photos": exact})
    assert skipped_uploads(request) == []
    assert files["photos"].size == PHOTO_MAX_BYTES  # type: ignore[index]


def test_sr091_past_32_mib_in_total_the_stream_is_stopped(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(upload, "UPLOAD_TOTAL_CAP", 3 * 1024 * 1024)
    monkeypatch.setattr(upload, "PHOTO_MAX_BYTES", 2 * 1024 * 1024)
    chunks = {
        f"photos{n}": SimpleUploadedFile(f"f{n}.jpg", b"y" * (1024 * 1024 + 512 * 1024))
        for n in range(3)
    }
    request, _post, files = parse(chunks)
    assert upload_was_stopped(request) is True
    assert len(files) < 3  # type: ignore[arg-type]


def test_sr091_no_temporary_file_is_created_while_a_big_upload_is_parsed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def forbidden(*args: object, **kwargs: object) -> None:
        raise AssertionError("an upload byte was written to a temporary file")

    monkeypatch.setattr(tempfile, "NamedTemporaryFile", forbidden)
    monkeypatch.setattr(tempfile, "TemporaryFile", forbidden)
    before = set(Path(tempfile.gettempdir()).iterdir())
    big = SimpleUploadedFile("big.jpg", b"x" * (PHOTO_MAX_BYTES + 1), "image/jpeg")
    request, _post, _files = parse({"photos": big})
    assert skipped_uploads(request) == ["big.jpg"]
    assert set(Path(tempfile.gettempdir()).iterdir()) == before
