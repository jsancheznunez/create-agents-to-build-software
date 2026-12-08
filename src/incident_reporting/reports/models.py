"""Reports, their append-only history and staff-only notes (data-model 4.4 to 4.6).

Every CHECK lives in ``0001`` (a later ``AddConstraint`` would rebuild the table on SQLite).
Index names are shortened to Django's 30-character limit.
"""

from __future__ import annotations

from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.utils import timezone

from incident_reporting.core.dbconstraints import (
    between,
    both_null_or_both_set,
    length_between,
    length_is,
    null_or_length_between,
    null_or_one_of,
    one_of,
)
from incident_reporting.reports.domain.enums import (
    PUBLISHED,
    ActorType,
    ClosureReason,
    RejectionReason,
    ReportEventType,
    ReportStatus,
)

REFERENCE_LENGTH = 12
PUBLIC_ID_LENGTH = 10
TOKEN_HASH_LENGTH = 64
_PUBLISHED_CODES = sorted(status.value for status in PUBLISHED)


def _iff(column: str, value: str, other: str) -> Q:
    """``(column = value) = (other IS NOT NULL)`` without boolean ``=`` (DBREV Q2)."""
    return Q(**{column: value, other + "__isnull": False}) | (
        ~Q(**{column: value}) & Q(**{other + "__isnull": True})
    )


class Report(models.Model):
    """A community report. Exact coordinates and the email are personal data."""

    reference = models.CharField(max_length=REFERENCE_LENGTH, unique=True)
    public_id = models.CharField(max_length=PUBLIC_ID_LENGTH, unique=True)
    status = models.CharField(
        max_length=12, choices=ReportStatus.choices, default=ReportStatus.SUBMITTED
    )
    category = models.ForeignKey(
        "catalog.Category", on_delete=models.PROTECT, related_name="reports", db_index=False
    )
    description = models.TextField()
    location_text = models.TextField(null=True, blank=True)
    lat = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    lng = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    public_lat = models.DecimalField(max_digits=8, decimal_places=3, null=True, blank=True)
    public_lng = models.DecimalField(max_digits=8, decimal_places=3, null=True, blank=True)
    noticed_on = models.DateField(null=True, blank=True)
    submitted_at = models.DateTimeField(default=timezone.now)
    language = models.CharField(max_length=8)
    reporter_email = models.CharField(max_length=254, null=True, blank=True)
    rejection_reason = models.CharField(
        max_length=30, choices=RejectionReason.choices, null=True, blank=True
    )
    closure_reason = models.CharField(
        max_length=30, choices=ClosureReason.choices, null=True, blank=True
    )
    duplicate_of = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="duplicates",
        db_index=False,
    )
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        db_index=False,
    )
    published_at = models.DateTimeField(null=True, blank=True)
    status_changed_at = models.DateTimeField(default=timezone.now)
    anonymised_at = models.DateTimeField(null=True, blank=True)
    submission_token_hash = models.CharField(
        max_length=TOKEN_HASH_LENGTH, null=True, blank=True, unique=True
    )
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "reports"
        indexes = [
            models.Index(fields=["status", "submitted_at"], name="idx_reports__status_subm_at"),
            models.Index(
                fields=["submitted_at"],
                name="idx_reports__submitted_unanon",
                condition=Q(anonymised_at__isnull=True),
            ),
            models.Index(fields=["category"], name="idx_reports__category_id"),
            models.Index(fields=["duplicate_of"], name="idx_reports__duplicate_of_id"),
            models.Index(fields=["assignee"], name="idx_reports__assignee_id"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=one_of("status", ReportStatus.values), name="ck_reports__status"
            ),
            models.CheckConstraint(
                condition=null_or_one_of("rejection_reason", RejectionReason.values),
                name="ck_reports__rejection_reason",
            ),
            models.CheckConstraint(
                condition=null_or_one_of("closure_reason", ClosureReason.values),
                name="ck_reports__closure_reason",
            ),
            # C9: lengths
            models.CheckConstraint(
                condition=length_is("reference", REFERENCE_LENGTH), name="ck_reports__reference"
            ),
            models.CheckConstraint(
                condition=length_is("public_id", PUBLIC_ID_LENGTH), name="ck_reports__public_id"
            ),
            models.CheckConstraint(
                condition=length_between("description", 10, 2000),
                name="ck_reports__description_length",
            ),
            models.CheckConstraint(
                condition=null_or_length_between("location_text", 5, 300),
                name="ck_reports__location_text_length",
            ),
            models.CheckConstraint(
                condition=length_between("language", 2, 8), name="ck_reports__language_length"
            ),
            models.CheckConstraint(
                condition=null_or_length_between("reporter_email", 3, 254),
                name="ck_reports__email_length",
            ),
            models.CheckConstraint(
                condition=Q(submission_token_hash__isnull=True)
                | length_is("submission_token_hash", TOKEN_HASH_LENGTH),
                name="ck_reports__token_hash_length",
            ),
            # C9: coordinate ranges (a NULL coordinate passes a SQL CHECK)
            models.CheckConstraint(condition=between("lat", -90, 90), name="ck_reports__lat"),
            models.CheckConstraint(condition=between("lng", -180, 180), name="ck_reports__lng"),
            models.CheckConstraint(
                condition=between("public_lat", -90, 90), name="ck_reports__public_lat"
            ),
            models.CheckConstraint(
                condition=between("public_lng", -180, 180), name="ck_reports__public_lng"
            ),
            # C1
            models.CheckConstraint(
                condition=both_null_or_both_set("lat", "lng"), name="ck_reports__point_pair"
            ),
            models.CheckConstraint(
                condition=both_null_or_both_set("public_lat", "public_lng"),
                name="ck_reports__public_point_pair",
            ),
            # C2
            models.CheckConstraint(
                condition=Q(lat__isnull=False)
                | Q(location_text__isnull=False)
                | Q(anonymised_at__isnull=False),
                name="ck_reports__has_location",
            ),
            # C3
            models.CheckConstraint(
                condition=~Q(status__in=_PUBLISHED_CODES)
                | Q(public_lat__isnull=False, published_at__isnull=False),
                name="ck_reports__published_needs_point",
            ),
            # C4, C5
            models.CheckConstraint(
                condition=_iff("status", ReportStatus.REJECTED, "rejection_reason"),
                name="ck_reports__rejected_reason",
            ),
            models.CheckConstraint(
                condition=_iff("status", ReportStatus.CLOSED, "closure_reason"),
                name="ck_reports__closed_reason",
            ),
            # C6, C7
            models.CheckConstraint(
                # NULL = 'DUPLICATE' is NULL, which a CHECK accepts: test IS NOT NULL first.
                condition=Q(duplicate_of__isnull=True)
                | Q(rejection_reason__isnull=False, rejection_reason=RejectionReason.DUPLICATE)
                | Q(closure_reason__isnull=False, closure_reason=ClosureReason.DUPLICATE),
                name="ck_reports__duplicate_reason",
            ),
            models.CheckConstraint(
                condition=Q(duplicate_of__isnull=True) | ~Q(duplicate_of=F("id")),
                name="ck_reports__duplicate_not_self",
            ),
            # C8
            models.CheckConstraint(
                condition=Q(anonymised_at__isnull=True)
                | Q(
                    lat__isnull=True,
                    lng__isnull=True,
                    reporter_email__isnull=True,
                    location_text__isnull=True,
                ),
                name="ck_reports__anonymised_no_pii",
            ),
        ]


