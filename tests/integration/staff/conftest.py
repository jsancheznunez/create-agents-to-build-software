"""Fixtures for the staff sign-in and account tests (WP-010, WP-011)."""

from __future__ import annotations

import re
from collections.abc import Callable

import pytest
from django.http import HttpResponse
from django.test import Client

from incident_reporting.staff.models import StaffRole, StaffUser

PASSWORD = "correct horse battery 9"
NEW_PASSWORD = "another long passphrase 7"
GENERIC_ERROR = "Email or password is incorrect."
LOCKED_ERROR = "Too many attempts. Try again later."
SIGN_IN = "/staff/sign-in"
PROTECTED_PAGE = "/staff/password"
TOKEN_RE = re.compile(r'name="csrfmiddlewaretoken" value="([^"]+)"')


@pytest.fixture
def make_user(db: None) -> Callable[..., StaffUser]:
    """Create an account that can sign in with ``PASSWORD``."""
    counter = 0

    def create(
        role: str = StaffRole.MODERATOR, email: str | None = None, name: str | None = None
    ) -> StaffUser:
        nonlocal counter
        counter += 1
        return StaffUser.objects.create_user(
            email=email or f"person{counter}@example.org",
            name=name or f"Person {counter}",
            password=PASSWORD,
            role=role,
        )

    return create


def post_sign_in(
    client: Client, email: str, password: str, *, network: str = "10.0.0.1", **extra: str
) -> HttpResponse:
    """POST the sign-in form from a given network address."""
    data = {"email": email, "password": password, **extra}
    return client.post(SIGN_IN, data, REMOTE_ADDR=network)


def message_of(response: HttpResponse) -> str:
    """Which sign-in message the page shows: ``invalid``, ``locked`` or ``none``."""
    html = response.content.decode()
    if GENERIC_ERROR in html:
        return "invalid"
    if LOCKED_ERROR in html:
        return "locked"
    return "none"


def csrf_token(html: str) -> str:
    match = TOKEN_RE.search(html)
    assert match, "no CSRF token in the page"
    return match.group(1)
