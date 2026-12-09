"""The privacy firewall (contract 7.1, REQ-121): every public view reads reports only from here.

Queries use ``values()`` with an explicit column list, so a private column (email, exact point,
reference, staff ids, notes) is never loaded into a public code path, whatever the template does.
"""

from __future__ import annotations

import math
import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal

from django.urls import reverse
from django.utils import timezone, translation

from incident_reporting.catalog import selectors as catalog
from incident_reporting.catalog.models import Category
from incident_reporting.reports.domain import lifecycle
from incident_reporting.reports.domain.enums import (
    PUBLISHED,
    RejectionReason,
    ReportEventType,
    ReportStatus,
)
from incident_reporting.reports.domain.rules import EXCERPT_CHARS, LIST_PAGE_SIZE
from incident_reporting.reports.models import Report, ReportEvent

StatusGroup = Literal["open", "done", "all"]

_STATUS_GROUPS: dict[str, frozenset[ReportStatus]] = {
    "open": frozenset({ReportStatus.APPROVED, ReportStatus.IN_PROGRESS}),
    "done": frozenset({ReportStatus.RESOLVED, ReportStatus.CLOSED}),
    "all": PUBLISHED,
}
_PUBLISHED_CODES = sorted(status.value for status in PUBLISHED)
_ELLIPSIS = "…"


@dataclass(frozen=True, slots=True)
class PublicHistoryEntry:
    occurred_at: datetime
    label: str
    public_note: str | None


@dataclass(frozen=True, slots=True)
class PublicLink:
    public_id: str
    label: str


@dataclass(frozen=True, slots=True)
class PublicReportCard:
    public_id: str
    category: str
    status: ReportStatus
    label: str
    excerpt: str
    submitted_at: datetime


@dataclass(frozen=True, slots=True)
class PublicReport:
    report_pk: int  # internal, for photos.selectors only: never render it
    public_id: str
    category: str
    status: ReportStatus
    label: str
    shows_disclaimer: bool
    description: str
    location_text: str | None
    public_lat: Decimal
    public_lng: Decimal
    submitted_at: datetime
    noticed_on: date | None
    history: list[PublicHistoryEntry]
    duplicate_of: PublicLink | None
    duplicates_count: int
    anonymised: bool


@dataclass(frozen=True, slots=True)
class PublicPage:
    items: list[PublicReportCard]
    page: int
    pages: int
    total: int
    any_disclaimer: bool


@dataclass(frozen=True, slots=True)
class MapPoints:
    total: int
    shown: int
    capped: bool
    points: list[dict[str, object]]


@dataclass(frozen=True, slots=True)
class LookupResult:
    state: Literal["awaiting", "rejected", "published"]
    category: str
    submitted_at: datetime
    label: str
    shows_disclaimer: bool
    rejection_reason_label: str | None
    is_emergency_rejection: bool
    history: list[PublicHistoryEntry]
    public_id: str | None
    duplicate_of: PublicLink | None


def excerpt(text: str, limit: int = EXCERPT_CHARS) -> str:
    """The first ``limit`` characters, cut on a word boundary, with an ellipsis when cut."""
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    cut = text[:limit]
    if not text[limit].isspace():
        head, space, _tail = cut.rpartition(" ")
        cut = head if space else cut
    return cut.rstrip(" ,.;:-") + _ELLIPSIS


def _published_query(
    categories: Sequence[str], status_group: StatusGroup
) -> Any:  # a QuerySet of Report
    statuses = sorted(s.value for s in _STATUS_GROUPS.get(status_group, PUBLISHED))
    query = Report.objects.filter(status__in=statuses)
    known = [c for c in categories if c]
    if known:
        codes = set(Category.objects.filter(code__in=known).values_list("code", flat=True))
        if codes:  # unknown codes are ignored; only unknown codes means no filter
            query = query.filter(category__code__in=codes)
    return query


def list_published(
    lang: str,
    page: int,
    *,
    categories: Sequence[str] = (),
    status_group: StatusGroup = "all",
) -> PublicPage:
    """One page of published reports, newest first (20 per page).

    ``any_disclaimer`` is true when a card on this page shows "Open" or "Being followed up", and
    also when the page is empty (the browse page shows the disclaimer once, even when empty).
    """
    page = max(page, 1)
    query = _published_query(categories, status_group)
    total = query.count()
    pages = max(math.ceil(total / LIST_PAGE_SIZE), 1)
    start = (page - 1) * LIST_PAGE_SIZE
    rows = list(
        query.order_by("-submitted_at", "-id").values(
            "public_id", "category_id", "status", "closure_reason", "description", "submitted_at"
        )[start : start + LIST_PAGE_SIZE]
    )
    names = catalog.category_names(lang)
    with translation.override(lang):
        items = [
            PublicReportCard(
                public_id=row["public_id"],
                category=names.get(row["category_id"], ""),
                status=ReportStatus(row["status"]),
                label=lifecycle.public_label(row["status"], row["closure_reason"]),
                excerpt=excerpt(row["description"]),
                submitted_at=row["submitted_at"],
            )
            for row in rows
        ]
    any_disclaimer = not items or any(lifecycle.shows_disclaimer(item.status) for item in items)
    return PublicPage(items, page, pages, total, any_disclaimer)


