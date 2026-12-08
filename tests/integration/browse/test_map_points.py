"""The map-points API against contract section 6 (STORY-014, REQ-123, REQ-133, SR-033)."""

from __future__ import annotations

import json
from datetime import timedelta
from decimal import Decimal

import pytest
from django.test import Client

from incident_reporting.reports.domain.enums import ReportStatus
from tests.factories import NOW, make_category, make_report

pytestmark = pytest.mark.django_db

URL = "/api/v1/public/map-points"
TOP_KEYS = {"total", "shown", "capped", "points"}
POINT_KEYS = {"id", "lat", "lng", "category", "status", "statusLabel", "submitted", "url"}
PUBLISHED_STATUSES = {"APPROVED", "IN_PROGRESS", "RESOLVED", "CLOSED"}


def fetch(query: str = "", **headers: str) -> dict[str, object]:
    response = Client().get(f"{URL}?{query}" if query else URL, **headers)
    assert response.status_code == 200
    return json.loads(response.content)  # type: ignore[no-any-return]


def test_the_response_matches_the_contract_with_no_extra_keys() -> None:
    report = make_report(status=ReportStatus.IN_PROGRESS, submitted_at=NOW)
    data = fetch()
    assert set(data) == TOP_KEYS
    assert (data["total"], data["shown"], data["capped"]) == (1, 1, False)
    point = data["points"][0]  # type: ignore[index]
    assert set(point) == POINT_KEYS
    assert point["id"] == report.public_id
    assert point["status"] == "IN_PROGRESS"
    assert point["statusLabel"] == "Being followed up"
    assert point["category"] == "Other non-emergency issue"
    assert point["submitted"] == "2026-12-08"
    assert point["url"] == f"/reports/{report.public_id}"
    assert isinstance(point["lat"], float)
    assert isinstance(point["lng"], float)
    assert point["status"] in PUBLISHED_STATUSES


def test_req_123_the_coordinates_are_the_rounded_point_never_the_exact_one() -> None:
    make_report(
        status=ReportStatus.APPROVED,
        lat=Decimal("25.761681"),
        lng=Decimal("-80.191788"),
        public_lat=Decimal("25.762"),
        public_lng=Decimal("-80.192"),
    )
    raw = Client().get(URL).content.decode()
    point = json.loads(raw)["points"][0]
    assert (point["lat"], point["lng"]) == (25.762, -80.192)
    assert "25.761681" not in raw
    assert "80.191788" not in raw


def test_only_published_reports_are_returned() -> None:
    make_report(status=ReportStatus.APPROVED)
    make_report(status=ReportStatus.SUBMITTED)
    make_report(status=ReportStatus.REJECTED)
    assert fetch()["total"] == 1


def test_req_133_the_list_is_capped_newest_first_and_reports_total_and_capped(
    settings: object,
) -> None:
    settings.MAP_MARKER_CAP = 2  # type: ignore[attr-defined]
    newest = make_report(status=ReportStatus.APPROVED, submitted_at=NOW)
    second = make_report(status=ReportStatus.APPROVED, submitted_at=NOW - timedelta(days=1))
    make_report(status=ReportStatus.APPROVED, submitted_at=NOW - timedelta(days=2))
    data = fetch()
    assert (data["total"], data["shown"], data["capped"]) == (3, 2, True)
    assert [p["id"] for p in data["points"]] == [newest.public_id, second.public_id]  # type: ignore[attr-defined,union-attr]


def test_an_empty_database_gives_an_empty_list() -> None:
    assert fetch() == {"total": 0, "shown": 0, "capped": False, "points": []}


def test_the_status_filter() -> None:
    make_report(status=ReportStatus.APPROVED)
    make_report(status=ReportStatus.IN_PROGRESS)
    make_report(status=ReportStatus.RESOLVED)
    assert fetch("status=open")["total"] == 2
    assert fetch("status=done")["total"] == 1
    assert fetch("status=all")["total"] == 3


def test_the_category_filter_is_repeatable_and_unknown_codes_are_ignored() -> None:
    a, b = make_category(code="cat_a1"), make_category(code="cat_b1")
    make_report(status=ReportStatus.APPROVED, category=a)
    make_report(status=ReportStatus.APPROVED, category=b)
    make_report(status=ReportStatus.APPROVED)
    assert fetch("category=cat_a1")["total"] == 1
    assert fetch("category=cat_a1&category=cat_b1")["total"] == 2
    assert fetch("category=no_such_code")["total"] == 3  # only unknown codes: no filter


@pytest.mark.parametrize(
    ("query", "field"),
    [
        ("status=bogus", "status"),
        ("status=OPEN", "status"),
        ("category=BAD CODE", "category"),
        ("category=a", "category"),
        ("category=" + "x" * 41, "category"),
    ],
)
def test_an_invalid_parameter_gets_a_400_problem_document(query: str, field: str) -> None:
    response = Client().get(f"{URL}?{query}")
    body = json.loads(response.content)
    assert response.status_code == 400
    assert response["Content-Type"] == "application/problem+json"
    assert body["type"] == "/problems/validation"
    assert body["status"] == 400
    assert body["errors"][0]["field"] == field
    assert "Traceback" not in response.content.decode()


def test_sr033_the_response_is_no_cache_and_has_the_baseline_headers() -> None:
    response = Client().get(URL)
    assert response["Cache-Control"] == "no-cache"
    assert response["X-Content-Type-Options"] == "nosniff"
    assert response["Content-Type"].startswith("application/json")
    assert "Access-Control-Allow-Origin" not in response


def test_the_labels_and_names_follow_the_request_language() -> None:
    make_report(status=ReportStatus.APPROVED)
    point = fetch(HTTP_ACCEPT_LANGUAGE="es")["points"][0]  # type: ignore[index]
    assert point["statusLabel"] == "Abierto"


def test_the_api_is_read_only() -> None:
    assert Client().post(URL, {}).status_code in {403, 405}


def test_stored_xss_in_the_category_name_is_returned_as_plain_json_text() -> None:
    category = make_category(code="xss_map")
    category.translations.filter(lang="en").update(name="<img src=x onerror=alert(1)>")
    make_report(status=ReportStatus.APPROVED, category=category)
    response = Client().get(URL)
    assert response["Content-Type"].startswith("application/json")  # never rendered as HTML
    assert json.loads(response.content)["points"][0]["category"] == "<img src=x onerror=alert(1)>"
