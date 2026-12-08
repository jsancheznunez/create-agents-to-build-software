"""Template context shared by every page, including error pages (ADR-004)."""

from __future__ import annotations

from django.conf import settings
from django.http import HttpRequest
from django.urls import NoReverseMatch, Resolver404, resolve, reverse

from incident_reporting.core.stubs import is_stub

# (url name, English label, admin only). Staff pages are English only (ADR-011).
STAFF_NAV = (
    ("moderation:queue", "Review queue", False),
    ("moderation:all_reports", "All reports", False),
    ("staff:accounts", "Accounts", True),
    ("catalog:categories", "Categories", True),
    ("retention:settings", "Settings", True),
    ("staff:password", "Change password", False),
)


def staff_nav(request: HttpRequest) -> dict[str, object]:
    """Staff menu for a signed-in account. Links to routes that are still stubs are hidden."""
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        return {"staff_nav": []}
    is_admin = bool(getattr(user, "is_admin", False))
    items = []
    for name, label, admin_only in STAFF_NAV:
        if admin_only and not is_admin:
            continue
        try:
            url = reverse(name)
            if is_stub(resolve(url).func):
                continue
        except (Resolver404, NoReverseMatch):
            continue
        items.append({"url": url, "label": label})
    return {"staff_nav": items}


def demo_mode(request: HttpRequest) -> dict[str, object]:
    """Expose ``DEMO_MODE`` so the shell can show ``footer.demo`` on every page."""
    return {"demo_mode": settings.DEMO_MODE}


def map_config(request: HttpRequest) -> dict[str, object]:
    """Map settings for the shell, passed to JavaScript through ``data-*`` attributes."""
    return {
        "map_config": {
            "tile_url": settings.MAP_TILE_URL,
            "attribution": settings.MAP_TILE_ATTRIBUTION,
            "center": settings.MAP_DEFAULT_CENTER,
            "zoom": settings.MAP_DEFAULT_ZOOM,
            "marker_cap": settings.MAP_MARKER_CAP,
        }
    }
