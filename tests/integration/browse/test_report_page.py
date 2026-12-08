"""The public report page (STORY-016 AC1-AC7, STORY-022 AC5, STORY-034 AC1)."""

from __future__ import annotations

import re
from datetime import date, timedelta

import pytest
from django.test import Client

from incident_reporting.photos.models import PhotoDecision
from incident_reporting.reports.domain.enums import (
    ActorType,
    ClosureReason,
    ReportEventType,
    ReportStatus,
)
from tests.factories import NOW, make_category, make_event, make_photo, make_report, make_staff

pytestmark = pytest.mark.django_db

DISCLAIMER = "Status describes follow-up by community moderators, not by the County."
NOT_AVAILABLE = "This report is not available."
FORBIDDEN_WORDS = re.compile(r"referred|forwarded|sent to the County", re.IGNORECASE)


def page(public_id: str, **headers: str) -> tuple[int, str]:
    response = Client().get(f"/reports/{public_id}", **headers)
    return response.status_code, response.content.decode()


def test_story_016_ac1_the_page_shows_the_moderated_content() -> None:
    report = make_report(
        status=ReportStatus.APPROVED,
        description="Broken light on the corner",
        location_text="Corner of Main and 5th",
        noticed_on=date(2026, 11, 30),
        submitted_at=NOW,
    )
    status, html = page(report.public_id)
    assert status == 200
    assert "Other non-emergency issue" in html
    assert "Open" in html
    assert "Broken light on the corner" in html
    assert "Corner of Main and 5th" in html
    assert "Dec 8, 2026" in html  # submitted
    assert "Nov 30, 2026" in html  # noticed on
    assert "25.762, -80.192" in html  # the rounded point, as text
    assert "Approximate location, rounded to about 100 m" in html
    assert 'id="report-map"' in html
    assert 'data-lat="25.762"' in html
    assert "/static/browse/report-map.js" in html
    assert "Back to all reports" in html


def test_sections_without_data_are_left_out() -> None:
    report = make_report(status=ReportStatus.APPROVED, location_text=None)
    _, html = page(report.public_id)
    assert "Noticed on" not in html
    assert "<h2>Photos</h2>" not in html
    assert "Location</dt>" not in html


def test_story_016_ac2_only_approved_photos_are_shown_with_alt_text() -> None:
    report = make_report(status=ReportStatus.APPROVED)
    approved = make_photo(report, 1, decision=PhotoDecision.APPROVED)
    make_photo(report, 2, decision=PhotoDecision.PENDING)
    hidden = make_photo(report, 3, decision=PhotoDecision.HIDDEN)
    _, html = page(report.public_id)
    assert f'src="/photos/{approved.public_id}"' in html
    assert 'alt="Photo 1 of 1 for Other non-emergency issue report"' in html
    assert hidden.public_id not in html
    assert html.count("<img ") == 1


def test_story_016_ac3_the_disclaimer_is_under_the_status_and_after_the_history_for_open() -> None:
    report = make_report(status=ReportStatus.IN_PROGRESS)
    _, html = page(report.public_id)
    assert html.count(DISCLAIMER) == 2
    assert html.index(DISCLAIMER) < html.index("Status history")


def test_story_016_ac3_a_resolved_report_has_no_disclaimer() -> None:
    report = make_report(status=ReportStatus.RESOLVED)
    _, html = page(report.public_id)
    assert DISCLAIMER not in html


def test_story_016_ac4_the_history_shows_dates_labels_and_public_notes_only() -> None:
    staff = make_staff(name="Hidden Staffer Name")
    report = make_report(status=ReportStatus.IN_PROGRESS)
    make_event(report, event_type=ReportEventType.SUBMITTED, actor_type=ActorType.REPORTER)
    make_event(
        report,
        occurred_at=NOW,
        event_type=ReportEventType.STATUS_CHANGED,
        actor_type=ActorType.STAFF,
        actor=staff,
        from_status="SUBMITTED",
        to_status="APPROVED",
        public_note="We published this report",
    )
    make_event(
        report,
        occurred_at=NOW + timedelta(days=1),
        event_type=ReportEventType.STATUS_CHANGED,
        actor_type=ActorType.STAFF,
        actor=staff,
        from_status="APPROVED",
        to_status="IN_PROGRESS",
    )
    make_event(
        report,
        occurred_at=NOW + timedelta(days=2),
        event_type=ReportEventType.STATUS_CHANGED,
        actor_type=ActorType.STAFF,
        actor=staff,
        from_status="IN_PROGRESS",
        to_status="REJECTED",  # never public
        reason_code="SPAM",
        public_note="rejection note must not show",
    )
    _, html = page(report.public_id)
    history = html[html.index("Status history") :]
    assert history.index("Open") < history.index("Being followed up")
    assert "Note: We published this report" in history
    assert "Hidden Staffer Name" not in html
    assert "rejection note must not show" not in html
    assert "Not published" not in html


