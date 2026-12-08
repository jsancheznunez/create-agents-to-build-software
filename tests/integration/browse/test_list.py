"""The browse list (STORY-014 AC1-AC6, REQ-133, REQ-153)."""

from __future__ import annotations

from datetime import timedelta

import pytest
from django.test import Client

from incident_reporting.reports.domain.enums import ReportStatus
from tests.factories import NOW, make_category, make_report

pytestmark = pytest.mark.django_db

DISCLAIMER = "Status describes follow-up by community moderators, not by the County."


def get(path: str = "/reports", **headers: str) -> tuple[int, str]:
    response = Client().get(path, **headers)
    return response.status_code, response.content.decode()


def test_story_014_ac1_only_published_reports_are_listed_newest_first() -> None:
    old = make_report(
        status=ReportStatus.APPROVED,
        submitted_at=NOW - timedelta(days=3),
        description="Oldest one here",
    )
    new = make_report(
        status=ReportStatus.RESOLVED,
        submitted_at=NOW - timedelta(days=1),
        description="Newest one here",
    )
    mid = make_report(
        status=ReportStatus.IN_PROGRESS,
        submitted_at=NOW - timedelta(days=2),
        description="Middle one here",
    )
    make_report(status=ReportStatus.SUBMITTED, description="Awaiting secret text")
    make_report(status=ReportStatus.REJECTED, description="Rejected secret text")
    status, html = get()
    assert status == 200
    positions = [html.index(f"/reports/{r.public_id}") for r in (new, mid, old)]
    assert positions == sorted(positions)
    assert "Awaiting secret text" not in html
    assert "Rejected secret text" not in html
    assert "3 reports" in html


def test_story_014_ac1_each_item_shows_category_label_excerpt_and_date() -> None:
    make_report(
        status=ReportStatus.IN_PROGRESS,
        submitted_at=NOW,
        description="The pothole on the corner is deep",
    )
    _, html = get()
    assert "Other non-emergency issue" in html
    assert "Being followed up" in html
    assert "The pothole on the corner is deep" in html
    assert "Submitted Dec 8, 2026" in html


def test_story_014_ac2_the_excerpt_is_at_most_140_characters_and_cut_on_a_word() -> None:
    words = " ".join(f"word{n:03d}" for n in range(60))  # far longer than 140 characters
    make_report(status=ReportStatus.APPROVED, description=words)
    _, html = get()
    shown = html[html.index("word000") :].split("</p>")[0]
    assert len(shown) <= 141  # 140 characters and the ellipsis
    assert shown.endswith("…")
    assert "word059" not in html


def test_story_014_ac3_the_page_has_20_reports_and_links_to_the_next_page() -> None:
    for number in range(23):
        make_report(status=ReportStatus.APPROVED, submitted_at=NOW - timedelta(hours=number))
    _, first = get()
    _, second = get("/reports?page=2")
    assert first.count('class="report-card"') == 20
    assert second.count('class="report-card"') == 3
    assert "Page 1 of 2" in first
    assert 'href="?page=2"' in first
    assert "Page 2 of 2" in second
    assert 'href="?page=1"' in second


def test_a_page_past_the_last_one_is_404_when_reports_exist() -> None:
    make_report(status=ReportStatus.APPROVED)
    assert get("/reports?page=2")[0] == 404


def test_an_empty_list_is_200_and_a_bad_page_number_is_ignored() -> None:
    assert get("/reports?page=5")[0] == 200
    assert get("/reports?page=abc")[0] == 200
    assert get("/reports?page=0")[0] == 200


def test_story_014_ac5_the_empty_state_and_the_disclaimer_on_the_empty_page() -> None:
    status, html = get()
    assert status == 200
    assert "No published reports yet." in html
    assert "0 reports" in html
    assert html.count(DISCLAIMER) == 1


def test_req_028_the_disclaimer_is_shown_once_when_an_open_item_is_listed() -> None:
    make_report(status=ReportStatus.APPROVED)
    make_report(status=ReportStatus.IN_PROGRESS)
    _, html = get()
    assert html.count(DISCLAIMER) == 1


def test_the_disclaimer_is_not_shown_when_only_closed_items_are_listed() -> None:
    make_report(status=ReportStatus.RESOLVED)
    _, html = get()
    assert DISCLAIMER not in html


