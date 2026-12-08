"""Fixtures for the photo tests: a private media directory and stored photos with real files."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest

from incident_reporting.photos import services
from incident_reporting.photos.models import Photo, PhotoDecision
from incident_reporting.reports.models import Report
from tests.support import images

CaptureCallbacks = Callable[..., object]


@pytest.fixture(autouse=True)
def media_dir(tmp_path: Path, settings: object) -> Path:
    """Every photo test gets its own empty media directory."""
    settings.MEDIA_ROOT = tmp_path  # type: ignore[attr-defined]
    return tmp_path


@pytest.fixture
def store_photo(django_capture_on_commit_callbacks: CaptureCallbacks) -> Callable[..., Photo]:
    """Stage a generated JPEG, attach it to ``report`` and run the on-commit move."""

    def make(
        report: Report, decision: PhotoDecision = PhotoDecision.PENDING, data: bytes | None = None
    ) -> Photo:
        staged = services.process_image_bytes(data or images.jpeg_bytes(), "original-name.jpg")
        with django_capture_on_commit_callbacks(execute=True):
            services.attach_staged(report.pk, [staged])
        photo = Photo.objects.filter(report=report).order_by("-position").first()
        assert photo is not None
        Photo.objects.filter(pk=photo.pk).update(decision=decision)
        photo.refresh_from_db()
        return photo

    return make
