"""Look up a report by reference (STORY-012 AC1 to AC7, STORY-011 AC4; SR-080)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest
from django.test import Client

from incident_reporting.reports.domain.enums import (
    ActorType,
    ClosureReason,
    RejectionReason,
    ReportEventType,
    ReportStatus,
)
from incident_reporting.reports.domain.references import format_reference
from incident_reporting.reports.models import Report
from incident_reporting.reports.selectors import public
from tests.factories import make_event, make_report, make_staff

pytestmark = pytest.mark.django_db
DISCLAIMER = "Status describes follow-up by community moderators, not by the County."
SUBMITTED_AT = datetime(2026, 11, 20, 14, 0, tzinfo=UTC)


def look_up(reference: str, *, client: Client | None = None, language: str = "en") -> Any:
    client = client or Client()
    client.cookies["django_language"] = language
    return client.post("/lookup", {"reference": reference})


def make_published(status: ReportStatus = ReportStatus.APPROVED, **fields: Any) -> Report:
    report = make_report(status=status, submitted_at=SUBMITTED_AT, **fields)
    make_event(
        report,
        event_type=ReportEventType.STATUS_CHANGED,
        actor_type=ActorType.STAFF,
        actor=make_staff(),
        from_status=ReportStatus.SUBMITTED,
        to_status=status,
        reason_code=fields.get("closure_reason"),
        public_note="We have published this.",
    )
    return report


def test_story_012_ac1_a_submitted_report_shows_category_date_and_awaiting_review() -> None:
    report = make_report(description="SECRET-DESCRIPTION-xyz", location_text="SECRET-STREET")
    response = look_up(report.reference)
    html = response.content.decode()
    assert response.status_code == 200
    assert "Awaiting review" in html
    assert "A moderator has not reviewed this report yet. It is not public." in html
    assert "Category: Other" in html
    assert "Submitted: Dec 8, 2026" in html
    for private in ("SECRET-DESCRIPTION-xyz", "SECRET-STREET", "photo", "25.76"):
        assert private not in html


def test_story_012_ac2_a_published_report_shows_label_history_and_the_public_link() -> None:
    report = make_published(ReportStatus.APPROVED)
    html = look_up(report.reference).content.decode()
    assert "Open" in html
    assert "Status history" in html
    assert "Note: We have published this." in html
    assert f'href="/reports/{report.public_id}"' in html
    assert "View public report page" in html


def test_story_012_ac7_open_and_being_followed_up_carry_the_disclaimer() -> None:
    for status in (ReportStatus.APPROVED, ReportStatus.IN_PROGRESS):
        html = look_up(make_published(status).reference).content.decode()
        assert html.count(DISCLAIMER) == 1
        assert html.index(DISCLAIMER) < html.index("Status history")  # before the history


def test_story_012_ac7_resolved_and_closed_have_no_disclaimer() -> None:
    resolved = make_published(ReportStatus.RESOLVED)
    closed = make_published(ReportStatus.CLOSED, closure_reason=ClosureReason.USE_OFFICIAL_CHANNEL)
    assert DISCLAIMER not in look_up(resolved.reference).content.decode()
    closed_html = look_up(closed.reference).content.decode()
    assert DISCLAIMER not in closed_html
    assert "Closed: please use the official County channel (311)" in closed_html


def test_story_012_ac3_a_rejected_report_shows_not_published_and_the_reason() -> None:
    report = make_report(status=ReportStatus.REJECTED, rejection_reason=RejectionReason.SPAM)
    html = look_up(report.reference).content.decode()
    assert "Not published. Reason: Spam or advertising" in html
    assert "If this is an emergency, call 911." not in html


def test_story_012_ac3_an_emergency_rejection_adds_the_911_line() -> None:
    report = make_report(status=ReportStatus.REJECTED, rejection_reason=RejectionReason.EMERGENCY)
    html = look_up(report.reference).content.decode()
    assert "If this is an emergency, call 911." in html


def test_story_012_ac3_the_rejection_reason_is_in_the_selected_language() -> None:
    report = make_report(status=ReportStatus.REJECTED, rejection_reason=RejectionReason.SPAM)
    html = look_up(report.reference, language="es").content.decode()
    assert "No publicado. Motivo: Spam o publicidad" in html


def test_a_duplicate_rejection_links_to_the_original_only_when_it_is_published() -> None:
    original = make_published(ReportStatus.APPROVED)
    duplicate = make_report(
        status=ReportStatus.REJECTED,
        rejection_reason=RejectionReason.DUPLICATE,
        duplicate_of=original,
    )
    assert f'href="/reports/{original.public_id}"' in look_up(duplicate.reference).content.decode()
    hidden_original = make_report(status=ReportStatus.SUBMITTED)
    other = make_report(
        status=ReportStatus.REJECTED,
        rejection_reason=RejectionReason.DUPLICATE,
        duplicate_of=hidden_original,
    )
    assert f"/reports/{hidden_original.public_id}" not in look_up(other.reference).content.decode()


@pytest.mark.parametrize("reference", ["", "   "])
def test_story_012_empty_reference_is_a_400_with_the_empty_message(reference: str) -> None:
    response = look_up(reference)
    assert response.status_code == 400
    assert "Enter your reference number." in response.content.decode()


@pytest.mark.parametrize(
    "reference", ["ABCD-EFGH-JKLM", "x", "2222-2222-2222", "A" * 500, "O0I1-LLLL-0000"]
)
def test_story_012_ac4_unknown_or_malformed_gives_404_and_nothing_else(reference: str) -> None:
    make_report()
    response = look_up(reference)
    html = response.content.decode()
    assert response.status_code == 404
    assert "We could not find a report with this reference. Check it and try again." in html
    assert "Status history" not in html
    assert "Category:" not in html


def test_story_012_ac5_lower_case_spaces_and_dashes_are_accepted() -> None:
    report = make_report()
    ref = format_reference(report.reference)
    for typed in (report.reference.lower(), ref.lower(), f"  {ref.replace('-', ' ')}  ", ref):
        assert look_up(typed).status_code == 200


def test_story_012_ac6_a_deleted_report_gives_the_not_found_message() -> None:
    report = make_report()
    reference = report.reference
    report.delete()
    assert look_up(reference).status_code == 404


def test_the_reference_is_never_in_a_url_and_the_form_posts() -> None:
    report = make_report()
    client = Client()
    response = look_up(report.reference, client=client)
    assert 'method="post"' in response.content.decode()
    assert report.reference not in response.request["PATH_INFO"]
    assert report.reference not in response.request.get("QUERY_STRING", "")
    assert "Location" not in response.headers
    get_response = client.get("/lookup", {"reference": report.reference})
    assert "Report " + format_reference(report.reference) not in get_response.content.decode()


def test_sr032_sr033_the_result_page_has_no_referrer_and_no_store() -> None:
    response = look_up(make_report().reference)
    assert response["Referrer-Policy"] == "no-referrer"
    assert response["Cache-Control"] == "no-store"


def test_story_011_ac4_the_21st_lookup_in_10_minutes_gets_429() -> None:
    client = Client()
    codes = [look_up("ABCD-EFGH-JKLM", client=client).status_code for _ in range(21)]
    assert codes == [404] * 20 + [429]
    last = look_up("ABCD-EFGH-JKLM", client=client)
    assert "Too many lookups. Please try again in a few minutes." in last.content.decode()
    assert int(last["Retry-After"]) > 0


def test_sr080_a_throttled_lookup_never_reads_a_report(monkeypatch: pytest.MonkeyPatch) -> None:
    client = Client()
    for _ in range(20):
        look_up("ABCD-EFGH-JKLM", client=client)

    def fail(*args: object, **kwargs: object) -> None:
        raise AssertionError("the report must not be read for a throttled lookup")

    monkeypatch.setattr(public, "lookup", fail)
    assert look_up(make_report().reference, client=client).status_code == 429


def test_an_empty_post_is_not_counted_by_the_throttle() -> None:
    client = Client()
    for _ in range(25):
        assert look_up("", client=client).status_code == 400
    assert look_up("ABCD-EFGH-JKLM", client=client).status_code == 404


def test_the_lookup_form_is_accessible_and_has_no_captcha() -> None:
    html = Client().get("/lookup").content.decode()
    assert '<label for="id_reference">Reference number</label>' in html
    assert 'autocomplete="off"' in html
    assert 'spellcheck="false"' in html
    assert "Letters and numbers. Capitals, spaces and dashes do not matter." in html
    assert "captcha" not in html.lower()


def test_the_error_state_prefixes_the_title_and_keeps_the_input() -> None:
    html = look_up("ABCD-EFGH-JKLM").content.decode()
    assert "<title>Error: Look up a report" in html
    assert 'value="ABCD-EFGH-JKLM"' in html


def test_req_028_no_lookup_result_says_referred_forwarded_or_sent_to_the_county() -> None:
    references = [
        make_published(ReportStatus.APPROVED).reference,
        make_published(ReportStatus.RESOLVED).reference,
        make_report().reference,
        make_report(status=ReportStatus.REJECTED, rejection_reason=RejectionReason.SPAM).reference,
    ]
    for language in ("en", "es"):
        for reference in references:
            text = look_up(reference, language=language).content.decode().lower()
            for phrase in ("referred", "forwarded", "sent to the county", "enviado al condado"):
                assert phrase not in text


def test_story_017_the_lookup_page_and_a_result_are_fully_in_spanish() -> None:
    report = make_report()
    html = look_up(report.reference, language="es").content.decode()
    for text in (
        "Consultar un reporte",
        "Número de referencia",
        "En espera de revisión",
        "Un moderador aún no ha revisado este reporte. No es público.",
        "Categoría: ",
        "Enviado: ",
    ):
        assert text in html
    assert "Awaiting review" not in html
    assert "Category:" not in html
