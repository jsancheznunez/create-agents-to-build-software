"""Session extension and the session warning (REQ-105; SR-041, SR-053)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from django.test import Client

from incident_reporting.staff.models import StaffUser
from tests.integration.staff.conftest import PASSWORD, PROTECTED_PAGE, csrf_token, post_sign_in

pytestmark = pytest.mark.django_db
MakeUser = Callable[..., StaffUser]
EXTEND = "/staff/session/extend"
START = datetime(2026, 12, 8, 15, 0, tzinfo=UTC)
STATIC = Path(__file__).resolve().parents[3] / "src/incident_reporting/staff/static/staff"


@pytest.fixture
def signed_in(
    make_user: MakeUser, freeze_now: Callable[[datetime | None], Any]
) -> tuple[Client, Any]:
    clock = freeze_now(START)
    client = Client()
    post_sign_in(client, make_user().email, PASSWORD)
    return client, clock


def test_extending_at_29_minutes_keeps_the_session_alive(signed_in: tuple[Client, Any]) -> None:
    client, clock = signed_in
    clock.advance(minutes=29)
    assert client.post(EXTEND).status_code == 204
    clock.advance(minutes=29)  # 58 minutes after sign-in, 29 after the extension
    assert client.get(PROTECTED_PAGE).status_code == 200


def test_sr053_extending_never_moves_the_absolute_limit(signed_in: tuple[Client, Any]) -> None:
    client, clock = signed_in
    auth_at = client.session["auth_at"]
    for _ in range(28):
        clock.advance(minutes=25)
        assert client.post(EXTEND).status_code == 204
    clock.advance(minutes=19)  # 11 h 59 min
    assert client.post(EXTEND).status_code == 204
    assert client.session["auth_at"] == auth_at
    clock.advance(minutes=2)  # 12 h 01 min, although the last extension was 2 minutes ago
    assert client.get(PROTECTED_PAGE).status_code == 302


def test_sr053_extending_past_12_hours_gives_a_401_problem(signed_in: tuple[Client, Any]) -> None:
    client, clock = signed_in
    for _ in range(29):
        clock.advance(minutes=25)
        client.post(EXTEND)
    response = client.post(EXTEND)
    assert response.status_code == 401
    assert response["Content-Type"] == "application/problem+json"
    assert response.json()["type"] == "/problems/not-authenticated"


def test_extending_after_the_idle_limit_gives_a_401_problem(signed_in: tuple[Client, Any]) -> None:
    client, clock = signed_in
    clock.advance(minutes=31)
    assert client.post(EXTEND).status_code == 401


def test_extend_needs_a_post(signed_in: tuple[Client, Any]) -> None:
    client, _clock = signed_in
    assert client.get(EXTEND).status_code == 405


def test_sr041_the_extend_call_uses_the_token_from_the_page_not_the_cookie(
    make_user: MakeUser,
) -> None:
    user = make_user()
    client = Client(enforce_csrf_checks=True)
    token = csrf_token(client.get("/staff/sign-in").content.decode())
    signed = client.post(
        "/staff/sign-in",
        {"email": user.email, "password": PASSWORD, "csrfmiddlewaretoken": token},
    )
    assert signed.status_code == 303
    page = client.get(PROTECTED_PAGE).content.decode()
    assert client.post(EXTEND).status_code == 403  # no token: refused
    assert client.post(EXTEND, headers={"X-CSRFToken": csrf_token(page)}).status_code == 204


def test_the_warning_box_is_on_staff_pages_with_the_idle_limit(
    signed_in: tuple[Client, Any],
) -> None:
    client, _clock = signed_in
    html = client.get(PROTECTED_PAGE).content.decode()
    assert 'id="session-warning"' in html
    assert 'data-idle-seconds="1800"' in html
    assert 'data-extend-url="/staff/session/extend"' in html
    assert "Stay signed in" in html
    assert "session-warning" not in Client().get("/staff/sign-in").content.decode()


def test_sr041_the_warning_script_reads_the_token_from_the_dom_only() -> None:
    script = (STATIC / "session-warning.js").read_text(encoding="utf-8")
    assert "X-CSRFToken" in script
    assert "input[name=csrfmiddlewaretoken]" in script
    for banned in ("document.cookie", "innerHTML", "outerHTML", "insertAdjacentHTML", "eval("):
        assert banned not in script
