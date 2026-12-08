"""Report enumerations (data-model section 3). Codes are stable; labels come from gettext."""

from __future__ import annotations

from django.db import models


class ReportStatus(models.TextChoices):
    SUBMITTED = "SUBMITTED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    IN_PROGRESS = "IN_PROGRESS"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"


class RejectionReason(models.TextChoices):
    SPAM = "SPAM"
    EMERGENCY = "EMERGENCY"
    OUT_OF_AREA = "OUT_OF_AREA"
    OFFENSIVE = "OFFENSIVE"
    PRIVATE_MATTER = "PRIVATE_MATTER"
    DUPLICATE = "DUPLICATE"
    UNREMOVABLE_PERSONAL_DATA = "UNREMOVABLE_PERSONAL_DATA"


class ClosureReason(models.TextChoices):
    DUPLICATE = "DUPLICATE"
    USE_OFFICIAL_CHANNEL = "USE_OFFICIAL_CHANNEL"
    NOT_VERIFIED = "NOT_VERIFIED"
    NO_LONGER_RELEVANT = "NO_LONGER_RELEVANT"


class ActorType(models.TextChoices):
    REPORTER = "REPORTER"
    STAFF = "STAFF"
    SYSTEM = "SYSTEM"


class ReportEventType(models.TextChoices):
    SUBMITTED = "SUBMITTED"
    STATUS_CHANGED = "STATUS_CHANGED"
    CATEGORY_CHANGED = "CATEGORY_CHANGED"
    LOCATION_CHANGED = "LOCATION_CHANGED"
    DESCRIPTION_REDACTED = "DESCRIPTION_REDACTED"
    LOCATION_TEXT_REDACTED = "LOCATION_TEXT_REDACTED"
    PHOTO_APPROVED = "PHOTO_APPROVED"
    PHOTO_HIDDEN = "PHOTO_HIDDEN"
    ASSIGNED = "ASSIGNED"
    INTERNAL_NOTE_ADDED = "INTERNAL_NOTE_ADDED"
    EMAIL_REMOVED = "EMAIL_REMOVED"
    ANONYMISED_BY_RETENTION = "ANONYMISED_BY_RETENTION"


PUBLISHED: frozenset[ReportStatus] = frozenset(
    {
        ReportStatus.APPROVED,
        ReportStatus.IN_PROGRESS,
        ReportStatus.RESOLVED,
        ReportStatus.CLOSED,
    }
)
