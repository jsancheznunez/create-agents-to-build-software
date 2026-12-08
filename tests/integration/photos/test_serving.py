"""Photo serving: who may see which photo, with which headers (SR-033, SR-036, SR-110, SR-111)."""

from __future__ import annotations

import re
from collections.abc import Callable
from datetime import UTC, datetime

import pytest
from django.contrib.sessions.backends.db import SessionStore
from django.http import HttpResponse
from django.test import Client, RequestFactory

from incident_reporting.photos import views
from incident_reporting.photos.models import Photo, PhotoDecision
from incident_reporting.reports.domain.enums import PUBLISHED, ReportStatus
from incident_reporting.reports.models import Report
from incident_reporting.staff.models import StaffUser
from tests.factories import make_report
from tests.support import images

pytestmark = pytest.mark.django_db
StorePhoto = Callable[..., Photo]
NOW = datetime(2026, 12, 8, 15, 0, 0, tzinfo=UTC)
VARIABLE_PARTS = re.compile(rb'(name="csrfmiddlewaretoken" value|name="next" value)="[^"]*"')


def body(response: HttpResponse) -> bytes:
    if response.streaming:
        return b"".join(response.streaming_content)  # type: ignore[attr-defined]
    return response.content


def same_page(content: bytes) -> bytes:
    """The page without the CSRF token and the language switch's ``next`` (the requested path)."""
    return VARIABLE_PARTS.sub(b"", content)


def public_urls(photo: Photo) -> list[str]:
    return [f"/photos/{photo.public_id}", f"/photos/{photo.public_id}/thumb"]


@pytest.mark.parametrize("status", sorted(PUBLISHED))
def test_story_016_ac1_an_approved_photo_of_a_published_report_is_served(
    status: ReportStatus, store_photo: StorePhoto, client: Client
) -> None:
    photo = store_photo(make_report(status=status), PhotoDecision.APPROVED)
    for url in public_urls(photo):
        response = client.get(url)
        assert response.status_code == 200
        assert response["Content-Type"] == "image/jpeg"
        assert body(response).startswith(b"\xff\xd8")


def test_sr111_sr033_sr036_the_photo_headers(store_photo: StorePhoto, client: Client) -> None:
    photo = store_photo(make_report(status=ReportStatus.APPROVED), PhotoDecision.APPROVED)
    response = client.get(public_urls(photo)[0])
    assert response["Content-Disposition"] == "inline"
    assert response["X-Content-Type-Options"] == "nosniff"
    assert response["Cache-Control"] == "no-cache"
    assert response["Cross-Origin-Resource-Policy"] == "same-origin"
    assert "Access-Control-Allow-Origin" not in response


def test_story_022_ac5_the_served_photo_has_no_metadata(
    store_photo: StorePhoto, client: Client
) -> None:
    photo = store_photo(
        make_report(status=ReportStatus.APPROVED),
        PhotoDecision.APPROVED,
        data=images.jpeg_bytes(metadata=True),
    )
    for url in public_urls(photo):
        assert images.metadata_found(body(client.get(url))) == []


@pytest.mark.parametrize(
    ("status", "decision"),
    [
        (ReportStatus.APPROVED, PhotoDecision.PENDING),  # story 008 ac5: not before approval
        (ReportStatus.APPROVED, PhotoDecision.HIDDEN),  # story 022 ac2: hidden is never served
        (ReportStatus.SUBMITTED, PhotoDecision.APPROVED),  # the report is not published
        (ReportStatus.SUBMITTED, PhotoDecision.PENDING),
        (ReportStatus.REJECTED, PhotoDecision.APPROVED),
    ],
)
def test_sr110_a_photo_that_is_not_allowed_gives_the_same_404_as_an_unknown_one(
    status: ReportStatus, decision: PhotoDecision, store_photo: StorePhoto, client: Client
) -> None:
    photo = store_photo(make_report(status=status), decision)
    unknown = client.get("/photos/" + "Z" * 22)
    assert unknown.status_code == 404
    for url in public_urls(photo):
        response = client.get(url)
        assert response.status_code == 404
        assert same_page(response.content) == same_page(unknown.content)
        assert "Cache-Control" in response
        assert response["Content-Type"].startswith("text/html")


