"""Staff report selectors (contract 9.5): the review queue, one report with its private fields, and
the history with actor names. Staff pages are English only (ADR-011). Public pages never import this
module: it is the staff side of the privacy line.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

from django.core.paginator import Page, Paginator
from django.db.models import Count
from django.utils import timezone, translation

from incident_reporting.catalog import selectors as catalog
from incident_reporting.reports.domain import lifecycle
from incident_reporting.reports.domain.enums import ActorType, ReportEventType, ReportStatus
from incident_reporting.reports.domain.references import format_reference
from incident_reporting.reports.domain.rules import STAFF_PAGE_SIZE
from incident_reporting.reports.models import Report, ReportEvent

STAFF_LANGUAGE = "en"
MASK = "•••"
LANGUAGE_NAMES = {"en": "English", "es": "Spanish"}
REPORTER_NAME = "Reporter"
SYSTEM_NAME = "System"


@dataclass(frozen=True, slots=True)
class StaffQueueRow:
    id: int
    reference: str  # formatted, XXXX-XXXX-XXXX
    category: str
    submitted_at: datetime
    age_days: int
    photo_count: int


@dataclass(frozen=True, slots=True)
class StaffReport:
    id: int
    reference: str
    status: ReportStatus
    status_label: str
    category: str
    description: str
    location_text: str | None
    lat: Decimal | None
    lng: Decimal | None
    noticed_on: date | None
    submitted_at: datetime
    expected_changed_at: str  # status_changed_at as the hidden form value (ADR-012)
    language: str
    masked_email: str | None
    rejection_label: str | None
    duplicate_of_id: int | None
    duplicate_of_reference: str | None
    assignee_name: str | None
    anonymised: bool

    @property
    def has_map_point(self) -> bool:
        return self.lat is not None and self.lng is not None


@dataclass(frozen=True, slots=True)
class StaffHistoryEntry:
    when: datetime
    actor: str
    text: str


def queue_count() -> int:
    """Number of reports awaiting review."""
    return Report.objects.filter(status=ReportStatus.SUBMITTED).count()


def queue(page: int, *, now: datetime | None = None) -> Page[StaffQueueRow]:
    """SUBMITTED reports, oldest first, 25 per page. A page out of range gives the nearest one."""
    moment = now or timezone.now()
    rows = (
        Report.objects.filter(status=ReportStatus.SUBMITTED)
        .annotate(photo_count=Count("photos"))
        .order_by("submitted_at", "id")
        .values("id", "reference", "category_id", "submitted_at", "photo_count")
    )
    paginator: Paginator[Any] = Paginator(rows, STAFF_PAGE_SIZE)
    current = paginator.get_page(page)
    names = catalog.category_names(STAFF_LANGUAGE)
    items = [
        StaffQueueRow(
            id=row["id"],
            reference=format_reference(row["reference"]),
            category=names.get(row["category_id"], ""),
            submitted_at=row["submitted_at"],
            age_days=max((moment - row["submitted_at"]).days, 0),
            photo_count=row["photo_count"],
        )
        for row in current.object_list
    ]
    return Page(items, current.number, paginator)


def mask_email(email: str | None) -> str | None:
    """``m•••@example.org``: the first character and the domain, never the whole address."""
    if not email or "@" not in email:
        return None
    local, _, domain = email.rpartition("@")
    return f"{local[:1]}{MASK}@{domain}"


def _label(status: str, closure_reason: str | None = None) -> str:
    with translation.override(STAFF_LANGUAGE):
        return lifecycle.public_label(status, closure_reason)


def staff_report(report_id: int) -> StaffReport | None:
    """One report with its private fields (exact point, masked email), or ``None``."""
    row = (
        Report.objects.filter(pk=report_id)
        .values(
            "id",
            "reference",
            "status",
            "category_id",
            "description",
            "location_text",
            "lat",
            "lng",
            "noticed_on",
            "submitted_at",
            "status_changed_at",
            "language",
            "reporter_email",
            "rejection_reason",
            "closure_reason",
            "duplicate_of_id",
            "duplicate_of__reference",
            "assignee__name",
            "anonymised_at",
        )
        .first()
    )
    if row is None:
        return None
    rejection = row["rejection_reason"]
    with translation.override(STAFF_LANGUAGE):
        rejection_label = lifecycle.rejection_label(rejection) if rejection else None
    duplicate_reference = row["duplicate_of__reference"]
    return StaffReport(
        id=row["id"],
        reference=format_reference(row["reference"]),
        status=ReportStatus(row["status"]),
        status_label=_label(row["status"], row["closure_reason"]),
        category=catalog.category_name(row["category_id"], STAFF_LANGUAGE),
        description=row["description"],
        location_text=row["location_text"],
        lat=row["lat"],
        lng=row["lng"],
        noticed_on=row["noticed_on"],
        submitted_at=row["submitted_at"],
        expected_changed_at=form_timestamp(row["status_changed_at"]),
        language=LANGUAGE_NAMES.get(row["language"], str(row["language"]).upper()),
        masked_email=mask_email(row["reporter_email"]),
        rejection_label=rejection_label,
        duplicate_of_id=row["duplicate_of_id"],
        duplicate_of_reference=format_reference(duplicate_reference)
        if duplicate_reference
        else None,
        assignee_name=row["assignee__name"],
        anonymised=row["anonymised_at"] is not None,
    )


def form_timestamp(moment: datetime) -> str:
    """UTC ISO-8601 with microseconds: the value of ``expected_changed_at`` (ADR-012)."""
    return moment.astimezone(UTC).isoformat(timespec="microseconds")


def _category_text(code: object) -> str:
    view = catalog.category_by_code(str(code), STAFF_LANGUAGE) if code else None
    return view.name if view else str(code or "unknown")


def _status_text(event: dict[str, Any]) -> str:
    to_status, from_status = event["to_status"], event["from_status"]
    reason = event["reason_code"]
    if to_status == ReportStatus.APPROVED and from_status == ReportStatus.SUBMITTED:
        text = "Approved and published"
    elif to_status == ReportStatus.REJECTED:
        with translation.override(STAFF_LANGUAGE):
            text = f"Rejected: {lifecycle.rejection_label(reason)}"
    else:
        closure = reason if to_status == ReportStatus.CLOSED else None
        before = _label(from_status) if from_status else "unknown"
        text = f"Status changed from {before} to {_label(to_status, closure)}"
    if event["public_note"]:
        text += f'. Public note: "{event["public_note"]}"'
    return text


def _describe(event: dict[str, Any], actor: str) -> str:
    kind = event["event_type"]
    details = event["details"] or {}
    if kind == ReportEventType.SUBMITTED:
        return "Submitted by reporter"
    if kind == ReportEventType.STATUS_CHANGED:
        return _status_text(event)
    if kind == ReportEventType.CATEGORY_CHANGED:
        before = _category_text(details.get("from_category"))
        after = _category_text(details.get("to_category"))
        return f"Category changed: {before} -> {after}"
    if kind == ReportEventType.LOCATION_CHANGED:
        return "Map point changed"
    if kind == ReportEventType.DESCRIPTION_REDACTED:
        return f"Description redacted by {actor}"
    if kind == ReportEventType.LOCATION_TEXT_REDACTED:
        return f"Location description redacted by {actor}"
    if kind == ReportEventType.PHOTO_APPROVED:
        return f"Photo {details.get('photo_position', '?')} approved"
    if kind == ReportEventType.PHOTO_HIDDEN:
        return f"Photo {details.get('photo_position', '?')} hidden"
    if kind == ReportEventType.ASSIGNED:
        return "Assignment changed"
    if kind == ReportEventType.INTERNAL_NOTE_ADDED:
        return "Internal note added"
    if kind == ReportEventType.EMAIL_REMOVED:
        return "Reporter email removed"
    if kind == ReportEventType.ANONYMISED_BY_RETENTION:
        return "Anonymised by retention"
    return str(kind)


def history(report_id: int) -> list[StaffHistoryEntry]:
    """Every event, oldest first, with the actor's name (kept for deactivated staff)."""
    events = (
        ReportEvent.objects.filter(report_id=report_id)
        .order_by("occurred_at", "id")
        .values(
            "occurred_at",
            "actor_type",
            "actor__name",
            "event_type",
            "from_status",
            "to_status",
            "reason_code",
            "public_note",
            "details",
        )
    )
    entries = []
    for event in events:
        if event["actor_type"] == ActorType.STAFF and event["actor__name"]:
            actor = str(event["actor__name"])
        elif event["actor_type"] == ActorType.REPORTER:
            actor = REPORTER_NAME
        else:
            actor = SYSTEM_NAME
        entries.append(
            StaffHistoryEntry(event["occurred_at"], actor, _describe(dict(event), actor))
        )
    return entries
