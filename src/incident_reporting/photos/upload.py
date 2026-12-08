"""Upload handler. STUB from WP-001: a plain pass-through. WP-005 adds the caps (SR-091).

The body-size middleware already refuses oversized requests before any handler runs.
"""

from __future__ import annotations

from typing import Any

from django.core.files.uploadedfile import UploadedFile
from django.core.files.uploadhandler import FileUploadHandler


class CappedUploadHandler(FileUploadHandler):
    """Pass chunks to the next handler unchanged (memory handler only, nothing on disk)."""

    def receive_data_chunk(self, raw_data: bytes, start: int) -> bytes | None:
        return raw_data

    def file_complete(self, file_size: int) -> UploadedFile[Any] | None:
        return None
