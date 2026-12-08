"""Plain-function factories for the data model (WP-002). No extra dependency.

``ensure_reference_data()`` re-creates the categories, texts and settings row. Call it from
fixtures that need them: ``TransactionTestCase`` flushes the rows the migration created (S-3).
Every factory takes an injected time: nothing here uses ``auto_now``.
"""

from __future__ import annotations

import itertools
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from incident_reporting.catalog import reference_data
from incident_reporting.catalog.models import (
    AppSettings,
    Category,
    CategoryTranslation,
    SiteTextEntry,
)
from incident_reporting.photos.models import Photo, PhotoDecision
from incident_reporting.reports.domain.enums import (
    PUBLISHED,
    ActorType,
    ClosureReason,
    RejectionReason,
    ReportEventType,
    ReportStatus,
)
from incident_reporting.reports.domain.references import new_public_id, new_reference
from incident_reporting.reports.models import Report, ReportEvent
from incident_reporting.staff.models import StaffUser

NOW = datetime(2026, 12, 8, 15, 0, 0, tzinfo=UTC)
# Downtown Miami (inside the service area) and its rounded public point.
DEFAULT_LAT = Decimal("25.761681")
DEFAULT_LNG = Decimal("-80.191788")
DEFAULT_PUBLIC_LAT = Decimal("25.762")
DEFAULT_PUBLIC_LNG = Decimal("-80.192")

_counter = itertools.count(1)


def ensure_reference_data() -> None:
    """Create the 12 categories, the site texts and the settings row when they are missing."""
    reference_data.apply(Category, CategoryTranslation, SiteTextEntry, AppSettings)


def default_category() -> Category:
    """The fallback category ("Other"), creating the reference data when needed."""
    category = Category.objects.filter(code=reference_data.FALLBACK_CODE).first()
    if category is None:
        ensure_reference_data()
        category = Category.objects.get(code=reference_data.FALLBACK_CODE)
    return category


def make_category(code: str | None = None, **fields: Any) -> Category:
    number = next(_counter)
    category = Category.objects.create(code=code or f"cat_{number}", **fields)
    CategoryTranslation.objects.create(category=category, lang="en", name=f"Category {number}")
    CategoryTranslation.objects.create(category=category, lang="es", name=f"Categoría {number}")
    return category


def make_staff(
    name: str | None = None, email: str | None = None, role: str = "MODERATOR"
) -> StaffUser:
    number = next(_counter)
    return StaffUser.objects.create_user(
        email=email or f"factory{number}@example.org",
        name=name or f"Factory Staff {number}",
        role=role,
    )


def make_report(**fields: Any) -> Report:
    """A valid report. The status decides which dependent columns are filled in."""
    number = next(_counter)
    status = fields.pop("status", ReportStatus.SUBMITTED)
    submitted_at = fields.pop("submitted_at", NOW)
    values: dict[str, Any] = {
        "reference": new_reference(),
        "public_id": new_public_id(),
        "status": status,
        "category": default_category(),
        "description": f"Factory report {number}: a broken thing on the road",
        "location_text": f"Corner of Test Street {number}",
        "lat": DEFAULT_LAT,
        "lng": DEFAULT_LNG,
        "public_lat": DEFAULT_PUBLIC_LAT,
        "public_lng": DEFAULT_PUBLIC_LNG,
        "language": "en",
        "submitted_at": submitted_at,
        "status_changed_at": submitted_at,
        "created_at": submitted_at,
        "updated_at": submitted_at,
    }
    if status in PUBLISHED:
        values["published_at"] = submitted_at
    if status == ReportStatus.REJECTED:
        values["rejection_reason"] = RejectionReason.SPAM
    if status == ReportStatus.CLOSED:
        values["closure_reason"] = ClosureReason.NOT_VERIFIED
    values.update(fields)
    return Report.objects.create(**values)


def make_event(report: Report, **fields: Any) -> ReportEvent:
    values: dict[str, Any] = {
        "report": report,
        "occurred_at": NOW,
        "actor_type": ActorType.SYSTEM,
        "event_type": ReportEventType.SUBMITTED,
    }
    values.update(fields)
    return ReportEvent.objects.create(**values)


def make_photo(report: Report, position: int = 1, **fields: Any) -> Photo:
    token = f"{next(_counter):032x}"
    values: dict[str, Any] = {
        "public_id": new_public_id() + new_public_id() + "ab",
        "report": report,
        "position": position,
        "storage_key": f"photos/{token[:2]}/{token}.jpg",
        "thumb_key": f"photos/{token[:2]}/{token}_t.jpg",
        "width": 800,
        "height": 600,
        "byte_size": 12345,
        "decision": PhotoDecision.PENDING,
        "created_at": NOW,
    }
    values.update(fields)
    return Photo.objects.create(**values)
