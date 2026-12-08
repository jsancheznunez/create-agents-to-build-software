"""Moderation services: approve, reject and decide photos (contract 9.5, ADR-012, STORY-021/022).

Every service opens one ``transaction.atomic()`` and writes its event in it. The status changes use
optimistic concurrency: the form carries the status and ``status_changed_at`` it was rendered with,
and the write only happens while both are still current. Otherwise ``ConcurrentChange`` carries the
name and time of whoever acted first.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from django.db import IntegrityError, transaction
from django.utils import timezone

from incident_reporting import geo
from incident_reporting.photos import selectors as photo_selectors
from incident_reporting.photos import services as photo_services
from incident_reporting.photos.models import PhotoDecision
from incident_reporting.reports.domain import lifecycle
from incident_reporting.reports.domain.enums import (
    ActorType,
    RejectionReason,
    ReportEventType,
    ReportStatus,
)
from incident_reporting.reports.domain.references import normalise_reference
from incident_reporting.reports.domain.rules import PUBLIC_NOTE_MAX
from incident_reporting.reports.errors import (
    ConcurrentChange,
    InvalidInput,
    PublishPreconditionFailed,
    ReportLocked,
    ReportNotFound,
    TransitionNotAllowed,
)
from incident_reporting.reports.models import Report, ReportEvent
from incident_reporting.reports.services.events import Actor, Expected, record_event
from incident_reporting.reports.signals import report_status_changed

logger = logging.getLogger(__name__)

_DECISION_EVENTS = {
    PhotoDecision.APPROVED: ReportEventType.PHOTO_APPROVED,
    PhotoDecision.HIDDEN: ReportEventType.PHOTO_HIDDEN,
}
SYSTEM_NAME = "System"
REPORTER_NAME = "Reporter"


def _clean_note(public_note: str | None) -> str | None:
    note = (public_note or "").strip()
    if len(note) > PUBLIC_NOTE_MAX:
        raise InvalidInput("public_note", "too_long")
    return note or None


def latest_decision(report_id: int) -> tuple[str, datetime] | None:
    """Who made the most recent status change, and when: ``(name, time)``."""
    event = (
        ReportEvent.objects.filter(report_id=report_id, event_type=ReportEventType.STATUS_CHANGED)
        .order_by("-occurred_at", "-id")
        .values("actor_type", "actor__name", "occurred_at")
        .first()
    )
    if event is None:
        return None
    if event["actor_type"] == ActorType.STAFF and event["actor__name"]:
        name = str(event["actor__name"])
    elif event["actor_type"] == ActorType.REPORTER:
        name = REPORTER_NAME
    else:
        name = SYSTEM_NAME
    return name, event["occurred_at"]


def concurrent_change(report_id: int, fallback_time: datetime) -> ConcurrentChange:
    """The error for a stale form, naming who acted first."""
    decision = latest_decision(report_id)
    if decision is None:
        return ConcurrentChange(SYSTEM_NAME, fallback_time)
    return ConcurrentChange(*decision)


def _current_row(report_id: int, expected: Expected) -> dict[str, Any]:
    """The report's row, after proving that the form was rendered from its current state."""
    row = (
        Report.objects.filter(pk=report_id)
        .values("id", "status", "status_changed_at", "lat", "lng", "anonymised_at")
        .first()
    )
    if row is None:
        raise ReportNotFound
    if row["status"] != expected.status or row["status_changed_at"] != expected.changed_at:
        raise concurrent_change(report_id, row["status_changed_at"])
    return dict(row)


def _announce(
    report_id: int,
    from_status: ReportStatus,
    to_status: ReportStatus,
    public_note: str | None,
    actor: Actor,
) -> None:
    """Send the domain signal and write the log line, after the commit."""

    def send() -> None:
        report_status_changed.send(
            sender=Report,
            report_id=report_id,
            from_status=from_status,
            to_status=to_status,
            public_note=public_note,
        )
        logger.info(
            "report_status_changed",
            extra={
                "event": "report_status_changed",
                "report_id": report_id,
                "from_status": from_status.value,
                "to_status": to_status.value,
                "staff_id": actor.staff_id,
            },
        )

    transaction.on_commit(send)


