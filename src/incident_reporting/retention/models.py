"""The record of each retention run (data-model 4.9, ADR-013)."""

from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils import timezone

from incident_reporting.core.dbconstraints import between, one_of


class RetentionTrigger(models.TextChoices):
    AUTO = "AUTO"
    MANUAL = "MANUAL"


class RetentionRunStatus(models.TextChoices):
    RUNNING = "RUNNING"
    OK = "OK"
    FAILED = "FAILED"


class RetentionRun(models.Model):
    """One retention run. At most one row can be ``RUNNING`` (partial unique constraint)."""

    trigger_kind = models.CharField(max_length=10, choices=RetentionTrigger.choices)
    triggered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        db_index=False,
    )
    started_at = models.DateTimeField(default=timezone.now)
    finished_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=RetentionRunStatus.choices)
    retention_months = models.PositiveSmallIntegerField()
    cutoff = models.DateTimeField()
    anonymised_count = models.PositiveIntegerField(default=0)
    deleted_count = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "retention_runs"
        constraints = [
            models.UniqueConstraint(
                fields=["status"],
                condition=models.Q(status="RUNNING"),
                name="idx_retention_runs__one_running",
            ),
            models.CheckConstraint(
                condition=models.Q(status="RUNNING", finished_at__isnull=True)
                | (~models.Q(status="RUNNING") & models.Q(finished_at__isnull=False)),
                name="ck_retention_runs__running_open",
            ),
            models.CheckConstraint(
                condition=one_of("status", RetentionRunStatus.values),
                name="ck_retention_runs__status",
            ),
            models.CheckConstraint(
                condition=one_of("trigger_kind", RetentionTrigger.values),
                name="ck_retention_runs__trigger",
            ),
            models.CheckConstraint(
                condition=between("retention_months", 1, 12), name="ck_retention_runs__months"
            ),
            models.CheckConstraint(
                condition=models.Q(anonymised_count__gte=0, deleted_count__gte=0),
                name="ck_retention_runs__counts",
            ),
        ]
