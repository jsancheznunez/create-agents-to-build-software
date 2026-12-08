"""Photos: processed files and the per-photo moderation decision (data-model 4.7)."""

from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils import timezone

from incident_reporting.core.dbconstraints import between, length_between, length_is, one_of

PHOTO_PUBLIC_ID_LENGTH = 22


class PhotoDecision(models.TextChoices):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    HIDDEN = "HIDDEN"


class Photo(models.Model):
    """One processed photo of a report. The original file name is never stored."""

    public_id = models.CharField(max_length=PHOTO_PUBLIC_ID_LENGTH, unique=True)
    report = models.ForeignKey(
        "reports.Report", on_delete=models.CASCADE, related_name="photos", db_index=False
    )
    position = models.PositiveSmallIntegerField()
    storage_key = models.CharField(max_length=64)
    thumb_key = models.CharField(max_length=64)
    width = models.PositiveIntegerField()
    height = models.PositiveIntegerField()
    byte_size = models.PositiveIntegerField()
    decision = models.CharField(
        max_length=10, choices=PhotoDecision.choices, default=PhotoDecision.PENDING
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        db_index=False,
    )
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "photos"
        constraints = [
            models.UniqueConstraint(
                fields=["report", "position"], name="uq_photos__report_position"
            ),
            models.CheckConstraint(
                condition=length_is("public_id", PHOTO_PUBLIC_ID_LENGTH),
                name="ck_photos__public_id",
            ),
            models.CheckConstraint(condition=between("position", 1, 3), name="ck_photos__position"),
            models.CheckConstraint(
                condition=length_between("storage_key", 1, 64), name="ck_photos__storage_key"
            ),
            models.CheckConstraint(
                condition=length_between("thumb_key", 1, 64), name="ck_photos__thumb_key"
            ),
            models.CheckConstraint(condition=models.Q(width__gt=0), name="ck_photos__width"),
            models.CheckConstraint(condition=models.Q(height__gt=0), name="ck_photos__height"),
            models.CheckConstraint(
                condition=models.Q(byte_size__gt=0), name="ck_photos__byte_size"
            ),
            models.CheckConstraint(
                condition=one_of("decision", PhotoDecision.values), name="ck_photos__decision"
            ),
        ]
