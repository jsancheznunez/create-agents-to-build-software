"""Cancel and start over, the draft throttle, the 24-hour draft age and CSRF failures."""

from __future__ import annotations

from collections.abc import Callable

import pytest
from django.test import Client

from incident_reporting.photos import services as photo_services
from incident_reporting.photos import storage
from tests.conftest import FrozenClock
from tests.integration.wizard.helpers import (
    answer_no,
    draft_of,
    post_where,
    text,
)
from tests.support import images

pytestmark = pytest.mark.django_db


def test_cancel_with_nothing_entered_goes_straight_home(client: Client) -> None:
    client.get("/report/check")
    response = client.get("/report/cancel")
    assert response.status_code == 303
    assert response["Location"] == "/"


def test_cancel_without_any_report_goes_home(client: Client) -> None:
    assert client.get("/report/cancel")["Location"] == "/"


def test_cancel_with_content_asks_first_and_get_changes_nothing(client: Client) -> None:
    answer_no(client)
    post_where(client)
    response = client.get("/report/cancel")
    page = text(response)
    assert response.status_code == 200
    assert "Discard this report?" in page
    assert ">Discard</button>" in page
    assert 'href="/report/details"' in page  # "Keep editing" returns to the first open step
    assert "Keep editing" in page
    assert draft_of(client)["category"] == "pothole"  # SR-044: a GET never discards


def test_cancel_post_discards_the_draft_and_its_staged_photos(client: Client) -> None:
    answer_no(client)
    staged = photo_services.process_image_bytes(images.jpeg_bytes(), "one.jpg")
    session = client.session
    draft = session["draft"]
    draft["category"] = "pothole"
    draft["photos"] = [
        {"token": staged.token, "name": "one.jpg", "width": 64, "height": 48, "bytes": 1}
    ]
    session["draft"] = draft
    session.save()
    assert photo_services.staged_exists(staged.token)
    response = client.post("/report/cancel")
    assert response.status_code == 303
    assert response["Location"] == "/"
    assert client.session.get("draft") is None
    assert not photo_services.staged_exists(staged.token)
    assert list(storage.staged_files()) == []


def test_story_003_ac5_after_a_cancel_the_next_report_starts_with_the_check(
    client: Client,
) -> None:
    answer_no(client)
    post_where(client)
    client.post("/report/cancel")
    assert client.get("/report/where")["Location"] == "/report/check"


def test_sec_010_the_61st_new_draft_in_an_hour_from_one_network_is_refused(
    settings: object,
) -> None:
    settings.DRAFT_LIMIT_PER_HOUR = 2  # type: ignore[attr-defined]
    first, second, third = Client(), Client(), Client()
    assert first.get("/report/check").status_code == 200
    assert second.get("/report/check").status_code == 200
    response = third.get("/report/check")
    page = text(response)
    assert response.status_code == 429
    assert "Too many reports from your connection. Please try again later." in page
    assert third.session.get("draft") is None  # nothing was created
    assert 'name="answer"' not in page


def test_sec_010_a_second_visit_with_a_draft_is_not_a_new_draft(settings: object) -> None:
    settings.DRAFT_LIMIT_PER_HOUR = 1  # type: ignore[attr-defined]
    client = Client()
    for _ in range(3):
        assert client.get("/report/check").status_code == 200


def test_sec_010_answering_no_without_a_draft_is_counted_too(settings: object) -> None:
    settings.DRAFT_LIMIT_PER_HOUR = 1  # type: ignore[attr-defined]
    assert Client().get("/report/check").status_code == 200
    third = Client()
    assert third.post("/report/check", {"answer": "no"}).status_code == 429
    assert third.session.get("draft") is None


def test_sr056_a_draft_is_discarded_24_hours_after_its_creation_not_after_the_last_visit(
    client: Client, freeze_now: Callable[..., FrozenClock], settings: object
) -> None:
    settings.SESSION_SAVE_EVERY_REQUEST = True  # type: ignore[attr-defined]  # a sliding session
    clock = freeze_now()
    answer_no(client)
    assert post_where(client).status_code == 303
    created = draft_of(client)["created_at"]
    for _ in range(5):  # activity keeps the session alive, but not the draft
        clock.advance(hours=4, minutes=45)
        assert client.get("/report/where").status_code == 200
    assert draft_of(client)["created_at"] == created  # 23 h 45 after the start: kept
    clock.advance(hours=1)  # 24 h 45 after the start, and the session was saved an hour ago
    response = client.get("/report/where")
    assert response.status_code == 303
    assert response["Location"] == "/report/check"
    assert client.session.get("draft") is None


def test_sr056_the_draft_is_still_there_just_before_24_hours(
    client: Client, freeze_now: Callable[..., FrozenClock]
) -> None:
    clock = freeze_now()
    answer_no(client)
    clock.advance(hours=23, minutes=59)
    assert client.get("/report/where").status_code == 200
    clock.advance(minutes=2)
    assert client.get("/report/where").status_code == 303


def test_sr056_a_draft_older_than_24_hours_is_replaced_on_the_next_check(
    client: Client, freeze_now: Callable[..., FrozenClock]
) -> None:
    clock = freeze_now()
    client.get("/report/check")
    first = draft_of(client)
    clock.advance(hours=24, minutes=1)
    client.get("/report/check")
    second = draft_of(client)
    assert second["created_at"] != first["created_at"]
    assert second["submission_token"] != first["submission_token"]


def test_sr043_a_csrf_failure_on_a_step_keeps_the_draft(csrf_client: Client) -> None:
    csrf_client.get("/report/check")
    csrf_client.get("/report/check")
    token_free = csrf_client.post("/report/check", {"answer": "no"})
    assert token_free.status_code == 403
    assert "Go back and try again." in text(token_free)
    assert csrf_client.session.get("draft") is not None
    assert draft_of(csrf_client)["check_passed"] is False
