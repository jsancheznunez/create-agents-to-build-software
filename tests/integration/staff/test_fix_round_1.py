"""Regression tests for FIX-round-1: BUG-002 and CR-06."""

from __future__ import annotations

from collections.abc import Callable

import pytest
from django.test import Client

from incident_reporting.staff.models import StaffRole, StaffUser
from tests.integration.staff.conftest import PASSWORD, post_sign_in

pytestmark = pytest.mark.django_db
MakeUser = Callable[..., StaffUser]
METHOD_NOT_ALLOWED = 405


def test_bug_002_staff_without_a_trailing_slash_redirects_to_the_staff_home() -> None:
    response = Client().get("/staff")
    assert response.status_code == 302
    assert response["Location"] == "/staff/"


def test_cr_06_an_administrator_cannot_post_to_the_account_list(make_user: MakeUser) -> None:
    client = Client()
    admin = make_user(StaffRole.ADMIN)
    post_sign_in(client, admin.email, PASSWORD, network="10.1.0.2")
    assert client.get("/staff/accounts").status_code == 200
    assert client.head("/staff/accounts").status_code == 200
    assert client.post("/staff/accounts").status_code == METHOD_NOT_ALLOWED
    assert (
        client.patch("/staff/accounts", data="{}", content_type="application/json").status_code
        == METHOD_NOT_ALLOWED
    )
