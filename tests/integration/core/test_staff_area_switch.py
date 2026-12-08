"""``STAFF_AREA_ENABLED=false`` hides every staff route (SR-144, ADR-005)."""

from __future__ import annotations

from typing import Any

import pytest
from django.test import Client

from tests.integration.core.urlwalk import RouteInfo, iter_routes

STAFF_ROUTES = [r for r in iter_routes() if r.path.startswith("/staff/")]
PUBLIC_ROUTES = [
    r
    for r in iter_routes()
    if r.view_name.split(":")[0] in {"pages", "wizard", "browse"}
    # start redirects; the draft thumbnail is a 404 unless the session owns the photo.
    and r.view_name not in {"wizard:start", "wizard:draft_thumb"}
]


@pytest.mark.parametrize("route", STAFF_ROUTES, ids=[r.view_name for r in STAFF_ROUTES])
def test_sr144_every_staff_route_is_404_when_the_area_is_disabled(
    route: RouteInfo, settings: Any
) -> None:
    settings.STAFF_AREA_ENABLED = False
    client = Client()
    assert client.get(route.path).status_code == 404
    assert client.post(route.path).status_code == 404


def test_the_404_for_a_disabled_staff_area_is_the_normal_not_found_page(settings: Any) -> None:
    settings.STAFF_AREA_ENABLED = False
    response = Client().get("/staff/sign-in")
    assert b"Page not found." in response.content
    assert response["Content-Security-Policy"]


@pytest.mark.django_db
@pytest.mark.parametrize("route", PUBLIC_ROUTES, ids=[r.view_name for r in PUBLIC_ROUTES])
def test_public_routes_are_unaffected_by_the_switch(route: RouteInfo, settings: Any) -> None:
    settings.STAFF_AREA_ENABLED = False
    response = Client().get(route.path)
    if route.view_name == "browse:report":
        # The sample id is no report, so the page's own 404 ("report.na") is the right answer,
        # not the switch's generic "Page not found."
        assert b"This report is not available." in response.content
        return
    assert response.status_code != 404


def test_the_sign_in_route_is_reachable_when_the_area_is_enabled(settings: Any) -> None:
    settings.STAFF_AREA_ENABLED = True
    assert Client().get("/staff/sign-in").status_code != 404


def test_a_path_that_only_starts_with_staff_is_not_treated_as_staff(settings: Any) -> None:
    settings.STAFF_AREA_ENABLED = False
    # Not a staff route: the normal 404 comes from the URL resolver, not from the switch.
    assert Client().get("/staffing").status_code == 404
