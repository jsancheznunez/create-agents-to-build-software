"""Approve, reject and photo decisions at the service level (STORY-021, STORY-022, ADR-012)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

import pytest

from incident_reporting import geo
from incident_reporting.photos.errors import PhotoNotFound
from incident_reporting.photos.models import Photo, PhotoDecision
from incident_reporting.reports.domain.enums import (
    ActorType,
    RejectionReason,
    ReportEventType,
    ReportStatus,
)
from incident_reporting.reports.errors import (
    ConcurrentChange,
    InvalidInput,
    PublishPreconditionFailed,
    ReportNotFound,
    TransitionNotAllowed,
)
from incident_reporting.reports.models import Report, ReportEvent
from incident_reporting.reports.services import moderation
from incident_reporting.reports.services.events import Actor, Expected
from incident_reporting.reports.signals import report_status_changed
from incident_reporting.staff.models import StaffUser
from tests.factories import NOW, make_photo, make_report, make_staff

pytestmark = pytest.mark.django_db

LATER = NOW + timedelta(hours=1)


def expected_of(report: Report) -> Expected:
    return Expected(ReportStatus(report.status), report.status_changed_at)


def actor_of(user: StaffUser) -> Actor:
    return Actor.staff(user)


def the_event(report: Report, kind: ReportEventType) -> ReportEvent:
    return ReportEvent.objects.filter(report=report, event_type=kind).get()


def no_map_point(**fields: Any) -> Report:
    return make_report(
        lat=None,
        lng=None,
        public_lat=None,
        public_lng=None,
        location_text="Near the park",
        **fields,
    )


# ---- approve --------------------------------------------------------------------------------


def test_story_021_ac1_approve_publishes_with_the_rounded_public_point_and_an_event() -> None:
    staff = make_staff(name="Dana Moderator")
    report = make_report(public_lat=None, public_lng=None)
    moderation.approve_report(
        report.pk, actor_of(staff), expected_of(report), "Thanks for reporting", now=LATER
    )
    report.refresh_from_db()
    assert report.status == ReportStatus.APPROVED
    assert report.published_at == LATER
    assert report.status_changed_at == LATER
    assert (report.public_lat, report.public_lng) == geo.round_public(report.lat, report.lng)
    assert report.public_lat == Decimal("25.762")
    event = the_event(report, ReportEventType.STATUS_CHANGED)
    assert (event.from_status, event.to_status) == ("SUBMITTED", "APPROVED")
    assert event.actor_type == ActorType.STAFF
    assert event.actor_id == staff.pk
    assert event.public_note == "Thanks for reporting"
    assert event.occurred_at == LATER


def test_story_021_ac4_approve_without_a_map_point_is_refused_and_changes_nothing() -> None:
    staff = make_staff()
    report = no_map_point()
    with pytest.raises(PublishPreconditionFailed) as refused:
        moderation.approve_report(report.pk, actor_of(staff), expected_of(report), now=LATER)
    assert refused.value.code == "no_map_point"
    report.refresh_from_db()
    assert report.status == ReportStatus.SUBMITTED
    assert not ReportEvent.objects.filter(report=report).exists()


def test_story_021_ac5_approve_with_an_undecided_photo_is_refused() -> None:
    staff = make_staff()
    report = make_report()
    make_photo(report, 1, decision=PhotoDecision.APPROVED)
    make_photo(report, 2, decision=PhotoDecision.PENDING)
    with pytest.raises(PublishPreconditionFailed) as refused:
        moderation.approve_report(report.pk, actor_of(staff), expected_of(report), now=LATER)
    assert refused.value.code == "photos_undecided"
    report.refresh_from_db()
    assert report.status == ReportStatus.SUBMITTED


def test_approve_with_every_photo_decided_works_whether_approved_or_hidden() -> None:
    staff = make_staff()
    report = make_report()
    make_photo(report, 1, decision=PhotoDecision.APPROVED)
    make_photo(report, 2, decision=PhotoDecision.HIDDEN)
    moderation.approve_report(report.pk, actor_of(staff), expected_of(report), now=LATER)
    report.refresh_from_db()
    assert report.status == ReportStatus.APPROVED


def test_the_database_check_is_mapped_to_the_map_point_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """If the exact point vanished between the check and the write, CHECK C3 still refuses."""
    staff = make_staff()
    report = make_report()
    monkeypatch.setattr(moderation.geo, "round_public", lambda lat, lng: (None, None))
    with pytest.raises(PublishPreconditionFailed) as refused:
        moderation.approve_report(report.pk, actor_of(staff), expected_of(report), now=LATER)
    assert refused.value.code == "no_map_point"
    report.refresh_from_db()
    assert report.status == ReportStatus.SUBMITTED
    assert not ReportEvent.objects.filter(report=report).exists()


def test_approve_refuses_a_note_over_500_characters() -> None:
    staff = make_staff()
    report = make_report()
    with pytest.raises(InvalidInput) as refused:
        moderation.approve_report(
            report.pk, actor_of(staff), expected_of(report), "x" * 501, now=LATER
        )
    assert refused.value.field == "public_note"


def test_approve_only_applies_to_a_submitted_report() -> None:
    staff = make_staff()
    report = make_report(status=ReportStatus.REJECTED)
    with pytest.raises(TransitionNotAllowed):
        moderation.approve_report(report.pk, actor_of(staff), expected_of(report), now=LATER)


def test_approve_an_unknown_report_is_not_found() -> None:
    staff = make_staff()
    with pytest.raises(ReportNotFound):
        moderation.approve_report(
            999999, actor_of(staff), Expected(ReportStatus.SUBMITTED, NOW), now=LATER
        )


def test_the_status_signal_is_sent_after_the_commit(
    django_capture_on_commit_callbacks: Callable[..., Any],
) -> None:
    received: list[dict[str, Any]] = []

    def receiver(sender: object, **kwargs: Any) -> None:
        received.append(kwargs)

    report_status_changed.connect(receiver)
    try:
        staff = make_staff()
        report = make_report()
        with django_capture_on_commit_callbacks(execute=False) as callbacks:
            moderation.approve_report(report.pk, actor_of(staff), expected_of(report), "ok")
        assert received == []  # nothing is sent while the transaction is open
        for callback in callbacks:
            callback()
    finally:
        report_status_changed.disconnect(receiver)
    assert len(received) == 1
    assert received[0]["report_id"] == report.pk
    assert received[0]["to_status"] == ReportStatus.APPROVED
    assert received[0]["from_status"] == ReportStatus.SUBMITTED
    assert received[0]["public_note"] == "ok"


# ---- concurrency ----------------------------------------------------------------------------


def test_story_020_ac4_the_second_decision_gets_the_first_actors_name_and_time() -> None:
    first, second = make_staff(name="Luis First"), make_staff(name="Mia Second")
    report = make_report()
    stale = expected_of(report)
    moderation.approve_report(report.pk, actor_of(first), stale, now=LATER)
    with pytest.raises(ConcurrentChange) as conflict:
        moderation.reject_report(
            report.pk, actor_of(second), stale, RejectionReason.SPAM, now=LATER + timedelta(hours=1)
        )
    assert conflict.value.decided_by == "Luis First"
    assert conflict.value.decided_at == LATER
    report.refresh_from_db()
    assert report.status == ReportStatus.APPROVED  # the first decision stands
    assert ReportEvent.objects.filter(event_type=ReportEventType.STATUS_CHANGED).count() == 1


def test_the_aba_case_gets_409_because_the_changed_at_moved_on() -> None:
    """Status left SUBMITTED and came back with a new ``status_changed_at``: a stale form fails."""
    staff = make_staff()
    report = make_report()
    stale = expected_of(report)
    Report.objects.filter(pk=report.pk).update(
        status=ReportStatus.REJECTED,
        rejection_reason="SPAM",
        status_changed_at=NOW + timedelta(minutes=1),
    )
    Report.objects.filter(pk=report.pk).update(
        status=ReportStatus.SUBMITTED,
        rejection_reason=None,
        status_changed_at=NOW + timedelta(minutes=2),
    )
    with pytest.raises(ConcurrentChange):
        moderation.approve_report(report.pk, actor_of(staff), stale, now=LATER)
    report.refresh_from_db()
    assert report.status == ReportStatus.SUBMITTED


def test_the_fallback_when_no_status_event_exists_names_the_system() -> None:
    staff = make_staff()
    report = make_report()
    stale = Expected(ReportStatus.APPROVED, NOW)
    with pytest.raises(ConcurrentChange) as conflict:
        moderation.reject_report(report.pk, actor_of(staff), stale, RejectionReason.SPAM)
    assert conflict.value.decided_by == "System"


# ---- reject ---------------------------------------------------------------------------------


def test_story_021_ac2_reject_records_the_reason_note_and_event() -> None:
    staff = make_staff()
    report = make_report()
    moderation.reject_report(
        report.pk,
        actor_of(staff),
        expected_of(report),
        RejectionReason.OUT_OF_AREA,
        public_note="Outside the county",
        now=LATER,
    )
    report.refresh_from_db()
    assert report.status == ReportStatus.REJECTED
    assert report.rejection_reason == RejectionReason.OUT_OF_AREA
    assert report.duplicate_of_id is None
    assert report.published_at is None
    event = the_event(report, ReportEventType.STATUS_CHANGED)
    assert event.to_status == ReportStatus.REJECTED
    assert event.reason_code == "OUT_OF_AREA"
    assert event.public_note == "Outside the county"


def test_story_021_ac2_reject_without_a_valid_reason_is_refused() -> None:
    staff = make_staff()
    report = make_report()
    with pytest.raises(InvalidInput) as refused:
        moderation.reject_report(
            report.pk,
            actor_of(staff),
            expected_of(report),
            "NOT_A_REASON",  # type: ignore[arg-type]
        )
    assert refused.value.field == "reason"
    report.refresh_from_db()
    assert report.status == ReportStatus.SUBMITTED


def test_story_021_ac3_a_duplicate_needs_the_reference_of_another_report() -> None:
    staff = make_staff()
    original = make_report(status=ReportStatus.APPROVED)
    report = make_report()
    moderation.reject_report(
        report.pk,
        actor_of(staff),
        expected_of(report),
        RejectionReason.DUPLICATE,
        duplicate_reference=original.reference.lower(),
        now=LATER,
    )
    report.refresh_from_db()
    assert report.duplicate_of_id == original.pk
    assert the_event(report, ReportEventType.STATUS_CHANGED).details == {
        "duplicate_of": original.pk
    }


@pytest.mark.parametrize("bad", [None, "", "not a reference", "ZZZZ-ZZZZ-ZZZZ", "2222-2222-2222"])
def test_story_021_ac3_a_duplicate_with_a_missing_or_unknown_reference_is_refused(
    bad: str | None,
) -> None:
    staff = make_staff()
    report = make_report()
    with pytest.raises(InvalidInput) as refused:
        moderation.reject_report(
            report.pk,
            actor_of(staff),
            expected_of(report),
            RejectionReason.DUPLICATE,
            duplicate_reference=bad,
        )
    assert refused.value.field == "duplicate_reference"
    report.refresh_from_db()
    assert report.status == ReportStatus.SUBMITTED


def test_a_report_cannot_be_the_duplicate_of_itself() -> None:
    staff = make_staff()
    report = make_report()
    with pytest.raises(InvalidInput):
        moderation.reject_report(
            report.pk,
            actor_of(staff),
            expected_of(report),
            RejectionReason.DUPLICATE,
            duplicate_reference=report.reference,
        )


def test_a_reference_is_ignored_unless_the_reason_is_duplicate() -> None:
    staff = make_staff()
    original = make_report(status=ReportStatus.APPROVED)
    report = make_report()
    moderation.reject_report(
        report.pk,
        actor_of(staff),
        expected_of(report),
        RejectionReason.SPAM,
        duplicate_reference=original.reference,
        now=LATER,
    )
    report.refresh_from_db()
    assert report.duplicate_of_id is None
    assert the_event(report, ReportEventType.STATUS_CHANGED).details is None


def test_reject_only_applies_to_a_submitted_report() -> None:
    staff = make_staff()
    report = make_report(status=ReportStatus.APPROVED)
    with pytest.raises(TransitionNotAllowed):
        moderation.reject_report(
            report.pk, actor_of(staff), expected_of(report), RejectionReason.SPAM
        )


# ---- photo decisions ------------------------------------------------------------------------


def test_story_022_ac1_approve_and_hide_a_photo_with_an_event_each() -> None:
    staff = make_staff()
    report = make_report()
    first, second = make_photo(report, 1), make_photo(report, 2)
    moderation.decide_photo(report.pk, first.pk, PhotoDecision.APPROVED, actor_of(staff), now=LATER)
    moderation.decide_photo(report.pk, second.pk, PhotoDecision.HIDDEN, actor_of(staff), now=LATER)
    first.refresh_from_db()
    second.refresh_from_db()
    assert (first.decision, second.decision) == ("APPROVED", "HIDDEN")
    assert first.decided_by_id == staff.pk
    assert first.decided_at == LATER
    approved = the_event(report, ReportEventType.PHOTO_APPROVED)
    hidden = the_event(report, ReportEventType.PHOTO_HIDDEN)
    assert approved.details == {"photo_position": 1}
    assert hidden.details == {"photo_position": 2}
    assert approved.actor_id == staff.pk


def test_story_022_ac3_a_photo_can_be_hidden_on_a_published_report_and_decided_again() -> None:
    staff = make_staff()
    report = make_report(status=ReportStatus.APPROVED)
    photo = make_photo(report, 1, decision=PhotoDecision.APPROVED)
    moderation.decide_photo(report.pk, photo.pk, PhotoDecision.HIDDEN, actor_of(staff))
    photo.refresh_from_db()
    assert photo.decision == PhotoDecision.HIDDEN
    moderation.decide_photo(report.pk, photo.pk, PhotoDecision.APPROVED, actor_of(staff))
    photo.refresh_from_db()
    assert photo.decision == PhotoDecision.APPROVED


def test_a_photo_of_another_report_changes_nothing() -> None:
    staff = make_staff()
    mine, other = make_report(), make_report()
    foreign = make_photo(other, 1)
    with pytest.raises(PhotoNotFound):
        moderation.decide_photo(mine.pk, foreign.pk, PhotoDecision.APPROVED, actor_of(staff))
    foreign.refresh_from_db()
    assert foreign.decision == PhotoDecision.PENDING
    assert not ReportEvent.objects.exists()


@pytest.mark.parametrize("decision", ["PENDING", "SOMETHING", ""])
def test_a_photo_can_only_be_approved_or_hidden(decision: str) -> None:
    staff = make_staff()
    report = make_report()
    photo = make_photo(report, 1)
    with pytest.raises(InvalidInput):
        moderation.decide_photo(report.pk, photo.pk, decision, actor_of(staff))  # type: ignore[arg-type]
    assert Photo.objects.get(pk=photo.pk).decision == PhotoDecision.PENDING


def test_a_photo_decision_for_an_unknown_report_is_not_found() -> None:
    staff = make_staff()
    with pytest.raises(ReportNotFound):
        moderation.decide_photo(424242, 1, PhotoDecision.APPROVED, actor_of(staff))


def test_the_clock_defaults_to_now() -> None:
    staff = make_staff()
    report = make_report()
    before = datetime.now(UTC)
    moderation.approve_report(report.pk, actor_of(staff), expected_of(report))
    report.refresh_from_db()
    assert report.status_changed_at >= before
