"""The review queue (STORY-020 AC1-AC4)."""

from __future__ import annotations

from datetime import timedelta

import pytest
from django.test import Client
from django.utils import timezone

from incident_reporting.reports.domain.enums import ReportStatus
from incident_reporting.reports.domain.references import format_reference
from incident_reporting.reports.selectors import staff
from tests.factories import make_category, make_photo, make_report

pytestmark = pytest.mark.django_db


def test_story_020_ac1_the_queue_lists_waiting_reports_oldest_first(staff_client: Client) -> None:
    now = timezone.now()
    newest = make_report(submitted_at=now - timedelta(days=1))
    oldest = make_report(submitted_at=now - timedelta(days=5))
    middle = make_report(submitted_at=now - timedelta(days=3))
    html = staff_client.get("/staff/queue").content.decode()
    positions = [html.index(format_reference(r.reference)) for r in (oldest, middle, newest)]
    assert positions == sorted(positions)
    assert "(3 waiting)" in html


def test_story_020_ac1_each_row_shows_reference_category_date_time_age_and_photo_count(
    staff_client: Client,
) -> None:
    submitted = timezone.now() - timedelta(days=5, hours=1)
    report = make_report(submitted_at=submitted)
    make_photo(report, 1)
    make_photo(report, 2)
    response = staff_client.get("/staff/queue")
    html = response.content.decode()
    assert response.status_code == 200
    assert f'href="/staff/reports/{report.pk}"' in html
    assert format_reference(report.reference) in html
    assert "5 days" in html
    assert " ET" in html  # date and time of submission, in the local zone
    assert "<td>Other non-emergency issue</td>" in html  # the fallback category
    row = html[html.index(format_reference(report.reference)) :].split("</tr>")[0]
    assert "<td>2</td>" in row


def test_the_age_of_a_report_submitted_today_reads_today(staff_client: Client) -> None:
    make_report(submitted_at=timezone.now())
    assert "Today" in staff_client.get("/staff/queue").content.decode()


def test_story_020_ac2_an_empty_queue_says_so(staff_client: Client) -> None:
    html = staff_client.get("/staff/queue").content.decode()
    assert "No reports waiting for review." in html
    assert "(0 waiting)" in html


def test_only_reports_awaiting_review_are_listed(staff_client: Client) -> None:
    waiting = make_report()
    for status in (ReportStatus.APPROVED, ReportStatus.REJECTED, ReportStatus.RESOLVED):
        make_report(status=status)
    html = staff_client.get("/staff/queue").content.decode()
    assert html.count('href="/staff/reports/') == 1
    assert format_reference(waiting.reference) in html


def test_the_queue_is_paged_at_25_rows(staff_client: Client) -> None:
    base = timezone.now() - timedelta(days=100)
    for number in range(27):
        make_report(submitted_at=base + timedelta(hours=number))
    first = staff_client.get("/staff/queue").content.decode()
    second = staff_client.get("/staff/queue?page=2").content.decode()
    assert first.count('href="/staff/reports/') == 25
    assert second.count('href="/staff/reports/') == 2
    assert "Page 1 of 2" in first
    assert "(27 waiting)" in first


def test_a_bad_page_number_shows_the_first_page(staff_client: Client) -> None:
    make_report()
    assert staff_client.get("/staff/queue?page=abc").status_code == 200
    assert staff_client.get("/staff/queue?page=99").status_code == 200


def test_queue_count_matches_the_selector() -> None:
    make_report()
    make_report()
    make_report(status=ReportStatus.APPROVED)
    assert staff.queue_count() == 2


def test_story_020_ac6_the_queue_needs_a_session() -> None:
    response = Client().get("/staff/queue")
    assert response.status_code == 302
    assert response["Location"].startswith("/staff/sign-in")


def test_stored_xss_in_a_category_name_is_escaped_on_the_queue(staff_client: Client) -> None:
    category = make_category(code="xss_cat")
    category.translations.filter(lang="en").update(name="<img src=x onerror=alert(1)>")
    make_report(category=category)
    html = staff_client.get("/staff/queue").content.decode()
    assert "<img src=x onerror=alert(1)>" not in html
    assert "&lt;img src=x onerror=alert(1)&gt;" in html


def test_the_queue_page_has_no_stub_marker(staff_client: Client) -> None:
    assert b"Not built yet" not in staff_client.get("/staff/queue").content