def test_story_016_ac5_a_duplicate_links_to_the_original_with_its_current_label() -> None:
    original = make_report(status=ReportStatus.IN_PROGRESS)
    duplicate = make_report(
        status=ReportStatus.CLOSED,
        closure_reason=ClosureReason.DUPLICATE,
        duplicate_of=original,
    )
    _, html = page(duplicate.public_id)
    assert "Duplicate of" in html
    assert f'href="/reports/{original.public_id}"' in html
    assert "Being followed up</a>" in html  # the original's current label
    assert "Closed: duplicate" in html
    _, original_html = page(original.public_id)
    assert "1 duplicate report(s) linked" in original_html


def test_story_016_ac6_submitted_rejected_and_unknown_ids_all_give_the_same_404() -> None:
    submitted = make_report(status=ReportStatus.SUBMITTED, description="Secret awaiting text")
    rejected = make_report(status=ReportStatus.REJECTED, description="Secret rejected text")
    bodies = []
    for public_id in (submitted.public_id, rejected.public_id, "2222222222"):
        status, html = page(public_id)
        assert status == 404
        assert NOT_AVAILABLE in html
        assert "Secret" not in html
        bodies.append(html)
    # The same page for every case, apart from the language switch (CSRF token, requested path).
    lines = [
        {
            line
            for line in body.splitlines()
            if "csrfmiddlewaretoken" not in line and "next" not in line
        }
        for body in bodies
    ]
    assert lines[0] ^ lines[1] == set(), lines[0] ^ lines[1]
    assert lines[0] ^ lines[2] == set(), lines[0] ^ lines[2]


def test_a_malformed_public_id_does_not_match_the_route() -> None:
    assert Client().get("/reports/abc").status_code == 404
    assert Client().get("/reports/" + "0" * 10).status_code == 404  # 0 is not in the alphabet


def test_story_016_ac7_the_official_channel_closure_label_is_shown_without_forwarding_words() -> (
    None
):
    report = make_report(
        status=ReportStatus.CLOSED, closure_reason=ClosureReason.USE_OFFICIAL_CHANNEL
    )
    _, html = page(report.public_id)
    assert "Closed: please use the official County channel (311)" in html
    assert FORBIDDEN_WORDS.search(html) is None


@pytest.mark.parametrize("status", [s for s in ReportStatus if s not in {"SUBMITTED", "REJECTED"}])
def test_no_published_status_page_uses_forwarding_wording(status: ReportStatus) -> None:
    extra = {"closure_reason": ClosureReason.NOT_VERIFIED} if status == ReportStatus.CLOSED else {}
    report = make_report(status=status, **extra)
    _, html = page(report.public_id)
    assert FORBIDDEN_WORDS.search(html) is None


def test_story_034_ac1_an_anonymised_page_shows_no_location_text_and_the_removed_note() -> None:
    report = make_report(
        status=ReportStatus.APPROVED,
        lat=None,
        lng=None,
        location_text=None,
        anonymised_at=NOW,
    )
    make_photo(report, 1, decision=PhotoDecision.APPROVED)  # even a stray photo row is not shown
    _, html = page(report.public_id)
    assert "Photos removed after the retention period." in html
    assert "<img " not in html
    assert "Location</dt>" not in html
    assert "25.762, -80.192" in html  # the rounded point stays


def test_the_page_is_in_spanish_with_an_accept_language_header() -> None:
    report = make_report(status=ReportStatus.APPROVED)
    make_photo(report, 1, decision=PhotoDecision.APPROVED)
    _, html = page(report.public_id, HTTP_ACCEPT_LANGUAGE="es")
    assert "Volver a todos los reportes" in html
    assert "Ubicación aproximada, redondeada a unos 100 m" in html
    assert "Foto 1 de 1 del reporte de" in html
    assert "Abierto" in html
    assert "Descripción" in html


def test_the_not_available_page_is_in_spanish_too() -> None:
    _, html = page("2222222222", HTTP_ACCEPT_LANGUAGE="es")
    assert "Este reporte no está disponible." in html


def test_stored_xss_payloads_render_escaped_on_the_report_page() -> None:
    category = make_category(code="xss_page")
    category.translations.filter(lang="en").update(name='"><svg onload=alert(1)>')
    report = make_report(
        status=ReportStatus.APPROVED,
        category=category,
        description="<img src=x onerror=alert(1)> padding words here",
        location_text='"><svg onload=alert(2)> street',
    )
    make_event(
        report,
        event_type=ReportEventType.STATUS_CHANGED,
        to_status="APPROVED",
        public_note="<script>alert(3)</script>",
    )
    _, html = page(report.public_id)
    for raw in ("<img src=x onerror", "<svg onload", "<script>alert(3)"):
        assert raw not in html
    assert "&lt;img src=x onerror=alert(1)&gt;" in html
    assert "&lt;script&gt;alert(3)&lt;/script&gt;" in html


def test_the_page_has_the_tile_referrer_policy_and_is_read_only() -> None:
    report = make_report(status=ReportStatus.APPROVED)
    response = Client().get(f"/reports/{report.public_id}")
    assert response["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert Client().post(f"/reports/{report.public_id}", {}).status_code in {403, 405}
