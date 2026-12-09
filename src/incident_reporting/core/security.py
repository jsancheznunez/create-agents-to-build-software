"""Security headers and cache rules per route group (contract section 14, SR-030 to SR-035)."""

from __future__ import annotations

from functools import lru_cache

from django.conf import settings
from django.http import HttpRequest, HttpResponseBase

PERMISSIONS_POLICY = "geolocation=(self), camera=(), microphone=(), payment=(), usb=()"
HSTS_VALUE = "max-age=31536000"
REFERRER_DEFAULT = "strict-origin-when-cross-origin"
# "same-origin", not "no-referrer": with no-referrer, browsers send `Origin: null` on form POSTs and
# Django's CSRF origin check rejects them (BUG-003: staff sign-in and report lookup were unusable in
# real browsers). same-origin still sends no referrer to any other site.
REFERRER_NONE = "same-origin"

NO_STORE_PREFIXES = ("/report", "/lookup", "/staff", "/unsubscribe")
NO_REFERRER_PREFIXES = ("/lookup", "/staff", "/unsubscribe")
NO_CACHE_PREFIXES = ("/photos", "/api/v1/public/map-points")
PHOTO_PREFIXES = ("/photos", "/staff/photos", "/report/photos")


@lru_cache(maxsize=8)
def build_csp(tile_source: str) -> str:
    """Return the Content-Security-Policy value: no inline code, tiles from one origin only."""
    return "; ".join(
        (
            "default-src 'self'",
            f"img-src 'self' data: {tile_source}",
            "script-src 'self'",
            "style-src 'self'",
            "connect-src 'self'",
            "object-src 'none'",
            "frame-ancestors 'none'",
            "form-action 'self'",
            "base-uri 'none'",
        )
    )


def _under(path: str, prefixes: tuple[str, ...]) -> bool:
    return any(path == prefix or path.startswith(prefix + "/") for prefix in prefixes)


def apply_security_headers(request: HttpRequest, response: HttpResponseBase) -> None:
    """Add the global header set and the route-group rules to ``response``."""
    path = request.path_info
    response["X-Content-Type-Options"] = "nosniff"
    response["Referrer-Policy"] = (
        REFERRER_NONE if _under(path, NO_REFERRER_PREFIXES) else REFERRER_DEFAULT
    )
    if response.get("Content-Type", "").startswith("text/html"):
        response["Content-Security-Policy"] = build_csp(settings.MAP_TILE_CSP_SOURCE)
        response["X-Frame-Options"] = "DENY"
        response["Cross-Origin-Opener-Policy"] = "same-origin"
        response["Permissions-Policy"] = PERMISSIONS_POLICY
    if settings.COOKIE_SECURE:
        response["Strict-Transport-Security"] = HSTS_VALUE
    if _under(path, NO_STORE_PREFIXES):
        response["Cache-Control"] = "no-store"
    elif _under(path, NO_CACHE_PREFIXES):
        response["Cache-Control"] = "no-cache"
    if _under(path, PHOTO_PREFIXES):
        response["Cross-Origin-Resource-Policy"] = "same-origin"
