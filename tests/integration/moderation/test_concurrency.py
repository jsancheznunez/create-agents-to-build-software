"""Two moderators on the same report: the first decision stands (STORY-020 AC4, ADR-012)."""

from __future__ import annotations

from datetime import timedelta

import pytest

from incident_reporting.reports.domain.enums import ReportEventType, ReportStatus
from incident_reporting.reports.models import Report, ReportEvent
from incident_reporting.staff.models import StaffUser
from tests.factories import NOW, make_report, make_staff
from tests.integration.moderation.support import expected_fields, post, signed_in

pytestmark = pytest.mark.django_db


def test_story_020_ac4_the_second_moderator_gets_409_naming_the_first() -> None:
    luis = StaffUser.objects.create_user(email="luis@example.org", name="Luis Quintero")
    mia = StaffUser.objects.create_user(email="mia@example.org", name="Mia Torres")
    report = make_report()
    stale = expected_fields(report)  # both moderators opened the page in this state
    first, second = signed_in(luis), signed_in(mia)

    assert post(first, f"/staff/reports/{report.pk}/approve", stale).status_code == 303
    response = post(second, f"/staff/reports/{report.pk}/reject", {**stale, "reason": "SPAM"})

    html = response.content.decode()
    assert response.status_code == 409
    assert "This report was already reviewed by Luis Quintero at " in html
    assert " ET." in html
    report.refresh_from_db()
    assert report.status == ReportStatus.APPROVED  # unchanged by the second decision
    assert report.rejection_reason is None
    changes = ReportEvent.objects.filter(report=report, event_type=ReportEventType.STATUS_CHANGED)
    assert changes.count() == 1


def test_the_conflict_page_shows_the_report_as_it_is_now() -> None:
    luis = StaffUser.objects.create_user(email="luis@example.org", name="Luis Quintero")
    mia = StaffUser.objects.create_user(email="mia@example.org", name="Mia Torres")
    report = make_report()
    stale = expected_fields(report)
    post(signed_in(luis), f"/staff/reports/{report.pk}/reject", {**stale, "reason": "SPAM"})
    response = post(signed_in(mia), f"/staff/reports/{report.pk}/approve", stale)
    html = response.content.decode()
    assert response.status_code == 409
    assert "Not published" in html  # the fresh status, not the stale form
    assert f"/staff/reports/{report.pk}/approve" not in html  # no review action is open


def test_the_aba_case_is_refused_even_though_the_status_looks_the_same() -> None:
    staff = make_staff()
    report = make_report()
    stale = expected_fields(report)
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
    response = post(signed_in(staff), f"/staff/reports/{report.pk}/approve", stale)
    assert response.status_code == 409
    report.refresh_from_db()
    assert report.status == ReportStatus.SUBMITTED


def test_a_stale_photo_free_form_cannot_reject_an_already_rejected_report() -> None:
    staff = make_staff()
    report = make_report()
    stale = expected_fields(report)
    client = signed_in(staff)
    assert (
        post(client, f"/staff/reports/{report.pk}/reject", {**stale, "reason": "SPAM"}).status_code
        == 303
    )
    again = post(client, f"/staff/reports/{report.pk}/reject", {**stale, "reason": "OFFENSIVE"})
    assert again.status_code == 409
    report.refresh_from_db()
    assert report.rejection_reason == "SPAM"
