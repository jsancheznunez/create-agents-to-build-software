"""Header and cache rules per route group (contract section 14, SR-030 to SR-035)."""

from __future__ import annotations

import pytest
from django.http import HttpResponse
from django.test import RequestFactory
from django.test.utils import override_settings

from incident_reporting.core.security import apply_security_headers, build_csp

TILE = "https://tile.openstreetmap.org"


def headers_for(path: str, content_type: str = "text/html; charset=utf-8") -> HttpResponse:
    response = HttpResponse("x", content_type=content_type)
    apply_security_headers(RequestFactory().get(path), response)
    return response


def test_sr030_csp_is_exactly_the_contract_value() -> None:
    assert build_csp(TILE) == (
        "default-src 'self'; img-src 'self' data: https://tile.openstreetmap.org; "
        "script-src 'self'; style-src 'self'; connect-src 'self'; object-src 'none'; "
        "frame-ancestors 'none'; form-action 'self'; base-uri 'none'"
    )
    assert "unsafe-inline" not in build_csp(TILE)
    assert "unsafe-eval" not in build_csp(TILE)


@pytest.mark.parametrize("path", ["/", "/report/where", "/staff/queue", "/lookup", "/nope"])
def test_sr030_sr031_html_responses_get_the_full_header_set(path: str) -> None:
    response = headers_for(path)
    assert response["Content-Security-Policy"] == build_csp(TILE)
    assert response["X-Content-Type-Options"] == "nosniff"
    assert response["X-Frame-Options"] == "DENY"
    assert response["Cross-Origin-Opener-Policy"] == "same-origin"
    assert response["Permissions-Policy"] == (
        "geolocation=(self), camera=(), microphone=(), payment=(), usb=()"
    )


@pytest.mark.parametrize("content_type", ["application/json", "image/jpeg", "text/css"])
def test_sr031_nosniff_is_on_every_response_but_csp_only_on_html(content_type: str) -> None:
    response = headers_for("/photos/x", content_type)
    assert response["X-Content-Type-Options"] == "nosniff"
    assert not response.has_header("Content-Security-Policy")
    assert not response.has_header("X-Frame-Options")


@pytest.mark.parametrize(
    ("path", "referrer"),
    [
        ("/lookup", "same-origin"),
        ("/staff/queue", "same-origin"),
        ("/staff/", "same-origin"),
        ("/unsubscribe/" + "a" * 32, "same-origin"),
        ("/", "strict-origin-when-cross-origin"),
        ("/report/where", "strict-origin-when-cross-origin"),
        ("/reports", "strict-origin-when-cross-origin"),
        ("/reports/23456789AB", "strict-origin-when-cross-origin"),
        ("/lookups", "strict-origin-when-cross-origin"),
    ],
)
def test_sr032_referrer_policy_per_route_group(path: str, referrer: str) -> None:
    assert headers_for(path)["Referrer-Policy"] == referrer


@pytest.mark.parametrize(
    ("path", "cache"),
    [
        ("/report", "no-store"),
        ("/report/check", "no-store"),
        ("/report/photos/" + "a" * 32, "no-store"),
        ("/lookup", "no-store"),
        ("/staff/queue", "no-store"),
        ("/staff/photos/3", "no-store"),
        ("/unsubscribe/" + "a" * 32, "no-store"),
        ("/photos/" + "a" * 22, "no-cache"),
        ("/photos/" + "a" * 22 + "/thumb", "no-cache"),
        ("/api/v1/public/map-points", "no-cache"),
    ],
)
def test_sr033_cache_control_per_route_group(path: str, cache: str) -> None:
    assert headers_for(path)["Cache-Control"] == cache


@pytest.mark.parametrize(
    "path", ["/", "/reports", "/reports/23456789AB", "/about", "/static/a.css"]
)
def test_other_routes_keep_the_cache_rule_of_their_view(path: str) -> None:
    assert not headers_for(path).has_header("Cache-Control")


@pytest.mark.parametrize(
    "path", ["/photos/" + "a" * 22, "/staff/photos/3", "/report/photos/" + "a" * 32]
)
def test_photos_are_same_origin_only(path: str) -> None:
    assert headers_for(path, "image/jpeg")["Cross-Origin-Resource-Policy"] == "same-origin"


def test_other_responses_have_no_resource_policy_and_no_cors() -> None:
    response = headers_for("/reports")
    assert not response.has_header("Cross-Origin-Resource-Policy")
    assert not response.has_header("Access-Control-Allow-Origin")


@override_settings(COOKIE_SECURE=False)
def test_sr034_no_hsts_without_secure_cookies() -> None:
    assert not headers_for("/").has_header("Strict-Transport-Security")


@override_settings(COOKIE_SECURE=True)
def test_sr034_hsts_without_preload_when_cookies_are_secure() -> None:
    assert headers_for("/")["Strict-Transport-Security"] == "max-age=31536000"


@override_settings(MAP_TILE_CSP_SOURCE="https://*.tiles.example.net")
def test_the_tile_origin_comes_from_settings() -> None:
    assert (
        "img-src 'self' data: https://*.tiles.example.net;"
        in headers_for("/")["Content-Security-Policy"]
    )
