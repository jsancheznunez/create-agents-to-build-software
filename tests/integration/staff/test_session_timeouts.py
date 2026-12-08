"""Idle (30 min) and absolute (12 h) session limits (STORY-019 AC5; SR-053; REQ-113)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import pytest
from django.test import Client

from incident_reporting.staff.models import StaffUser
from tests.integration.staff.conftest import PASSWORD, PROTECTED_PAGE, post_sign_in

pytestmark = pytest.mark.django_db
MakeUser = Callable[..., StaffUser]
START = datetime(2026, 12, 8, 15, 0, tzinfo=UTC)


@pytest.fixture
def signed_in(
    make_user: MakeUser, freeze_now: Callable[[datetime | None], Any]
) -> tuple[Client, Any]:
    clock = freeze_now(START)
    client = Client()
    post_sign_in(client, make_user().email, PASSWORD)
    return client, clock


def test_sr053_idle_29_minutes_is_fine_and_31_minutes_ends_the_session(
    signed_in: tuple[Client, Any],
) -> None:
    client, clock = signed_in
    clock.advance(minutes=29)
    assert client.get(PROTECTED_PAGE).status_code == 200
    clock.advance(minutes=31)
    response = client.get(PROTECTED_PAGE)
    assert response.status_code == 302
    assert response["Location"].startswith("/staff/sign-in?next=%2Fstaff%2Fpassword")
    assert client.get(PROTECTED_PAGE).status_code == 302  # the session is gone, not just refused


def test_story_019_ac5_the_person_is_told_why_and_returned_to_the_page(
    signed_in: tuple[Client, Any],
) -> None:
    client, clock = signed_in
    clock.advance(minutes=31)
    location = client.get(f"{PROTECTED_PAGE}?tab=1")["Location"]
    page = client.get(location)
    assert page.status_code == 200
    assert "You were signed out because you were inactive. Sign in to continue." in (
        page.content.decode()
    )
    assert 'value="/staff/password?tab=1"' in page.content.decode()


def test_each_staff_request_moves_the_idle_clock(signed_in: tuple[Client, Any]) -> None:
    client, clock = signed_in
    for _ in range(4):  # 4 x 25 minutes: past 30 minutes since sign-in, never idle that long
        clock.advance(minutes=25)
        assert client.get(PROTECTED_PAGE).status_code == 200


def test_sr053_the_absolute_limit_is_12_hours_whatever_the_activity(
    signed_in: tuple[Client, Any],
) -> None:
    client, clock = signed_in
    for _ in range(28):  # active every 25 minutes for 11 h 40 min
        clock.advance(minutes=25)
        assert client.get(PROTECTED_PAGE).status_code == 200
    clock.advance(minutes=19)  # 11 h 59 min since sign-in
    assert client.get(PROTECTED_PAGE).status_code == 200
    clock.advance(minutes=2)  # 12 h 01 min
    assert client.get(PROTECTED_PAGE).status_code == 302


def test_a_session_without_its_clocks_is_refused(signed_in: tuple[Client, Any]) -> None:
    client, _clock = signed_in
    session = client.session
    del session["auth_at"]
    session.save()
    assert client.get(PROTECTED_PAGE).status_code == 302


def test_the_sign_in_page_works_with_an_expired_session_cookie(
    signed_in: tuple[Client, Any],
) -> None:
    client, clock = signed_in
    clock.advance(minutes=45)
    first = client.get("/staff/sign-in")
    assert first.status_code == 302  # the dead session is flushed, with the inactivity message
    assert first["Location"].endswith("expired=1")
    assert client.get(first["Location"]).status_code == 200
