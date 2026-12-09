"""Security headers on real responses (SR-030 to SR-035, SR-013, SR-074)."""

from __future__ import annotations

from typing import Any

import pytest
from django.test import Client

from incident_reporting.core.security import build_csp
from incident_reporting.staff.models import StaffUser

PROBE = "tests.integration.core.urls_probe"
CSP = build_csp("https://tile.openstreetmap.org")


def assert_html_headers(response: Any) -> None:
    assert response["Content-Security-Policy"] == CSP
    assert response["X-Content-Type-Options"] == "nosniff"
    assert response["X-Frame-Options"] == "DENY"
    assert response["Cross-Origin-Opener-Policy"] == "same-origin"
    assert response["Permissions-Policy"] == (
        "geolocation=(self), camera=(), microphone=(), payment=(), usb=()"
    )
    assert not response.has_header("Access-Control-Allow-Origin")


@pytest.mark.django_db
def test_sr030_a_public_page_has_the_headers(client: Client) -> None:
    response = client.get("/about")
    assert response.status_code == 200
    assert_html_headers(response)
    assert response["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert not response.has_header("Strict-Transport-Security")


@pytest.mark.django_db
def test_sr030_a_staff_page_has_the_headers(client: Client, moderator: StaffUser) -> None:
    client.force_login(moderator)
    response = client.get("/staff/queue")
    assert_html_headers(response)
    assert response["Referrer-Policy"] == "same-origin"
    assert response["Cache-Control"] == "no-store"


def test_sr030_a_404_page_has_the_headers(client: Client) -> None:
    response = client.get("/no-such-page")
    assert response.status_code == 404
    assert_html_headers(response)


@pytest.mark.urls(PROBE)
def test_sr030_a_500_page_has_the_headers() -> None:
    response = Client(raise_request_exception=False).get("/probe/boom")
    assert response.status_code == 500
    assert_html_headers(response)


def test_sr030_a_403_csrf_page_has_the_headers(csrf_client: Client) -> None:
    response = csrf_client.post("/lookup")
    assert response.status_code == 403
    assert_html_headers(response)
    assert response["Cache-Control"] == "no-store"


def test_sr031_json_responses_have_nosniff_and_no_csp(client: Client) -> None:
    response = client.get("/healthz")
    assert response["Content-Type"] == "application/json"
    assert response["X-Content-Type-Options"] == "nosniff"
    assert not response.has_header("Content-Security-Policy")
    assert not response.has_header("Access-Control-Allow-Origin")


def test_sr032_sr033_lookup_is_not_cached_and_sends_no_referrer(client: Client) -> None:
    response = client.get("/lookup")
    assert response["Referrer-Policy"] == "same-origin"
    assert response["Cache-Control"] == "no-store"


@pytest.mark.django_db
def test_sr033_report_pages_are_not_cached(client: Client) -> None:
    assert client.get("/report/check").headers["Cache-Control"] == "no-store"


@pytest.mark.django_db
def test_sr033_public_photos_use_no_cache_and_a_same_origin_policy(client: Client) -> None:
    response = client.get("/photos/" + "A" * 22)  # unknown id: the 404 carries the photo headers
    assert response["Cache-Control"] == "no-cache"
    assert response["Cross-Origin-Resource-Policy"] == "same-origin"


@pytest.mark.django_db
def test_sr033_the_map_points_api_uses_no_cache(client: Client) -> None:
    assert client.get("/api/v1/public/map-points")["Cache-Control"] == "no-cache"


@pytest.mark.django_db
def test_sr034_hsts_appears_only_with_secure_cookies(client: Client, settings: Any) -> None:
    settings.COOKIE_SECURE = True
    assert client.get("/about")["Strict-Transport-Security"] == "max-age=31536000"
    settings.COOKIE_SECURE = False
    assert not client.get("/about").has_header("Strict-Transport-Security")


def test_sr013_an_unknown_host_header_gets_400(client: Client) -> None:
    response = client.get("/about", HTTP_HOST="evil.example")
    assert response.status_code == 400
    assert_html_headers(response)


@pytest.mark.parametrize("path", ["/admin/", "/admin/login/", "/media/photo.jpg", "/debug/"])
def test_sr074_no_admin_media_or_debug_routes(client: Client, path: str) -> None:
    assert client.get(path).status_code == 404


@pytest.mark.django_db
def test_the_csp_follows_the_configured_tile_origin(client: Client, settings: Any) -> None:
    settings.MAP_TILE_CSP_SOURCE = "https://*.tiles.example.net"
    csp = client.get("/about")["Content-Security-Policy"]
    assert "img-src 'self' data: https://*.tiles.example.net;" in csp


@pytest.mark.django_db
def test_bug003_staff_sign_in_post_passes_csrf_with_a_browser_origin(moderator: StaffUser) -> None:
    """BUG-003 regression: a real browser sends its Origin on the sign-in POST.

    With `Referrer-Policy: no-referrer` browsers sent `Origin: null` and Django rejected the form,
    so no moderator could sign in. The page must allow a same-origin Origin header.
    """
    from django.conf import settings

    browser = Client(enforce_csrf_checks=True)
    page = browser.get("/staff/sign-in")
    assert page["Referrer-Policy"] != "no-referrer"
    token = browser.cookies[settings.CSRF_COOKIE_NAME].value
    origin = settings.CSRF_TRUSTED_ORIGINS[0]
    response = browser.post(
        "/staff/sign-in",
        {"csrfmiddlewaretoken": token, "email": "nobody@example.org", "password": "wrong"},
        HTTP_ORIGIN=origin,
        HTTP_HOST=origin.split("://", 1)[1],
    )
    assert response.status_code != 403