class ReportEvent(models.Model):
    """Append-only history (a trigger refuses UPDATE). ``details`` never holds personal data."""

    report = models.ForeignKey(
        Report, on_delete=models.CASCADE, related_name="events", db_index=False
    )
    occurred_at = models.DateTimeField(default=timezone.now)
    actor_type = models.CharField(max_length=10, choices=ActorType.choices)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        db_index=False,
    )
    event_type = models.CharField(max_length=30, choices=ReportEventType.choices)
    from_status = models.CharField(
        max_length=12, choices=ReportStatus.choices, null=True, blank=True
    )
    to_status = models.CharField(max_length=12, choices=ReportStatus.choices, null=True, blank=True)
    reason_code = models.CharField(max_length=30, null=True, blank=True)
    public_note = models.TextField(null=True, blank=True)
    details = models.JSONField(null=True, blank=True)

    class Meta:
        db_table = "report_events"
        indexes = [models.Index(fields=["report", "occurred_at"], name="idx_report_events__rep_at")]
        constraints = [
            models.CheckConstraint(
                condition=one_of("actor_type", ActorType.values), name="ck_report_events__actor"
            ),
            models.CheckConstraint(
                condition=one_of("event_type", ReportEventType.values),
                name="ck_report_events__type",
            ),
            models.CheckConstraint(
                condition=null_or_one_of("from_status", ReportStatus.values),
                name="ck_report_events__from_status",
            ),
            models.CheckConstraint(
                condition=null_or_one_of("to_status", ReportStatus.values),
                name="ck_report_events__to_status",
            ),
            models.CheckConstraint(
                condition=null_or_length_between("public_note", 1, 500),
                name="ck_report_events__note",
            ),
            models.CheckConstraint(
                condition=_iff("actor_type", ActorType.STAFF, "actor"),
                name="ck_report_events__staff_actor",
            ),
            models.CheckConstraint(
                condition=~Q(event_type=ReportEventType.STATUS_CHANGED)
                | Q(to_status__isnull=False),
                name="ck_report_events__status_has_to",
            ),
        ]


class ReportInternalNote(models.Model):
    """A staff-only note (SHOULD, WP-018). Append-only; deleted at anonymisation."""

    report = models.ForeignKey(
        Report, on_delete=models.CASCADE, related_name="internal_notes", db_index=False
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+", db_index=False
    )
    body = models.TextField()
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "report_internal_notes"
        indexes = [models.Index(fields=["report"], name="idx_internal_notes__report")]
        constraints = [
            models.CheckConstraint(
                condition=length_between("body", 1, 2000), name="ck_internal_notes__body"
            ),
        ]
