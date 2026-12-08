"""Store a submitted report (contract 9.5, STORY-010, ADR-006).

One ``transaction.atomic()`` writes the report, its photos and the SUBMITTED event. The same
submission token never creates a second report: a repeat returns the first reference
(STORY-010 AC5). Nothing here reads the request, so no network address or device id can be stored
(REQ-122, SR-115).
"""

from __future__ import annotations

import hashlib
import logging
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.utils import timezone

from incident_reporting.catalog.models import Category
from incident_reporting.geo import is_in_service_area, round_public
from incident_reporting.photos.services import StagedPhoto, attach_staged
from incident_reporting.reports.domain.enums import ReportEventType, ReportStatus
from incident_reporting.reports.domain.references import new_public_id, new_reference
from incident_reporting.reports.domain.rules import (
    DESCRIPTION_MAX,
    DESCRIPTION_MIN,
    EMAIL_MAX,
    LOCATION_TEXT_MAX,
    LOCATION_TEXT_MIN,
    PHOTOS_MAX,
)
from incident_reporting.reports.errors import InvalidInput
from incident_reporting.reports.models import Report
from incident_reporting.reports.services.events import Actor, record_event
from incident_reporting.reports.signals import report_submitted

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 5  # retries when a random reference or public id collides (ADR-006)


@dataclass(frozen=True, slots=True)
class SubmissionData:
    category_code: str
    description: str
    location_text: str | None
    lat: Decimal | None
    lng: Decimal | None
    noticed_on: date | None
    language: str
    reporter_email: str | None


@dataclass(frozen=True, slots=True)
class SubmitResult:
    reference: str
    created: bool


def token_hash(submission_token: str) -> str:
    """The stored form of a submission token: SHA-256 hex (the token itself is never stored)."""
    return hashlib.sha256(submission_token.encode()).hexdigest()


def _today(now: datetime) -> date:
    return now.astimezone(ZoneInfo(settings.TIME_ZONE)).date()


def _validate(data: SubmissionData, photo_count: int, now: datetime) -> Category:
    """Check everything again on the server. Raises ``InvalidInput`` naming the field."""
    category = Category.objects.filter(code=data.category_code, is_active=True).first()
    if category is None:
        raise InvalidInput("category", "required")
    description = data.description.strip()
    if len(description) < DESCRIPTION_MIN:
        raise InvalidInput("description", "too_short")
    if len(description) > DESCRIPTION_MAX:
        raise InvalidInput("description", "too_long")
    text = (data.location_text or "").strip()
    if len(text) > LOCATION_TEXT_MAX:
        raise InvalidInput("location_text", "too_long")
    if (data.lat is None) != (data.lng is None):
        raise InvalidInput("lat", "required")
    if data.lat is not None and data.lng is not None:
        if not is_in_service_area(data.lat, data.lng):
            raise InvalidInput("lat", "outside_area")
    elif len(text) < LOCATION_TEXT_MIN:
        raise InvalidInput("location_text", "too_short")
    if data.noticed_on is not None and data.noticed_on > _today(now):
        raise InvalidInput("noticed_on", "future")
    if data.reporter_email:
        try:
            validate_email(data.reporter_email)
        except ValidationError as error:
            raise InvalidInput("email", "invalid") from error
        if len(data.reporter_email) > EMAIL_MAX:
            raise InvalidInput("email", "too_long")
    if photo_count > PHOTOS_MAX:
        raise InvalidInput("photos", "too_many")
    return category


def _existing(hashed: str) -> SubmitResult | None:
    reference = (
        Report.objects.filter(submission_token_hash=hashed)
        .values_list("reference", flat=True)
        .first()
    )
    return SubmitResult(reference, created=False) if reference else None


def _insert(
    data: SubmissionData,
    category: Category,
    staged: Sequence[StagedPhoto],
    hashed: str,
    now: datetime,
) -> str:
    point = (data.lat, data.lng) if data.lat is not None and data.lng is not None else None
    public = round_public(*point) if point else (None, None)
    text = (data.location_text or "").strip() or None
    with transaction.atomic():
        report = Report.objects.create(
            reference=new_reference(),
            public_id=new_public_id(),
            status=ReportStatus.SUBMITTED,
            category=category,
            description=data.description.strip(),
            location_text=text,
            lat=point[0] if point else None,
            lng=point[1] if point else None,
            public_lat=public[0],
            public_lng=public[1],
            noticed_on=data.noticed_on,
            submitted_at=now,
            language=data.language,
            reporter_email=data.reporter_email or None,
            status_changed_at=now,
            submission_token_hash=hashed,
            created_at=now,
            updated_at=now,
        )
        record_event(
            report.pk,
            event_type=ReportEventType.SUBMITTED,
            actor=Actor.reporter(),
            now=now,
            to_status=ReportStatus.SUBMITTED,
        )
        attach_staged(report.pk, staged)
        report_id = report.pk
        transaction.on_commit(lambda: report_submitted.send(sender=Report, report_id=report_id))
    logger.info(
        "report_submitted",
        extra={"event": "report_submitted", "report_id": report_id, "photo_count": len(staged)},
    )
    return report.reference


def submit_report(
    data: SubmissionData,
    staged_photos: Sequence[StagedPhoto],
    submission_token: str,
    *,
    now: datetime | None = None,
) -> SubmitResult:
    """Validate again, then store the report, its photos and its SUBMITTED event.

    Raises ``InvalidInput`` for a bad value. A database failure (``OperationalError``) is left to
    the caller, which keeps the draft and shows ``review.fail``.
    """
    now = now or timezone.now()
    hashed = token_hash(submission_token)
    repeat = _existing(hashed)
    if repeat is not None:
        return repeat
    category = _validate(data, len(staged_photos), now)
    for _attempt in range(MAX_ATTEMPTS):
        try:
            return SubmitResult(_insert(data, category, staged_photos, hashed, now), created=True)
        except IntegrityError:
            repeat = _existing(hashed)  # a concurrent double submit won the race
            if repeat is not None:
                return repeat
            # otherwise the random reference or public id collided: try again
    raise RuntimeError("could not allocate a unique reference")
