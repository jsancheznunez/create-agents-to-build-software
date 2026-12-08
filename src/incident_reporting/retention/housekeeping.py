"""The expiry tasks of the housekeeping cycle (ADR-013, ADR-006, REQ-122).

Each task takes the cycle's current time and returns a count. ``services.housekeeping`` runs them
one by one and isolates failures. Retention itself is run by ``services.run_retention``.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import datetime, timedelta

from django.contrib.sessions.models import Session

from incident_reporting.config.database import checkpoint_wal
from incident_reporting.core import throttle
from incident_reporting.photos import services as photo_services
from incident_reporting.reports.services import retention as report_retention

logger = logging.getLogger(__name__)

TRANSIENT_AGE = timedelta(hours=24)
ORPHAN_AGE = timedelta(hours=1)

Task = Callable[[datetime], int]


def purge_throttle_counters(now: datetime) -> int:
    """Throttle rows older than 24 hours (REQ-122)."""
    return throttle.purge_older_than(now - TRANSIENT_AGE)


def clear_expired_sessions(now: datetime) -> int:
    """Sessions past their expiry (drafts and staff sessions)."""
    deleted, _ = Session.objects.filter(expire_date__lt=now).delete()
    return deleted


def purge_staged_photos(now: datetime) -> int:
    """Staged photos not touched for 24 hours."""
    return photo_services.purge_staging(now - TRANSIENT_AGE)


def clear_submission_tokens(now: datetime) -> int:
    """Submission-token hashes older than 24 hours."""
    return report_retention.clear_old_submission_tokens(now - TRANSIENT_AGE)


def sweep_orphan_photos(now: datetime) -> int:
    """Stored photo files with no row (a failed delete after a commit), older than one hour."""
    return photo_services.sweep_orphans(now - ORPHAN_AGE)


def checkpoint(now: datetime) -> int:
    """Truncate the WAL so redacted or deleted text leaves the file. A busy result is retried at
    the next cycle. Returns 1 when the checkpoint was busy, else 0."""
    result = checkpoint_wal()
    if result is None:
        return 0
    level = logging.WARNING if result.busy else logging.INFO
    logger.log(
        level,
        "wal_checkpoint",
        extra={
            "event": "wal_checkpoint",
            "busy": result.busy,
            "log_frames": result.log_frames,
            "checkpointed_frames": result.checkpointed_frames,
        },
    )
    return result.busy


# Order matters: the checkpoint is last, after the deletions above it.
TASKS: tuple[tuple[str, Task], ...] = (
    ("throttle_purged", purge_throttle_counters),
    ("sessions_cleared", clear_expired_sessions),
    ("staging_purged", purge_staged_photos),
    ("tokens_cleared", clear_submission_tokens),
    ("orphans_swept", sweep_orphan_photos),
    ("checkpoint_busy", checkpoint),
)
