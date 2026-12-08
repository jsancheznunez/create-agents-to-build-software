"""Steps 3 and 4 and the confirmation (STORY-007, 008, 010, 011, 017 AC3)."""

from __future__ import annotations

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client

from incident_reporting.reports.models import Report
from tests.integration.wizard.helpers import (
    DESCRIPTION,
    draft_of,
    post_details,
    reach_details,
    reach_review,
    text,
)
from tests.support.images import jpeg_bytes

pytestmark = pytest.mark.django_db


def _jpeg(name: str = "a.jpg") -> SimpleUploadedFile:
    return SimpleUploadedFile(name, jpeg_bytes(), content_type="image/jpeg")


def test_story_007_details_page_asks_for_description_date_and_photos(client: Client) -> None:
    reach_details(client)
    page = text(client.get("/report/details"))
    assert 'name="description"' in page
    assert 'name="noticed_on"' in page
    assert 'name="photos"' in page


def test_story_007_a_short_description_is_refused_and_kept(client: Client) -> None:
    reach_details(client)
    response = post_details(client, description="too short")
    assert response.status_code == 400
    assert "at least 10 characters" in text(response)
    assert "too short" in text(response)


def test_story_007_a_future_date_is_refused(client: Client) -> None:
    reach_details(client)
    response = post_details(client, noticed_on="2999-01-01")
    assert response.status_code == 400
    assert "cannot be in the future" in text(response)


def test_story_007_a_valid_description_goes_to_review(client: Client) -> None:
    reach_details(client)
    response = post_details(client, noticed_on="2024-01-02")
    assert response.status_code == 303
    assert response["Location"] == "/report/review"
    assert draft_of(client)["description"] == DESCRIPTION


def test_story_008_photos_are_staged_listed_and_can_be_removed(client: Client) -> None:
    reach_details(client)
    response = post_details(client, photos=[_jpeg("one.jpg"), _jpeg("two.jpg")])
    assert response.status_code == 303
    photos = draft_of(client)["photos"]
    assert len(photos) == 2
    thumb = client.get(f"/report/photos/{photos[0]['token']}")
    assert thumb.status_code == 200
    assert thumb["Content-Type"] == "image/jpeg"
    removed = client.post("/report/details", {"remove_photo": photos[0]["token"]})
    assert removed.status_code == 200
    assert len(draft_of(client)["photos"]) == 1


def test_story_008_a_fourth_photo_is_refused_but_the_first_three_are_kept(client: Client) -> None:
    reach_details(client)
    files = [_jpeg(f"p{n}.jpg") for n in range(4)]
    response = post_details(client, photos=files)
    assert response.status_code == 400
    assert "up to 3 photos" in text(response)
    assert len(draft_of(client)["photos"]) == 3


def test_story_008_a_file_that_is_not_an_image_is_refused(client: Client) -> None:
    reach_details(client)
    fake = SimpleUploadedFile("x.jpg", b"<html>not an image</html>", content_type="image/jpeg")
    response = post_details(client, photos=[fake])
    assert response.status_code == 400
    assert "not a JPEG, PNG or WebP" in text(response)
    assert draft_of(client)["photos"] == []


def test_sr096_another_session_cannot_fetch_a_draft_thumbnail(client: Client) -> None:
    reach_details(client)
    post_details(client, photos=[_jpeg()])
    token = draft_of(client)["photos"][0]["token"]
    assert Client().get(f"/report/photos/{token}").status_code == 404


def test_story_017_ac3_switching_language_keeps_the_entered_text(client: Client) -> None:
    reach_details(client)
    response = client.post(
        "/report/details", {"description": "keep this text", "switch_language": "es"}
    )
    assert response.status_code == 303
    assert draft_of(client)["description"] == "keep this text"


def test_story_010_review_shows_the_entered_values_with_change_links(client: Client) -> None:
    reach_review(client)
    page = text(client.get("/report/review"))
    assert DESCRIPTION in page
    assert 'href="/report/where"' in page
    assert 'href="/report/details"' in page
    assert 'name="website"' in page


def test_story_003_ac4_review_without_a_draft_goes_to_the_check(client: Client) -> None:
    response = client.get("/report/review")
    assert response.status_code == 303
    assert response["Location"] == "/report/check"


def test_story_010_submit_stores_the_report_with_photos_and_shows_the_reference(
    client: Client,
) -> None:
    reach_details(client)
    post_details(client, photos=[_jpeg()])
    response = client.post("/report/submit")
    assert response.status_code == 303
    assert response["Location"] == "/report/done"
    report = Report.objects.get()
    assert report.status == "SUBMITTED"
    assert report.photos.count() == 1  # type: ignore[attr-defined]
    page = text(client.get("/report/done"))
    assert "Your report was received" in page
    grouped = f"{report.reference[:4]}-{report.reference[4:8]}-{report.reference[8:]}"
    assert grouped in page or report.reference in page
    assert client.get("/report/done").status_code == 200  # a reload is harmless
    assert Report.objects.count() == 1
    assert "draft" not in client.session


def test_story_010_ac5_a_second_press_does_not_create_a_second_report(client: Client) -> None:
    reach_review(client)
    first = client.post("/report/submit")
    second = client.post("/report/submit")
    assert first["Location"] == second["Location"] == "/report/done"
    assert Report.objects.count() == 1


def test_story_011_ac1_a_filled_honeypot_gets_a_confirmation_but_no_report(
    client: Client,
) -> None:
    reach_review(client)
    response = client.post("/report/submit", {"website": "http://spam.example"})
    assert response["Location"] == "/report/done"
    assert Report.objects.count() == 0
    assert "Your report was received" in text(client.get("/report/done"))


def test_story_011_ac2_a_too_fast_submit_gets_a_confirmation_but_no_report(
    client: Client, settings: object
) -> None:
    settings.MIN_SUBMIT_SECONDS = 3600  # type: ignore[attr-defined]
    reach_review(client)
    response = client.post("/report/submit")
    assert response["Location"] == "/report/done"
    assert Report.objects.count() == 0


def test_story_011_submits_over_the_hourly_limit_are_refused(
    client: Client, settings: object
) -> None:
    settings.SUBMIT_LIMIT_PER_HOUR = 1  # type: ignore[attr-defined]
    reach_review(client)
    assert client.post("/report/submit").status_code == 303
    other = Client()
    reach_review(other)
    assert other.post("/report/submit").status_code == 429


def test_the_confirmation_without_a_submitted_report_goes_home(client: Client) -> None:
    response = client.get("/report/done")
    assert response.status_code == 303
    assert response["Location"] == "/"
