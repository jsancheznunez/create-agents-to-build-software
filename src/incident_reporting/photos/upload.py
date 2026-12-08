"""Upload handler: caps a request while it streams, in memory only (SR-091).

It runs before Django's memory handler. Past ``UPLOAD_TOTAL_CAP`` in total the upload stops; one
file over ``PHOTO_MAX_BYTES`` is skipped and its name reported while the other fields and files
are kept. Nothing is ever written to disk (no temporary-file handler is configured).
"""

from __future__ import annotations

from typing import Any

from django.core.files.uploadedfile import UploadedFile
from django.core.files.uploadhandler import FileUploadHandler, SkipFile, StopUpload
from django.http import HttpRequest

from incident_reporting.core.limits import UPLOAD_TOTAL_CAP
from incident_reporting.reports.domain.rules import PHOTO_MAX_BYTES

SKIPPED_ATTRIBUTE = "upload_skipped"
STOPPED_ATTRIBUTE = "upload_stopped"
MAX_NAME_CHARS = 100


def skipped_uploads(request: HttpRequest) -> list[str]:
    """Names of the files the handler skipped for being over the per-file cap."""
    names: list[str] = getattr(request, SKIPPED_ATTRIBUTE, [])
    return names


def upload_was_stopped(request: HttpRequest) -> bool:
    """True when the stream passed the total cap and the handler stopped it."""
    return bool(getattr(request, STOPPED_ATTRIBUTE, False))


class CappedUploadHandler(FileUploadHandler):
    """Count bytes as they stream and pass every chunk on to the memory handler unchanged."""

    def __init__(self, request: HttpRequest | None = None) -> None:
        super().__init__(request)
        self._total = 0
        self._file_bytes = 0
        if request is not None:
            setattr(request, SKIPPED_ATTRIBUTE, [])
            setattr(request, STOPPED_ATTRIBUTE, False)

    def new_file(
        self,
        field_name: str,
        file_name: str,
        content_type: str,
        content_length: int | None,
        charset: str | None = None,
        content_type_extra: dict[str, bytes] | None = None,
    ) -> None:
        super().new_file(
            field_name, file_name, content_type, content_length, charset, content_type_extra
        )
        self._file_bytes = 0

    def receive_data_chunk(self, raw_data: bytes, start: int) -> bytes | None:
        self._total += len(raw_data)
        self._file_bytes += len(raw_data)
        if self._total > UPLOAD_TOTAL_CAP:
            if self.request is not None:
                setattr(self.request, STOPPED_ATTRIBUTE, True)
            raise StopUpload(connection_reset=True)
        if self._file_bytes > PHOTO_MAX_BYTES:
            if self.request is not None:
                getattr(self.request, SKIPPED_ATTRIBUTE).append(self._name())
            raise SkipFile
        return raw_data

    def file_complete(self, file_size: int) -> UploadedFile[Any] | None:
        return None

    def _name(self) -> str:
        return (self.file_name or "photo")[:MAX_NAME_CHARS]
