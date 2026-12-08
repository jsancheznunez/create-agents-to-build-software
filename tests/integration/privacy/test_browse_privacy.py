"""No private data on the browse pages or in the map-points JSON (SR-112, SR-113, REQ-121)."""

from __future__ import annotations

import json

import pytest
from django.test import Client

from incident_reporting.photos.models import PhotoDecision
from incident_reporting.reports.domain.enums import ReportStatus
from tests.factories import make_photo
from tests.support.privacy import PrivateData, assert_no_private_data, make_private_report

pytestmark = pytest.mark.django_db


@pytest.fixture
def private() -> PrivateData:
    return make_private_report()


@pytest.mark.parametrize("language", ["en", "es"])
def test_the_list_shows_no_private_data(private: PrivateData, language: str) -> None:
    response = Client().get("/reports", HTTP_ACCEPT_LANGUAGE=language)
    assert response.status_code == 200
    assert_no_private_data(response.content, private)
    # The published report itself is there: the page is not empty.
    assert private.published.public_id in response.content.decode()


@pytest.mark.parametrize("language", ["en", "es"])
def test_the_public_report_page_shows_no_private_data(private: PrivateData, language: str) -> None:
    response = Client().get(
        f"/reports/{private.published.public_id}", HTTP_ACCEPT_LANGUAGE=language
    )
    assert response.status_code == 200
    assert_no_private_data(response.content, private)
    html = response.content.decode()
    assert private.approved_photo.public_id in html  # an approved photo may be shown
    assert private.hidden_photo.public_id not in html


def test_the_map_points_json_shows_no_private_data(private: PrivateData) -> None:
    response = Client().get("/api/v1/public/map-points")
    assert response.status_code == 200
    assert_no_private_data(response.content, private)
    points = json.loads(response.content)["points"]
    assert [p["id"] for p in points] == [private.published.public_id]


@pytest.mark.parametrize("report_name", ["submitted", "rejected"])
def test_unpublished_reports_are_not_found_and_leak_nothing(
    private: PrivateData, report_name: str
) -> None:
    report = getattr(private, report_name)
    response = Client().get(f"/reports/{report.public_id}")
    assert response.status_code == 404
    assert_no_private_data(response.content, private)


def test_the_page_urls_and_json_never_contain_the_reference_or_the_integer_id(
    private: PrivateData,
) -> None:
    public_id = private.published.public_id
    pages = [
        Client().get("/reports").content,
        Client().get(f"/reports/{public_id}").content,
        Client().get("/api/v1/public/map-points").content,
    ]
    for content in pages:
        assert private.markers["reference"].encode() not in content.upper()
        assert f"/{private.markers['integer_report_id']}".encode() not in content


def test_a_pending_photo_is_not_on_the_report_page(private: PrivateData) -> None:
    pending = make_photo(private.published, 3, decision=PhotoDecision.PENDING)
    html = Client().get(f"/reports/{private.published.public_id}").content.decode()
    assert pending.public_id not in html


def test_a_report_that_is_no_longer_published_disappears_from_every_public_view(
    private: PrivateData,
) -> None:
    from incident_reporting.reports.models import Report

    Report.objects.filter(pk=private.published.pk).update(
        status=ReportStatus.REJECTED, rejection_reason="SPAM", published_at=None
    )
    assert Client().get(f"/reports/{private.published.public_id}").status_code == 404
    assert json.loads(Client().get("/api/v1/public/map-points").content)["total"] == 0
