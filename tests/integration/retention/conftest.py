"""Fixtures for the retention tests: a private media directory and stored photos with real files."""

from __future__ import annotations

from collections.abc import Callable
from datetime import timedelta
from pathlib import Path

import pytest

from incident_reporting.photos import services, storage
from incident_reporting.photos.models import Photo, PhotoDecision
from incident_reporting.reports.models import Report
from incident_reporting.reports.services.retention import cutoff_for
from tests.factories import NOW
from tests.support import images

CaptureCallbacks = Callable[..., object]
MONTHS = 12
CUTOFF = cutoff_for(NOW, MONTHS)
OLD = CUTOFF - timedelta(days=1)  # one day past the retention period
YOUNG = CUTOFF + timedelta(days=1)  # one day inside it


@pytest.fixture(autouse=True)
def media_dir(tmp_path: Path, settings: object) -> Path:
    """Every retention test gets its own empty media directory."""
    settings.MEDIA_ROOT = tmp_path  # type: ignore[attr-defined]
    return tmp_path


@pytest.fixture
def store_photo(
    django_capture_on_commit_callbacks: CaptureCallbacks,
) -> Callable[..., tuple[Photo, list[Path]]]:
    """Attach a real processed photo to ``report`` and return it with its two files."""

    def make(
        report: Report, decision: PhotoDecision = PhotoDecision.APPROVED
    ) -> tuple[Photo, list[Path]]:
        staged = services.process_image_bytes(images.jpeg_bytes(), "original-name.jpg")
        with django_capture_on_commit_callbacks(execute=True):
            services.attach_staged(report.pk, [staged])
        photo = Photo.objects.filter(report=report).order_by("-position").first()
        assert photo is not None
        Photo.objects.filter(pk=photo.pk).update(decision=decision)
        files = [storage.path_for_key(photo.storage_key), storage.path_for_key(photo.thumb_key)]
        assert all(path.is_file() for path in files)
        return photo, files

    return make
