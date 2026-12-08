"""Deny by default for every staff route (REQ-110, REQ-111, SR-070, SR-071).

The URL list comes from the URL resolver, not from a hand-written list, so a new staff route is
covered the moment it exists.
"""

from __future__ import annotations

import pytest
from django.test import Client

from incident_reporting.staff.models import StaffUser
from tests.integration.core.urlwalk import RouteInfo, iter_routes

PUBLIC_STAFF_ROUTES = {"staff:sign_in"}
PROBLEM_JSON_ROUTES = {"staff:extend"}
STAFF_ROUTES = [route for route in iter_routes() if route.path.startswith("/staff/")]
PROTECTED = [route for route in STAFF_ROUTES if route.view_name not in PUBLIC_STAFF_ROUTES]
ADMIN_ROUTES = [r for r in PROTECTED if getattr(r.callback, "staff_access", None) == "admin"]
STAFF_ONLY_ROUTES = [r for r in PROTECTED if r not in ADMIN_ROUTES]


def ids(routes: list[RouteInfo]) -> list[str]:
    return [route.view_name for route in routes]


def test_the_resolver_finds_the_staff_routes() -> None:
    assert len(STAFF_ROUTES) >= 37  # contract section 2.2
    assert {route.view_name for route in STAFF_ROUTES} >= PUBLIC_STAFF_ROUTES
    assert ADMIN_ROUTES


@pytest.mark.parametrize("route", PROTECTED, ids=ids(PROTECTED))
def test_sr071_every_protected_staff_view_carries_the_marker(route: RouteInfo) -> None:
    assert getattr(route.callback, "staff_access", None) in {"staff", "admin"}


@pytest.mark.parametrize("route", STAFF_ROUTES, ids=ids(STAFF_ROUTES))
def test_sr070_marker_is_absent_only_on_the_public_staff_routes(route: RouteInfo) -> None:
    has_marker = hasattr(route.callback, "staff_access")
    assert has_marker == (route.view_name not in PUBLIC_STAFF_ROUTES)


@pytest.mark.django_db
@pytest.mark.parametrize("method", ["get", "post"])
@pytest.mark.parametrize("route", PROTECTED, ids=ids(PROTECTED))
def test_sr070_without_a_session_nothing_is_served(route: RouteInfo, method: str) -> None:
    response = getattr(Client(), method)(route.path)
    if route.view_name in PROBLEM_JSON_ROUTES:
        assert response.status_code == 401
        assert response["Content-Type"] == "application/problem+json"
        assert response.json()["type"] == "/problems/not-authenticated"
    else:
        assert response.status_code == 302
        assert response["Location"].startswith("/staff/sign-in?next=%2Fstaff%2F")
    assert not 200 <= response.status_code < 300


@pytest.mark.django_db
@pytest.mark.parametrize("method", ["get", "post"])
@pytest.mark.parametrize("route", ADMIN_ROUTES, ids=ids(ADMIN_ROUTES))
def test_sr070_a_moderator_gets_403_on_every_admin_route(
    route: RouteInfo, method: str, moderator: StaffUser
) -> None:
    client = Client()
    client.force_login(moderator)
    response = getattr(client, method)(route.path)
    assert response.status_code == 403
    assert b"You do not have access to this page." in response.content


@pytest.mark.django_db
@pytest.mark.parametrize("route", ADMIN_ROUTES, ids=ids(ADMIN_ROUTES))
def test_an_administrator_is_not_denied_on_admin_routes(
    route: RouteInfo, administrator: StaffUser
) -> None:
    client = Client()
    client.force_login(administrator)
    assert client.get(route.path).status_code not in {302, 401, 403}


@pytest.mark.django_db
@pytest.mark.parametrize("route", STAFF_ONLY_ROUTES, ids=ids(STAFF_ONLY_ROUTES))
def test_a_moderator_is_not_denied_on_staff_routes(route: RouteInfo, moderator: StaffUser) -> None:
    client = Client()
    client.force_login(moderator)
    response = client.get(route.path)
    if route.view_name == "staff:home":  # contract 2.2: 302 to the queue, not a denial
        assert response.status_code == 302
        assert response["Location"] == "/staff/queue"
        return
    assert response.status_code not in {302, 401, 403}


@pytest.mark.django_db
def test_a_deactivated_account_loses_its_session_at_the_next_request(
    moderator: StaffUser,
) -> None:
    client = Client()
    client.force_login(moderator)
    assert client.get("/staff/queue").status_code != 302
    StaffUser.objects.filter(pk=moderator.pk).update(is_active=False)
    assert client.get("/staff/queue").status_code == 302
    assert client.session.get("_auth_user_id") is None


@pytest.mark.django_db
def test_the_next_parameter_keeps_the_requested_path() -> None:
    response = Client().get("/staff/reports/1?tab=history")
    assert response["Location"] == "/staff/sign-in?next=%2Fstaff%2Freports%2F1%3Ftab%3Dhistory"
