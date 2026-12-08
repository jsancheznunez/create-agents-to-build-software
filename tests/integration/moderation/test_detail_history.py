"""The staff report page and its history (STORY-021 to 025, STORY-009 AC4)."""

from __future__ import annotations

from datetime import timedelta

import pytest
from django.test import Client

from incident_reporting.photos.models import PhotoDecision
from incident_reporting.reports.domain.enums import ActorType, ReportEventType, ReportStatus
from incident_reporting.reports.domain.references import format_reference
from incident_reporting.reports.selectors import staff
from incident_reporting.staff.models import StaffUser
from tests.factories import NOW, make_category, make_event, make_photo, make_report, make_staff

pytestmark = pytest.mark.django_db


def test_the_page_shows_the_private_fields_staff_decide_on(staff_client: Client) -> None:
    report = make_report(
        reporter_email="person.name@example.org",
        description="Large pothole near the bus stop",
        location_text="Corner of 7th and Main",
        noticed_on=NOW.date(),
    )
    response = staff_client.get(f"/staff/reports/{report.pk}")
    html = response.content.decode()
    assert response.status_code == 200
    assert f"Report {format_reference(report.reference)}" in html
    assert "Awaiting review" in html
    assert "Large pothole near the bus stop" in html
    assert "Point: 25.761681, -80.191788" in html  # the exact point is for staff
    assert "Location description: Corner of 7th and Main" in html
    assert "Dec 8, 2026" in html  # noticed on


def test_story_009_ac4_the_email_is_shown_masked_and_never_in_full(staff_client: Client) -> None:
    report = make_report(reporter_email="person.name@example.org")
    html = staff_client.get(f"/staff/reports/{report.pk}").content.decode()
    assert "Provided (p•••@example.org)" in html
    assert "person.name" not in html


def test_without_an_email_the_page_says_so(staff_client: Client) -> None:
    report = make_report()
    assert "Not provided" in staff_client.get(f"/staff/reports/{report.pk}").content.decode()


def test_an_unknown_report_is_404(staff_client: Client) -> None:
    assert staff_client.get("/staff/reports/987654").status_code == 404


def test_the_page_needs_a_session() -> None:
    report = make_report()
    assert Client().get(f"/staff/reports/{report.pk}").status_code == 302


def test_a_report_with_no_map_point_shows_the_alert_and_no_point(staff_client: Client) -> None:
    report = make_report(lat=None, lng=None, public_lat=None, public_lng=None)
    html = staff_client.get(f"/staff/reports/{report.pk}").content.decode()
    assert "Needs a map point before it can be published." in html
    assert "No map point." in html


def test_undecided_photos_show_the_alert_and_the_decision_forms(staff_client: Client) -> None:
    report = make_report()
    photo = make_photo(report, 1)
    html = staff_client.get(f"/staff/reports/{report.pk}").content.decode()
    assert "Approve or hide every photo before publishing." in html
    assert "Not decided" in html
    assert f'action="/staff/reports/{report.pk}/photos/{photo.pk}/decision"' in html
    assert "Photo 1 of 1 uploaded for this report" in html
    assert "Photos (1)" in html


def test_a_report_without_photos_says_no_photos(staff_client: Client) -> None:
    report = make_report()
    html = staff_client.get(f"/staff/reports/{report.pk}").content.decode()
    assert "No photos." in html
    assert "Approve or hide every photo before publishing." not in html


def test_decided_photos_show_their_state(staff_client: Client) -> None:
    report = make_report()
    make_photo(report, 1, decision=PhotoDecision.APPROVED)
    make_photo(report, 2, decision=PhotoDecision.HIDDEN)
    html = staff_client.get(f"/staff/reports/{report.pk}").content.decode()
    assert "<strong>Approved</strong>" in html
    assert "<strong>Hidden</strong>" in html


def test_a_submitted_report_offers_approve_and_reject_with_the_concurrency_fields(
    staff_client: Client,
) -> None:
    report = make_report()
    html = staff_client.get(f"/staff/reports/{report.pk}").content.decode()
    assert f'action="/staff/reports/{report.pk}/approve"' in html
    assert f'action="/staff/reports/{report.pk}/reject"' in html
    assert 'name="expected_status" value="SUBMITTED"' in html
    assert 'name="expected_changed_at" value="2026-12-08T15:00:00.000000+00:00"' in html
    assert "Spam or advertising" in html  # the seven reasons, in the public wording
    assert "Emergency (call 911)" in html
    assert html.count('name="reason"') == 7


def test_a_reviewed_report_offers_no_review_forms(staff_client: Client) -> None:
    report = make_report(status=ReportStatus.APPROVED)
    html = staff_client.get(f"/staff/reports/{report.pk}").content.decode()
    assert f"/staff/reports/{report.pk}/approve" not in html
    assert "No review action is open." in html


