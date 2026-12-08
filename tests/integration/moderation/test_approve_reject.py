"""Approve and reject through the staff pages (STORY-021 AC1-AC6, SR-072, SR-073)."""

from __future__ import annotations

import pytest
from django.test import Client

from incident_reporting.photos.models import PhotoDecision
from incident_reporting.reports.domain.enums import ReportEventType, ReportStatus
from incident_reporting.reports.models import Report, ReportEvent
from incident_reporting.staff.models import StaffUser
from tests.factories import make_photo, make_report
from tests.integration.moderation.support import expected_fields, post, signed_in

pytestmark = pytest.mark.django_db


def approve(client: Client, report: Report, **extra: str) -> object:
    return post(client, f"/staff/reports/{report.pk}/approve", {**expected_fields(report), **extra})


def reject(client: Client, report: Report, **extra: str) -> object:
    return post(client, f"/staff/reports/{report.pk}/reject", {**expected_fields(report), **extra})


def test_story_021_ac1_approve_publishes_and_goes_back_to_the_queue_with_the_new_count(
    staff_client: Client, moderator: StaffUser
) -> None:
    report = make_report()
    make_report()  # another one still waits
    response = approve(staff_client, report, public_note="Thanks")
    assert response.status_code == 303  # type: ignore[attr-defined]
    assert response["Location"] == "/staff/queue"  # type: ignore[index]
    report.refresh_from_db()
    assert report.status == ReportStatus.APPROVED
    assert report.published_at is not None
    assert (str(report.public_lat), str(report.public_lng)) == ("25.762", "-80.192")
    event = ReportEvent.objects.get(report=report, event_type=ReportEventType.STATUS_CHANGED)
    assert event.actor_id == moderator.pk
    assert event.public_note == "Thanks"
    queue = staff_client.get("/staff/queue").content.decode()
    assert "Report published. 1 report waiting for review." in queue


def test_story_021_ac4_approve_without_a_map_point_gets_400_with_the_message(
    staff_client: Client,
) -> None:
    report = make_report(lat=None, lng=None, public_lat=None, public_lng=None)
    response = approve(staff_client, report)
    assert response.status_code == 400  # type: ignore[attr-defined]
    assert "Set a map point before publishing." in response.content.decode()  # type: ignore[attr-defined]
    report.refresh_from_db()
    assert report.status == ReportStatus.SUBMITTED


def test_story_021_ac5_approve_with_an_undecided_photo_gets_400_with_the_message(
    staff_client: Client,
) -> None:
    report = make_report()
    make_photo(report, 1)
    response = approve(staff_client, report)
    assert response.status_code == 400  # type: ignore[attr-defined]
    assert "Approve or hide every photo before publishing." in response.content.decode()  # type: ignore[attr-defined]
    report.refresh_from_db()
    assert report.status == ReportStatus.SUBMITTED


def test_approve_goes_through_once_every_photo_is_decided(staff_client: Client) -> None:
    report = make_report()
    make_photo(report, 1, decision=PhotoDecision.HIDDEN)
    assert approve(staff_client, report).status_code == 303  # type: ignore[attr-defined]


def test_story_021_ac2_reject_with_a_reason_records_it(
    staff_client: Client, moderator: StaffUser
) -> None:
    report = make_report()
    response = reject(staff_client, report, reason="OFFENSIVE", public_note="Not allowed")
    assert response.status_code == 303  # type: ignore[attr-defined]
    report.refresh_from_db()
    assert report.status == ReportStatus.REJECTED
    assert report.rejection_reason == "OFFENSIVE"
    event = ReportEvent.objects.get(report=report, event_type=ReportEventType.STATUS_CHANGED)
    assert (event.reason_code, event.actor_id) == ("OFFENSIVE", moderator.pk)
    queue = staff_client.get("/staff/queue").content.decode()
    assert "Report rejected." in queue


def test_story_021_ac2_reject_without_a_reason_gets_400_choose_a_reason(
    staff_client: Client,
) -> None:
    report = make_report()
    response = reject(staff_client, report, public_note="kept note")
    html = response.content.decode()  # type: ignore[attr-defined]
    assert response.status_code == 400  # type: ignore[attr-defined]
    assert "Choose a reason." in html
    assert "kept note" in html  # the entered values are kept
    report.refresh_from_db()
    assert report.status == ReportStatus.SUBMITTED


def test_story_021_ac2_an_invented_reason_is_refused(staff_client: Client) -> None:
    report = make_report()
    response = reject(staff_client, report, reason="BECAUSE_I_SAID_SO")
    assert response.status_code == 400  # type: ignore[attr-defined]
    report.refresh_from_db()
    assert report.status == ReportStatus.SUBMITTED


