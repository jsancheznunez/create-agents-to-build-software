"""Photo selectors (contract 9.4). Public reads return only APPROVED photos of public reports."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from incident_reporting.photos import storage
from incident_reporting.photos.models import Photo, PhotoDecision
from incident_reporting.reports.domain.enums import PUBLISHED


@dataclass(frozen=True, slots=True)
class PhotoView:
    id: int
    public_id: str
    position: int
    decision: PhotoDecision
    width: int
    height: int


def _view(photo: Photo) -> PhotoView:
    return PhotoView(
        id=photo.pk,
        public_id=photo.public_id,
        position=photo.position,
        decision=PhotoDecision(photo.decision),
        width=photo.width,
        height=photo.height,
    )


def public_photos(report_pk: int) -> list[PhotoView]:
    """APPROVED photos only. The caller has already checked that the report is public."""
    rows = Photo.objects.filter(report_id=report_pk, decision=PhotoDecision.APPROVED)
    return [_view(photo) for photo in rows.order_by("position")]


def staff_photos(report_id: int) -> list[PhotoView]:
    return [
        _view(photo) for photo in Photo.objects.filter(report_id=report_id).order_by("position")
    ]


def undecided_count(report_id: int) -> int:
    return Photo.objects.filter(report_id=report_id, decision=PhotoDecision.PENDING).count()


def photo_count(report_id: int) -> int:
    return Photo.objects.filter(report_id=report_id).count()


def _file(key: str | None) -> Path | None:
    if key is None:
        return None
    try:
        path = storage.path_for_key(key)
    except ValueError:
        return None
    return path if path.is_file() else None


def public_file(public_id: str, *, thumbnail: bool) -> Path | None:
    """The file of a public photo, only while it is APPROVED on a published, non-anonymised report.

    The rule lives in one query, so "unknown" and "not allowed" are the same answer (SR-110).
    """
    column = "thumb_key" if thumbnail else "storage_key"
    key = (
        Photo.objects.filter(
            public_id=public_id,
            decision=PhotoDecision.APPROVED,
            report__status__in=sorted(status.value for status in PUBLISHED),
            report__anonymised_at__isnull=True,
        )
        .values_list(column, flat=True)
        .first()
    )
    return _file(key)


def staff_file(photo_id: int, *, thumbnail: bool) -> Path | None:
    """The file of any photo, whatever its decision (moderators decide on what they see)."""
    column = "thumb_key" if thumbnail else "storage_key"
    key = Photo.objects.filter(pk=photo_id).values_list(column, flat=True).first()
    return _file(key)
