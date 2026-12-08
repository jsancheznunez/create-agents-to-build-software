"""Retention of reports (ADR-013, STORY-034): the only code that anonymises or deletes reports.

Published reports older than the cutoff lose the email, the exact point, the location text, their
photos and their internal notes, and keep the public record. SUBMITTED and REJECTED reports older
than the cutoff are deleted with their history and photos. Each batch selects and acts inside one
IMMEDIATE transaction, with the predicates repeated on the write, so a report approved between
two steps is never deleted and a report is never anonymised twice.
"""

from __future__ import annotations

import calendar
from datetime import datetime

from django.db import transaction
from django.utils import timezone

from incident_reporting.photos import services as photo_services
from incident_reporting.reports.domain.enums import PUBLISHED, ReportEventType, ReportStatus
from incident_reporting.reports.models import Report, ReportInternalNote
from incident_reporting.reports.services.events import Actor, record_event

BATCH_LIMIT = 100
_DELETABLE = (ReportStatus.SUBMITTED.value, ReportStatus.REJECTED.value)
_PUBLISHED_CODES = sorted(status.value for status in PUBLISHED)


def subtract_months(moment: datetime, months: int) -> datetime:
    """``moment`` minus ``months`` calendar months, the day clamped to the month's length."""
    index = moment.year * 12 + (moment.month - 1) - months
    year, month_zero = divmod(index, 12)
    month = month_zero + 1
    day = min(moment.day, calendar.monthrange(year, month)[1])
    return moment.replace(year=year, month=month, day=day)


def cutoff_for(now: datetime, months: int) -> datetime:
    """Reports submitted before this moment are past the retention period."""
    return subtract_months(now, months)


def count_candidates(cutoff: datetime) -> tuple[int, int]:
    """``(would_anonymise, would_delete)`` for a cutoff. Read-only."""
    candidates = Report.objects.filter(submitted_at__lt=cutoff, anonymised_at__isnull=True)
    return (
        candidates.filter(status__in=_PUBLISHED_CODES).count(),
        candidates.filter(status__in=_DELETABLE).count(),
    )


def process_retention_batch(
    cutoff: datetime, *, now: datetime, limit: int = BATCH_LIMIT
) -> tuple[int, int, list[int]]:
    """Handle up to ``limit`` reports. Returns ``(anonymised, deleted, report ids whose photos
    were removed)``. The photo files go after the commit; failures are left to the orphan sweep."""
    with transaction.atomic():
        ids = list(
            Report.objects.filter(submitted_at__lt=cutoff, anonymised_at__isnull=True)
            .order_by("id")
            .values_list("id", flat=True)[:limit]
        )
        if not ids:
            return 0, 0, []
        to_delete = list(
            Report.objects.filter(
                id__in=ids, status__in=_DELETABLE, submitted_at__lt=cutoff
            ).values_list("id", flat=True)
        )
        to_anonymise = list(
            Report.objects.filter(
                id__in=ids, anonymised_at__isnull=True, status__in=_PUBLISHED_CODES
            ).values_list("id", flat=True)
        )
        touched = [*to_delete, *to_anonymise]
        for report_id in touched:
            photo_services.delete_for_report(report_id)  # rows now, files after the commit
        if to_delete:
            Report.objects.filter(id__in=to_delete).delete()  # events and notes cascade
        if to_anonymise:
            ReportInternalNote.objects.filter(report_id__in=to_anonymise).delete()
            Report.objects.filter(id__in=to_anonymise, anonymised_at__isnull=True).update(
                reporter_email=None,
                lat=None,
                lng=None,
                location_text=None,
                anonymised_at=now,
                updated_at=now,
            )
            for report_id in to_anonymise:
                record_event(
                    report_id,
                    event_type=ReportEventType.ANONYMISED_BY_RETENTION,
                    actor=Actor.system(),
                    now=now,
                )
    return len(to_anonymise), len(to_delete), touched


def clear_old_submission_tokens(older_than: datetime) -> int:
    """Forget the submission-token hash of reports created before ``older_than`` (ADR-006)."""
    return Report.objects.filter(
        submission_token_hash__isnull=False, created_at__lt=older_than
    ).update(submission_token_hash=None)


def clock(now: datetime | None) -> datetime:
    """The injected time, or the current time."""
    return now or timezone.now()