def test_sr110_an_anonymised_report_no_longer_serves_its_photos(
    store_photo: StorePhoto, client: Client
) -> None:
    report = make_report(status=ReportStatus.APPROVED)
    photo = store_photo(report, PhotoDecision.APPROVED)
    assert client.get(public_urls(photo)[0]).status_code == 200
    Report.objects.filter(pk=report.pk).update(
        anonymised_at=NOW, lat=None, lng=None, location_text=None
    )
    for url in public_urls(photo):
        assert client.get(url).status_code == 404


def test_story_022_ac3_hiding_a_published_photo_takes_effect_on_the_next_request(
    store_photo: StorePhoto, client: Client
) -> None:
    photo = store_photo(make_report(status=ReportStatus.APPROVED), PhotoDecision.APPROVED)
    url = public_urls(photo)[0]
    first = client.get(url)
    assert first.status_code == 200
    conditional = {
        "headers": {
            "If-None-Match": first.get("ETag", '"anything"'),
            "If-Modified-Since": "Wed, 01 Jan 2031 00:00:00 GMT",
        }
    }
    assert client.get(url, **conditional).status_code in {200, 304}
    Photo.objects.filter(pk=photo.pk).update(decision=PhotoDecision.HIDDEN)
    assert client.get(url).status_code == 404
    assert client.get(url, **conditional).status_code == 404  # the check comes before any 304


def test_a_missing_file_is_the_same_404(store_photo: StorePhoto, client: Client) -> None:
    photo = store_photo(make_report(status=ReportStatus.APPROVED), PhotoDecision.APPROVED)
    from incident_reporting.photos import storage

    storage.path_for_key(photo.storage_key).unlink()
    assert client.get(public_urls(photo)[0]).status_code == 404


def test_the_public_routes_accept_only_get_and_head(
    store_photo: StorePhoto, client: Client
) -> None:
    photo = store_photo(make_report(status=ReportStatus.APPROVED), PhotoDecision.APPROVED)
    assert client.head(public_urls(photo)[0]).status_code == 200
    assert client.post(public_urls(photo)[0]).status_code in {403, 405}


@pytest.mark.parametrize("path", ["/photos/short", "/photos/" + "a" * 23, "/photos/../x"])
def test_sr097_a_malformed_photo_id_does_not_match_the_route(path: str, client: Client) -> None:
    assert client.get(path).status_code == 404


def staff_request(user: StaffUser) -> RequestFactory:
    factory = RequestFactory()
    request = factory.get("/staff/photos/1")
    request.user = user
    request.session = SessionStore()
    return request  # type: ignore[return-value]


@pytest.mark.parametrize("url_name", ["photos:staff", "photos:staff_thumb"])
def test_story_022_ac1_staff_routes_need_a_session(
    url_name: str, store_photo: StorePhoto, client: Client
) -> None:
    from django.urls import reverse

    photo = store_photo(make_report(), PhotoDecision.PENDING)
    response = client.get(reverse(url_name, kwargs={"photo_id": photo.pk}))
    assert response.status_code == 302
    assert response["Location"].startswith("/staff/sign-in")


@pytest.mark.parametrize("decision", [PhotoDecision.PENDING, PhotoDecision.HIDDEN])
def test_story_022_ac1_staff_see_photos_that_are_not_public(
    decision: PhotoDecision, store_photo: StorePhoto, moderator: StaffUser
) -> None:
    photo = store_photo(make_report(), decision)  # a SUBMITTED report
    for view, thumb in ((views.staff_photo, False), (views.staff_thumb, True)):
        request = staff_request(moderator)
        response = view(request, photo_id=photo.pk)
        assert response.status_code == 200
        assert response["Cache-Control"] == "no-store"
        assert response["Content-Type"] == "image/jpeg"
        assert response["Cross-Origin-Resource-Policy"] == "same-origin"
        assert body(response).startswith(b"\xff\xd8"), thumb


def test_a_staff_request_for_an_unknown_photo_is_404(moderator: StaffUser) -> None:
    from django.http import Http404

    with pytest.raises(Http404):
        views.staff_photo(staff_request(moderator), photo_id=999999)