def test_story_021_ac3_a_duplicate_needs_the_reference_of_another_report(
    staff_client: Client,
) -> None:
    original = make_report(status=ReportStatus.APPROVED)
    report = make_report()
    missing = reject(staff_client, report, reason="DUPLICATE")
    assert missing.status_code == 400  # type: ignore[attr-defined]
    assert "Enter the reference of another published report." in missing.content.decode()  # type: ignore[attr-defined]
    unknown = reject(staff_client, report, reason="DUPLICATE", duplicate_reference="2222-2222-2222")
    assert unknown.status_code == 400  # type: ignore[attr-defined]
    own = reject(staff_client, report, reason="DUPLICATE", duplicate_reference=report.reference)
    assert own.status_code == 400  # type: ignore[attr-defined]
    ok = reject(staff_client, report, reason="DUPLICATE", duplicate_reference=original.reference)
    assert ok.status_code == 303  # type: ignore[attr-defined]
    report.refresh_from_db()
    assert report.duplicate_of_id == original.pk


def test_a_note_over_500_characters_is_refused(staff_client: Client) -> None:
    report = make_report()
    response = approve(staff_client, report, public_note="x" * 501)
    assert response.status_code == 400  # type: ignore[attr-defined]
    report.refresh_from_db()
    assert report.status == ReportStatus.SUBMITTED


def test_missing_or_garbled_concurrency_fields_are_refused(staff_client: Client) -> None:
    report = make_report()
    for data in ({}, {"expected_status": "SUBMITTED", "expected_changed_at": "yesterday"}):
        response = post(staff_client, f"/staff/reports/{report.pk}/approve", data)
        assert response.status_code == 400
    report.refresh_from_db()
    assert report.status == ReportStatus.SUBMITTED


def test_sr073_extra_fields_are_ignored(staff_client: Client, moderator: StaffUser) -> None:
    other = StaffUser.objects.create_user(email="other@example.org", name="Other Person")
    report = make_report()
    response = approve(
        staff_client,
        report,
        status="RESOLVED",
        actor=str(other.pk),
        actor_id=str(other.pk),
        published_at="2000-01-01T00:00:00Z",
        public_lat="1.000",
    )
    assert response.status_code == 303  # type: ignore[attr-defined]
    report.refresh_from_db()
    assert report.status == ReportStatus.APPROVED  # not RESOLVED
    assert str(report.public_lat) == "25.762"
    event = ReportEvent.objects.get(report=report, event_type=ReportEventType.STATUS_CHANGED)
    assert event.actor_id == moderator.pk  # never the form's value


def test_approve_and_reject_cannot_be_used_with_get(staff_client: Client) -> None:
    report = make_report()
    assert staff_client.get(f"/staff/reports/{report.pk}/approve").status_code == 405
    assert staff_client.get(f"/staff/reports/{report.pk}/reject").status_code == 405
    report.refresh_from_db()
    assert report.status == ReportStatus.SUBMITTED


def test_sr040_approve_without_a_csrf_token_is_refused(staff_client: Client) -> None:
    report = make_report()
    response = staff_client.post(f"/staff/reports/{report.pk}/approve", expected_fields(report))
    assert response.status_code == 403
    report.refresh_from_db()
    assert report.status == ReportStatus.SUBMITTED


def test_approving_an_unknown_report_is_404(staff_client: Client) -> None:
    data = {"expected_status": "SUBMITTED", "expected_changed_at": "2026-12-08T15:00:00+00:00"}
    assert post(staff_client, "/staff/reports/424242/approve", data).status_code == 404
    assert (
        post(staff_client, "/staff/reports/424242/reject", {**data, "reason": "SPAM"}).status_code
        == 404
    )


def test_sign_out_users_cannot_approve() -> None:
    report = make_report()
    response = Client().post(f"/staff/reports/{report.pk}/approve", expected_fields(report))
    assert response.status_code == 302
    report.refresh_from_db()
    assert report.status == ReportStatus.SUBMITTED


def test_a_moderator_and_an_administrator_can_both_review(administrator: StaffUser) -> None:
    report = make_report()
    assert approve(signed_in(administrator), report).status_code == 303  # type: ignore[attr-defined]


def test_stored_xss_in_the_note_is_escaped_when_the_form_is_shown_again(
    staff_client: Client,
) -> None:
    report = make_report()
    payload = "<script>alert(1)</script>"
    response = reject(staff_client, report, public_note=payload)  # no reason: 400, form shown again
    html = response.content.decode()  # type: ignore[attr-defined]
    assert payload not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