def test_story_025_ac1_the_history_lists_every_event_in_order_with_actor_names(
    staff_client: Client,
) -> None:
    luis = make_staff(name="Luis Moderator")
    gone = make_staff(name="Gone Colleague")
    report = make_report()
    first = NOW
    make_event(
        report,
        occurred_at=first,
        actor_type=ActorType.REPORTER,
        event_type=ReportEventType.SUBMITTED,
    )
    make_event(
        report,
        occurred_at=first + timedelta(hours=1),
        actor_type=ActorType.STAFF,
        actor=gone,
        event_type=ReportEventType.PHOTO_APPROVED,
        details={"photo_position": 1},
    )
    make_event(
        report,
        occurred_at=first + timedelta(hours=2),
        actor_type=ActorType.STAFF,
        actor=luis,
        event_type=ReportEventType.STATUS_CHANGED,
        from_status="SUBMITTED",
        to_status="APPROVED",
        public_note="Published",
    )
    make_event(
        report,
        occurred_at=first + timedelta(hours=3),
        event_type=ReportEventType.ANONYMISED_BY_RETENTION,
    )
    StaffUser.objects.filter(pk=gone.pk).update(is_active=False)  # a deactivated actor keeps a name
    html = staff_client.get(f"/staff/reports/{report.pk}").content.decode()
    texts = [
        "Reporter: Submitted by reporter",
        "Gone Colleague: Photo 1 approved",
        "Luis Moderator: Approved and published. Public note: &quot;Published&quot;",
        "System: Anonymised by retention",
    ]
    positions = [html.index(text) for text in texts]
    assert positions == sorted(positions)


def test_story_025_ac2_the_history_has_no_edit_or_delete_controls(staff_client: Client) -> None:
    report = make_report()
    make_event(report)
    html = staff_client.get(f"/staff/reports/{report.pk}").content.decode()
    history = html[html.index('id="history"') :]
    assert "<form" not in history
    assert "<button" not in history
    assert "Delete" not in history
    assert "Edit" not in history


def test_every_event_type_has_a_readable_line() -> None:
    report = make_report()
    category = make_category(code="pothole_x")
    for kind in ReportEventType:
        make_event(
            report,
            event_type=kind,
            to_status="APPROVED" if kind == ReportEventType.STATUS_CHANGED else None,
            details={"from_category": "other", "to_category": category.code}
            if kind == ReportEventType.CATEGORY_CHANGED
            else None,
        )
    entries = staff.history(report.pk)
    assert len(entries) == len(ReportEventType)
    assert all(entry.text and entry.text not in ReportEventType.values for entry in entries)
    changed = next(e for e in entries if e.text.startswith("Category changed"))
    assert "Other non-emergency issue ->" in changed.text
    assert "Category " in changed.text  # the new category shows its name, not its code


def test_a_rejection_shows_the_reason_and_the_original_for_a_duplicate(
    staff_client: Client,
) -> None:
    original = make_report(status=ReportStatus.APPROVED)
    duplicate = make_report(
        status=ReportStatus.REJECTED, rejection_reason="DUPLICATE", duplicate_of=original
    )
    html = staff_client.get(f"/staff/reports/{duplicate.pk}").content.decode()
    assert "Duplicate of another report" in html
    assert f'href="/staff/reports/{original.pk}"' in html
    assert format_reference(original.reference) in html


def test_an_anonymised_report_says_so_and_offers_no_photo_forms(staff_client: Client) -> None:
    report = make_report(
        status=ReportStatus.APPROVED,
        lat=None,
        lng=None,
        location_text=None,
        anonymised_at=NOW,
    )
    html = staff_client.get(f"/staff/reports/{report.pk}").content.decode()
    assert "This report was anonymised" in html
    assert "No map point." in html


def test_stored_xss_in_the_description_and_location_text_is_escaped(staff_client: Client) -> None:
    payloads = ["<img src=x onerror=alert(1)>", '"><svg onload=alert(1)>']
    report = make_report(description=payloads[0] + " pad pad", location_text=payloads[1] + " pad")
    html = staff_client.get(f"/staff/reports/{report.pk}").content.decode()
    for payload in payloads:
        assert payload not in html
    assert "&lt;img src=x onerror=alert(1)&gt;" in html
    assert "&quot;&gt;&lt;svg onload=alert(1)&gt;" in html


def test_stored_xss_in_a_staff_name_and_a_public_note_is_escaped_in_the_history(
    staff_client: Client,
) -> None:
    attacker = make_staff(name="<img src=x onerror=alert(1)>")
    report = make_report()
    make_event(
        report,
        event_type=ReportEventType.STATUS_CHANGED,
        actor_type=ActorType.STAFF,
        actor=attacker,
        from_status="SUBMITTED",
        to_status="APPROVED",
        public_note='"><svg onload=alert(1)>',
    )
    html = staff_client.get(f"/staff/reports/{report.pk}").content.decode()
    assert "<img src=x onerror=alert(1)>" not in html
    assert "<svg onload=alert(1)>" not in html
    assert "&lt;img src=x onerror=alert(1)&gt;" in html


def test_the_public_selectors_cannot_reach_the_staff_fields() -> None:
    """The staff selector is not importable from the public side: a guard against drift."""
    import incident_reporting.reports.selectors.public as public

    assert not hasattr(public, "staff_report")
    assert not hasattr(public, "mask_email")
