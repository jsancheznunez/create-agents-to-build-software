"""Template tag that renders the session warning with the configured idle limit (REQ-105)."""

from __future__ import annotations

from typing import Any

from django import template
from django.conf import settings
from django.middleware.csrf import get_token

register = template.Library()

WARN_SECONDS = 120  # the warning appears this long before the idle limit
SECONDS_PER_MINUTE = 60


@register.inclusion_tag("staff/_session_warning.html", takes_context=True)
def session_warning(context: template.Context) -> dict[str, Any]:
    """The hidden warning box with the idle limit, the warning lead time and the DOM token."""
    return {
        "staff_idle_seconds": settings.STAFF_IDLE_MINUTES * SECONDS_PER_MINUTE,
        "staff_warn_seconds": WARN_SECONDS,
        "csrf_token": get_token(context["request"]),
    }