def approve_report(
    report_id: int,
    actor: Actor,
    expected: Expected,
    public_note: str | None = None,
    *,
    now: datetime | None = None,
) -> None:
    """Publish a SUBMITTED report. Needs a map point and every photo decided (STORY-021 AC1)."""
    moment = now or timezone.now()
    note = _clean_note(public_note)
    with transaction.atomic():
        row = _current_row(report_id, expected)
        if expected.status != ReportStatus.SUBMITTED:
            raise TransitionNotAllowed(f"{expected.status} -> {ReportStatus.APPROVED}")
        lifecycle.check_transition(expected.status, ReportStatus.APPROVED)
        if row["lat"] is None or row["lng"] is None:
            raise PublishPreconditionFailed("no_map_point")
        if photo_selectors.undecided_count(report_id) > 0:
            raise PublishPreconditionFailed("photos_undecided")
        public_lat, public_lng = geo.round_public(row["lat"], row["lng"])
        try:
            with transaction.atomic():
                updated = Report.objects.filter(
                    pk=report_id,
                    status=expected.status,
                    status_changed_at=expected.changed_at,
                ).update(
                    status=ReportStatus.APPROVED,
                    public_lat=public_lat,
                    public_lng=public_lng,
                    published_at=moment,
                    status_changed_at=moment,
                    updated_at=moment,
                )
        except IntegrityError as error:  # CHECK C3: published needs a public point
            raise PublishPreconditionFailed("no_map_point") from error
        if not updated:
            raise concurrent_change(report_id, row["status_changed_at"])
        record_event(
            report_id,
            event_type=ReportEventType.STATUS_CHANGED,
            actor=actor,
            now=moment,
            from_status=expected.status,
            to_status=ReportStatus.APPROVED,
            public_note=note,
        )
        _announce(report_id, expected.status, ReportStatus.APPROVED, note, actor)


def _duplicate_target(report_id: int, duplicate_reference: str | None) -> int:
    """The id of the original a duplicate refers to: any existing report except itself."""
    normalised = normalise_reference(duplicate_reference or "")
    if normalised is None:
        raise InvalidInput("duplicate_reference", "duplicate_ref")
    original = Report.objects.filter(reference=normalised).values_list("id", flat=True).first()
    if original is None or original == report_id:
        raise InvalidInput("duplicate_reference", "duplicate_ref")
    return int(original)


def reject_report(
    report_id: int,
    actor: Actor,
    expected: Expected,
    reason: RejectionReason,
    duplicate_reference: str | None = None,
    public_note: str | None = None,
    *,
    now: datetime | None = None,
) -> None:
    """Refuse to publish a SUBMITTED report. A reason is required, and an original for DUPLICATE."""
    moment = now or timezone.now()
    note = _clean_note(public_note)
    try:
        reason = RejectionReason(reason)
    except ValueError as error:
        raise InvalidInput("reason", "required") from error
    with transaction.atomic():
        row = _current_row(report_id, expected)
        if expected.status != ReportStatus.SUBMITTED:
            raise TransitionNotAllowed(f"{expected.status} -> {ReportStatus.REJECTED}")
        lifecycle.check_transition(expected.status, ReportStatus.REJECTED)
        original_id = (
            _duplicate_target(report_id, duplicate_reference)
            if reason == RejectionReason.DUPLICATE
            else None
        )
        updated = Report.objects.filter(
            pk=report_id, status=expected.status, status_changed_at=expected.changed_at
        ).update(
            status=ReportStatus.REJECTED,
            rejection_reason=reason,
            duplicate_of_id=original_id,
            status_changed_at=moment,
            updated_at=moment,
        )
        if not updated:
            raise concurrent_change(report_id, row["status_changed_at"])
        record_event(
            report_id,
            event_type=ReportEventType.STATUS_CHANGED,
            actor=actor,
            now=moment,
            from_status=expected.status,
            to_status=ReportStatus.REJECTED,
            reason_code=reason.value,
            public_note=note,
            details={"duplicate_of": original_id} if original_id is not None else None,
        )
        _announce(report_id, expected.status, ReportStatus.REJECTED, note, actor)


def decide_photo(
    report_id: int,
    photo_id: int,
    decision: PhotoDecision,
    actor: Actor,
    *,
    now: datetime | None = None,
) -> None:
    """Approve or hide one photo. Takes effect at once, also on a published report (STORY-022).

    Raises ``PhotoNotFound`` when the photo belongs to another report: nothing changes (SR-072).
    """
    moment = now or timezone.now()
    try:
        decision = PhotoDecision(decision)
    except ValueError as error:
        raise InvalidInput("decision", "invalid") from error
    if decision not in _DECISION_EVENTS or actor.staff_id is None:
        raise InvalidInput("decision", "invalid")
    with transaction.atomic():
        report = Report.objects.filter(pk=report_id).values("anonymised_at").first()
        if report is None:
            raise ReportNotFound
        if report["anonymised_at"] is not None:
            raise ReportLocked
        position = photo_services.set_decision(
            report_id, photo_id, decision, actor.staff_id, moment
        )
        record_event(
            report_id,
            event_type=_DECISION_EVENTS[decision],
            actor=actor,
            now=moment,
            details={"photo_position": position},
        )
