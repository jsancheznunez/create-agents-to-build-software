"""Audit events: ``record_event`` and the actor types (STORY-025, ADR-012, WP-003)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from django.db import IntegrityError, transaction

from incident_reporting.reports.domain.enums import ActorType, ReportEventType, ReportStatus
from incident_reporting.reports.models import ReportEvent
from incident_reporting.reports.services.events import (
    DETAILS_ALLOWED_KEYS,
    Actor,
    Expected,
    record_event,
)
from incident_reporting.reports.signals import report_status_changed, report_submitted
from tests.factories import make_report, make_staff

pytestmark = pytest.mark.django_db

WHEN = datetime(2026, 12, 8, 16, 30, tzinfo=UTC)


def test_a_staff_event_records_who_what_and_when() -> None:
    report = make_report()
    staff = make_staff()
    record_event(
        report.pk,
        event_type=ReportEventType.STATUS_CHANGED,
        actor=Actor.staff(staff),
        now=WHEN,
        from_status=ReportStatus.SUBMITTED,
        to_status=ReportStatus.APPROVED,
        public_note="Published.",
        details={"duplicate_of": "ABCDEFGHJK", "photo_position": 2},
    )
    event = ReportEvent.objects.get()
    assert (event.actor_type, event.actor_id) == (ActorType.STAFF, staff.pk)
    assert event.occurred_at == WHEN
    assert (event.from_status, event.to_status) == ("SUBMITTED", "APPROVED")
    assert event.public_note == "Published."
    assert event.details == {"duplicate_of": "ABCDEFGHJK", "photo_position": 2}


def test_reporter_and_system_actors_have_no_staff_id() -> None:
    report = make_report()
    record_event(report.pk, event_type=ReportEventType.SUBMITTED, actor=Actor.reporter(), now=WHEN)
    record_event(
        report.pk,
        event_type=ReportEventType.ANONYMISED_BY_RETENTION,
        actor=Actor.system(),
        now=WHEN,
    )
    events = list(ReportEvent.objects.order_by("id"))
    assert [(e.actor_type, e.actor_id) for e in events] == [("REPORTER", None), ("SYSTEM", None)]
    assert all(e.details is None and e.public_note is None for e in events)


def test_an_unknown_details_key_is_refused_and_nothing_is_written() -> None:
    report = make_report()
    for key in ("note", "email", "lat", "description", "body", "old_text"):
        with pytest.raises(ValueError, match="not allowed"):
            record_event(
                report.pk,
                event_type=ReportEventType.DESCRIPTION_REDACTED,
                actor=Actor.system(),
                now=WHEN,
                details={"field": "description", key: "x"},
            )
    assert not ReportEvent.objects.exists()


def test_the_allow_list_is_exactly_the_data_model_list() -> None:
    assert {
        "from_category",
        "to_category",
        "photo_position",
        "duplicate_of",
        "assignee_id",
        "field",
    } == DETAILS_ALLOWED_KEYS


def test_a_redaction_event_names_the_field_and_never_the_text() -> None:
    report = make_report()
    record_event(
        report.pk,
        event_type=ReportEventType.DESCRIPTION_REDACTED,
        actor=Actor.staff(make_staff()),
        now=WHEN,
        details={"field": "description"},
    )
    assert ReportEvent.objects.get().details == {"field": "description"}


def test_an_empty_public_note_is_stored_as_null() -> None:
    report = make_report()
    record_event(
        report.pk,
        event_type=ReportEventType.SUBMITTED,
        actor=Actor.reporter(),
        now=WHEN,
        public_note="",
    )
    assert ReportEvent.objects.get().public_note is None


def test_a_staff_actor_needs_a_staff_id_and_others_must_not_have_one() -> None:
    with pytest.raises(ValueError, match="staff id"):
        Actor(ActorType.STAFF)
    with pytest.raises(ValueError, match="staff id"):
        Actor(ActorType.SYSTEM, staff_id=3)


def test_a_status_change_without_a_target_is_refused_by_the_database() -> None:
    report = make_report()
    with pytest.raises(IntegrityError), transaction.atomic():
        record_event(
            report.pk,
            event_type=ReportEventType.STATUS_CHANGED,
            actor=Actor.system(),
            now=WHEN,
        )


def test_events_are_append_only_through_the_database() -> None:
    report = make_report()
    record_event(report.pk, event_type=ReportEventType.SUBMITTED, actor=Actor.reporter(), now=WHEN)
    with pytest.raises(IntegrityError, match="append-only"), transaction.atomic():
        ReportEvent.objects.update(public_note="edited")


def test_expected_carries_the_status_and_changed_at() -> None:
    expected = Expected(ReportStatus.APPROVED, WHEN)
    assert (expected.status, expected.changed_at) == (ReportStatus.APPROVED, WHEN)


def test_the_two_domain_signals_deliver_their_keyword_arguments() -> None:
    received: list[dict[str, object]] = []

    def listener(sender: object, **kwargs: object) -> None:
        received.append(kwargs)

    report_submitted.connect(listener)
    report_status_changed.connect(listener)
    try:
        report_submitted.send(sender=None, report_id=1)
        report_status_changed.send(
            sender=None,
            report_id=1,
            from_status="SUBMITTED",
            to_status="APPROVED",
            public_note=None,
        )
    finally:
        report_submitted.disconnect(listener)
        report_status_changed.disconnect(listener)
    assert [k["report_id"] for k in received] == [1, 1]
    assert received[1]["to_status"] == "APPROVED"
