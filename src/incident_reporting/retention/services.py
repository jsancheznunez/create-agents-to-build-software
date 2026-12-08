"""Retention orchestration: the run record, the overlap guard and the housekeeping cycle (ADR-013).

``run_retention`` records one ``RetentionRun``, then calls the report service in batches. A second
run that starts while one is ``RUNNING`` is skipped (the partial unique index), and a ``RUNNING``
row older than one hour is treated as dead and marked ``FAILED``.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

from django.db import IntegrityError, transaction

from incident_reporting.catalog import selectors as catalog
from incident_reporting.reports.services import retention as report_retention
from incident_reporting.retention import housekeeping as tasks
from incident_reporting.retention.models import (
    RetentionRun,
    RetentionRunStatus,
    RetentionTrigger,
)

logger = logging.getLogger(__name__)

STALE_RUN_AFTER = timedelta(hours=1)


@dataclass(frozen=True, slots=True)
class RetentionResult:
    run_id: int | None
    anonymised: int
    deleted: int
    skipped: bool


def current_cutoff(now: datetime | None = None) -> datetime:
    """The cutoff for the effective retention period (``catalog.selectors.retention_months``)."""
    return report_retention.cutoff_for(report_retention.clock(now), catalog.retention_months())


def preview(months: int, *, now: datetime | None = None) -> tuple[int, int]:
    """``(would_anonymise, would_delete)`` for a retention period of ``months``."""
    cutoff = report_retention.cutoff_for(report_retention.clock(now), months)
    return report_retention.count_candidates(cutoff)


def _start_run(
    *, now: datetime, trigger: RetentionTrigger, actor_id: int | None
) -> RetentionRun | None:
    months = catalog.retention_months()
    try:
        with transaction.atomic():
            RetentionRun.objects.filter(
                status=RetentionRunStatus.RUNNING, started_at__lt=now - STALE_RUN_AFTER
            ).update(status=RetentionRunStatus.FAILED, finished_at=now)
            return RetentionRun.objects.create(
                trigger_kind=trigger,
                triggered_by_id=actor_id,
                started_at=now,
                status=RetentionRunStatus.RUNNING,
                retention_months=months,
                cutoff=report_retention.cutoff_for(now, months),
            )
    except IntegrityError:
        return None  # another run is in progress


def _finish(
    run: RetentionRun, status: RetentionRunStatus, anonymised: int, deleted: int, when: datetime
) -> None:
    RetentionRun.objects.filter(pk=run.pk).update(
        status=status, finished_at=when, anonymised_count=anonymised, deleted_count=deleted
    )
    logger.info(
        "retention_run",
        extra={
            "event": "retention_run",
            "run_id": run.pk,
            "trigger": run.trigger_kind,
            "anonymised": anonymised,
            "deleted": deleted,
            "status": status.value,
        },
    )


def run_retention(
    *, now: datetime | None = None, trigger: RetentionTrigger, actor_id: int | None = None
) -> RetentionResult:
    """Run retention once. Safe to repeat: a second run finds nothing left to do."""
    started = report_retention.clock(now)
    run = _start_run(now=started, trigger=trigger, actor_id=actor_id)
    if run is None:
        return RetentionResult(None, 0, 0, True)
    anonymised = deleted = 0
    try:
        while True:
            batch_anonymised, batch_deleted, _ = report_retention.process_retention_batch(
                run.cutoff, now=started, limit=report_retention.BATCH_LIMIT
            )
            if batch_anonymised + batch_deleted == 0:
                break
            anonymised += batch_anonymised
            deleted += batch_deleted
    except Exception:
        _finish(run, RetentionRunStatus.FAILED, anonymised, deleted, report_retention.clock(now))
        logger.exception("retention_failed", extra={"event": "retention_failed", "run_id": run.pk})
        raise
    _finish(run, RetentionRunStatus.OK, anonymised, deleted, report_retention.clock(now))
    return RetentionResult(run.pk, anonymised, deleted, False)


def housekeeping(
    *, now: datetime | None = None, should_stop: Callable[[], bool] = lambda: False
) -> dict[str, int]:
    """One worker cycle: retention, then the other expiries. Each task is isolated, so one failure
    is logged and the rest still run. ``should_stop`` is checked between tasks (SIGTERM)."""
    moment = report_retention.clock(now)
    counts: dict[str, int] = {"failed": 0}
    if not should_stop():
        try:
            result = run_retention(now=now, trigger=RetentionTrigger.AUTO)
        except Exception:
            counts["failed"] += 1  # already logged by run_retention
        else:
            counts["retention_anonymised"] = result.anonymised
            counts["retention_deleted"] = result.deleted
            counts["retention_skipped"] = int(result.skipped)
    for name, task in tasks.TASKS:
        if should_stop():
            break
        try:
            counts[name] = task(moment)
        except Exception:
            counts["failed"] += 1
            logger.exception(
                "housekeeping_task_failed",
                extra={"event": "housekeeping_task_failed", "task": name},
            )
    logger.info("housekeeping", extra={"event": "housekeeping", **counts})
    return counts
