"""Audit events (ADR-012, STORY-025). Every service that changes a report calls ``record_event``
inside its own ``transaction.atomic()``.

``details`` holds non-personal facts only: the allow-list below is enforced here and by a test.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING

from django.utils import timezone

from incident_reporting.reports.domain.enums import ActorType, ReportEventType, ReportStatus
from incident_reporting.reports.models import ReportEvent

if TYPE_CHECKING:
    from incident_reporting.staff.models import StaffUser

DETAILS_ALLOWED_KEYS = frozenset(
    {"from_category", "to_category", "photo_position", "duplicate_of", "assignee_id", "field"}
)


@dataclass(frozen=True, slots=True)
class Actor:
    """Who did it. Staff actors carry the staff id; the others never do."""

    type: ActorType
    staff_id: int | None = None

    def __post_init__(self) -> None:
        if (self.type == ActorType.STAFF) != (self.staff_id is not None):
            raise ValueError("a staff id is required for STAFF actors, and only for them")

    @classmethod
    def reporter(cls) -> Actor:
        return cls(ActorType.REPORTER)

    @classmethod
    def system(cls) -> Actor:
        return cls(ActorType.SYSTEM)

    @classmethod
    def staff(cls, user: StaffUser) -> Actor:
        return cls(ActorType.STAFF, user.pk)


@dataclass(frozen=True, slots=True)
class Expected:
    """The status and ``status_changed_at`` the form was rendered with (optimistic concurrency)."""

    status: ReportStatus
    changed_at: datetime


def record_event(
    report_id: int,
    *,
    event_type: ReportEventType,
    actor: Actor,
    now: datetime | None = None,
    from_status: ReportStatus | None = None,
    to_status: ReportStatus | None = None,
    reason_code: str | None = None,
    public_note: str | None = None,
    details: Mapping[str, str | int] | None = None,
) -> None:
    """Append one event. Raises ``ValueError`` for a ``details`` key outside the allow-list."""
    if details is not None:
        unknown = set(details) - DETAILS_ALLOWED_KEYS
        if unknown:
            raise ValueError(f"details key not allowed: {sorted(unknown)}")
    ReportEvent.objects.create(
        report_id=report_id,
        occurred_at=now or timezone.now(),
        actor_type=actor.type,
        actor_id=actor.staff_id,
        event_type=event_type,
        from_status=from_status,
        to_status=to_status,
        reason_code=reason_code,
        public_note=public_note or None,
        details=dict(details) if details else None,
    )