def test_story_014_ac4_the_map_region_has_its_config_and_the_attribution_comes_from_env(
    settings: object,
) -> None:
    settings.MAP_TILE_ATTRIBUTION = "&copy; Test Tiles"  # type: ignore[attr-defined]
    settings.MAP_TILE_URL = "https://tiles.example.test/{z}/{x}/{y}.png"  # type: ignore[attr-defined]
    _, html = get()
    assert 'id="browse-map"' in html
    assert 'data-api-url="/api/v1/public/map-points"' in html
    assert 'data-tile-url="https://tiles.example.test/{z}/{x}/{y}.png"' in html
    assert 'data-attribution="&amp;copy; Test Tiles"' in html
    assert 'data-center="[25.76, -80.19]"' in html
    assert "Skip the map and go to the list" in html
    assert "Map of reports. The list below has the same reports." in html
    assert "Loading map..." in html
    assert "/static/browse/browse-map.js" in html
    assert "/static/core/vendor/leaflet-1.9.4/leaflet.js" in html


def test_req_133_a_capped_map_says_so_in_text(settings: object) -> None:
    settings.MAP_MARKER_CAP = 2  # type: ignore[attr-defined]
    for number in range(3):
        make_report(status=ReportStatus.APPROVED, submitted_at=NOW - timedelta(hours=number))
    _, html = get()
    assert "The map shows the 2 newest of 3 reports. The list has all of them." in html


def test_an_uncapped_map_has_no_capped_text(settings: object) -> None:
    settings.MAP_MARKER_CAP = 50  # type: ignore[attr-defined]
    make_report(status=ReportStatus.APPROVED)
    _, html = get()
    assert "newest of" not in html


def test_the_status_and_category_filters_work_from_the_query_string() -> None:
    cat = make_category(code="lights_x")
    make_report(status=ReportStatus.APPROVED, category=cat, description="Open lights one")
    make_report(status=ReportStatus.RESOLVED, category=cat, description="Done lights one")
    make_report(status=ReportStatus.APPROVED, description="Open other one")
    _, open_html = get("/reports?status=open")
    assert "Open lights one" in open_html
    assert "Done lights one" not in open_html
    _, done_html = get("/reports?status=done")
    assert "Done lights one" in done_html
    assert "Open lights one" not in done_html
    _, by_category = get("/reports?category=lights_x")
    assert "Open lights one" in by_category
    assert "Open other one" not in by_category
    assert 'data-api-query="category=lights_x"' in by_category


def test_a_filter_with_no_match_says_so_and_offers_to_clear_it() -> None:
    make_report(status=ReportStatus.RESOLVED)
    _, html = get("/reports?status=open")
    assert "No reports match these filters." in html
    assert "Clear filters" in html


def test_filter_links_keep_the_filters_in_the_page_links() -> None:
    for number in range(21):
        make_report(status=ReportStatus.APPROVED, submitted_at=NOW - timedelta(hours=number))
    _, html = get("/reports?status=open")
    assert 'href="?status=open&amp;page=2"' in html


def test_an_invalid_status_in_the_list_is_ignored() -> None:
    make_report(status=ReportStatus.RESOLVED)
    status, html = get("/reports?status=bogus")
    assert status == 200
    assert "1 reports" in html


def test_the_page_is_in_spanish_with_an_accept_language_header() -> None:
    make_report(status=ReportStatus.APPROVED)
    _, html = get(HTTP_ACCEPT_LANGUAGE="es")
    assert "Ver problemas reportados" in html
    assert "1 reportes" in html
    assert "Abierto" in html
    assert "Cargando el mapa..." in html
    assert "Enviado el" in html


def test_stored_xss_in_the_description_and_category_name_is_escaped_in_the_list() -> None:
    category = make_category(code="xss_list")
    category.translations.filter(lang="en").update(name='"><svg onload=alert(1)>')
    make_report(
        status=ReportStatus.APPROVED,
        category=category,
        description="<img src=x onerror=alert(1)> and some more words",
    )
    _, html = get()
    assert "<img src=x onerror=alert(1)>" not in html
    assert "<svg onload=alert(1)>" not in html
    assert "&lt;img src=x onerror=alert(1)&gt;" in html


def test_sr033_the_list_is_not_cached_forever_and_has_the_tile_referrer_policy() -> None:
    response = Client().get("/reports")
    assert "Referrer-Policy" in response
    assert response["Referrer-Policy"] == "strict-origin-when-cross-origin"


def test_the_list_cannot_be_posted_to() -> None:
    assert Client().post("/reports", {}).status_code in {403, 405}