def map_points(
    lang: str,
    *,
    categories: Sequence[str] = (),
    status_group: StatusGroup = "all",
    cap: int,
) -> MapPoints:
    """Published reports as markers: the rounded point only, newest first, at most ``cap``."""
    query = _published_query(categories, status_group).filter(public_lat__isnull=False)
    total = query.count()
    rows = list(
        query.order_by("-submitted_at", "-id").values(
            "public_id",
            "public_lat",
            "public_lng",
            "category_id",
            "status",
            "closure_reason",
            "submitted_at",
        )[:cap]
    )
    names = catalog.category_names(lang)
    points: list[dict[str, object]] = []
    with translation.override(lang):
        for row in rows:
            points.append(
                {
                    "id": row["public_id"],
                    "lat": float(row["public_lat"]),
                    "lng": float(row["public_lng"]),
                    "category": names.get(row["category_id"], ""),
                    "status": row["status"],
                    "statusLabel": lifecycle.public_label(row["status"], row["closure_reason"]),
                    "submitted": timezone.localtime(row["submitted_at"]).date().isoformat(),
                    "url": reverse("browse:report", kwargs={"public_id": row["public_id"]}),
                }
            )
    return MapPoints(total=total, shown=len(points), capped=total > len(points), points=points)


def _history(report_pk: int) -> list[PublicHistoryEntry]:
    """Status changes to a published status: date, label and public note only."""
    events = (
        ReportEvent.objects.filter(
            report_id=report_pk,
            event_type=ReportEventType.STATUS_CHANGED,
            to_status__in=_PUBLISHED_CODES,
        )
        .order_by("occurred_at", "id")
        .values("occurred_at", "to_status", "reason_code", "public_note")
    )
    entries = []
    for event in events:
        entries.append(
            PublicHistoryEntry(
                occurred_at=event["occurred_at"],
                label=lifecycle.public_label(event["to_status"] or "", event["reason_code"]),
                public_note=event["public_note"],
            )
        )
    return entries


def _duplicate_link(duplicate_of_id: int | None) -> PublicLink | None:
    """A link to the original, only when the original is itself published."""
    if duplicate_of_id is None:
        return None
    original = (
        Report.objects.filter(pk=duplicate_of_id, status__in=_PUBLISHED_CODES)
        .values("public_id", "status", "closure_reason")
        .first()
    )
    if original is None:
        return None
    return PublicLink(
        public_id=original["public_id"],
        label=lifecycle.public_label(original["status"], original["closure_reason"]),
    )


def get_published(public_id: str, lang: str) -> PublicReport | None:
    """The public page data, or ``None`` unless the report is published."""
    row = (
        Report.objects.filter(public_id=public_id, status__in=_PUBLISHED_CODES)
        .values(
            "id",
            "public_id",
            "category_id",
            "status",
            "closure_reason",
            "description",
            "location_text",
            "public_lat",
            "public_lng",
            "submitted_at",
            "noticed_on",
            "duplicate_of_id",
            "anonymised_at",
        )
        .first()
    )
    if row is None or row["public_lat"] is None or row["public_lng"] is None:
        return None  # a published report always has a public point (CHECK C3)
    duplicates = Report.objects.filter(
        duplicate_of_id=row["id"], status__in=_PUBLISHED_CODES
    ).count()
    with translation.override(lang):
        status = ReportStatus(row["status"])
        return PublicReport(
            report_pk=row["id"],
            public_id=row["public_id"],
            category=catalog.category_name(row["category_id"], lang),
            status=status,
            label=lifecycle.public_label(status, row["closure_reason"]),
            shows_disclaimer=lifecycle.shows_disclaimer(status),
            description=row["description"],
            location_text=None if row["anonymised_at"] else row["location_text"],
            public_lat=row["public_lat"],
            public_lng=row["public_lng"],
            submitted_at=row["submitted_at"],
            noticed_on=row["noticed_on"],
            history=_history(row["id"]),
            duplicate_of=_duplicate_link(row["duplicate_of_id"]),
            duplicates_count=duplicates,
            anonymised=row["anonymised_at"] is not None,
        )


_NOT_REFERENCE = re.compile(r"[^2-9A-HJ-NP-Z]")


def lookup(reference: str, lang: str) -> LookupResult | None:
    """The lookup result for a normalised reference. ``None`` when it does not exist (or was
    deleted). Awaiting and rejected results show no description, location or photos."""
    if len(reference) != 12 or _NOT_REFERENCE.search(reference):
        return None
    row = (
        Report.objects.filter(reference=reference)
        .values(
            "id",
            "public_id",
            "category_id",
            "status",
            "closure_reason",
            "rejection_reason",
            "submitted_at",
            "duplicate_of_id",
        )
        .first()
    )
    if row is None:
        return None
    status = ReportStatus(row["status"])
    category = catalog.category_name(row["category_id"], lang)
    with translation.override(lang):
        if status == ReportStatus.SUBMITTED:
            return LookupResult(
                "awaiting",
                category,
                row["submitted_at"],
                lifecycle.public_label(status),
                False,
                None,
                False,
                [],
                None,
                None,
            )
        if status == ReportStatus.REJECTED:
            reason = row["rejection_reason"]
            return LookupResult(
                "rejected",
                category,
                row["submitted_at"],
                lifecycle.public_label(status),
                False,
                lifecycle.rejection_label(reason),
                reason == RejectionReason.EMERGENCY,
                [],
                None,
                _duplicate_link(row["duplicate_of_id"]),
            )
        return LookupResult(
            "published",
            category,
            row["submitted_at"],
            lifecycle.public_label(status, row["closure_reason"]),
            lifecycle.shows_disclaimer(status),
            None,
            False,
            _history(row["id"]),
            row["public_id"],
            _duplicate_link(row["duplicate_of_id"]),
        )


__all__ = [
    "LookupResult",
    "MapPoints",
    "PublicHistoryEntry",
    "PublicLink",
    "PublicPage",
    "PublicReport",
    "PublicReportCard",
    "StatusGroup",
    "get_published",
    "list_published",
    "lookup",
    "map_points",
]
