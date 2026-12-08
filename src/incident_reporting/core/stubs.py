"""Stub views for routes whose owning work package is not built yet (contract section 2).

``@stub_view`` replaces a view body with the 501 "Not built yet" page and marks the function, so the
staff menu can hide the link (``is_stub``) and the WP-015 check can prove that no MUST route is
still a stub.
"""

from __future__ import annotations

import functools
from collections.abc import Callable
from typing import Any

from django.http import HttpRequest, HttpResponse

from incident_reporting.core.views import render_error_page

STUB_ATTRIBUTE = "is_stub"
NOT_BUILT_STATUS = 501


def not_built_response(request: HttpRequest | None = None) -> HttpResponse:
    """The 501 page shown by every stub view."""
    return render_error_page(
        request,
        NOT_BUILT_STATUS,
        title="Not built yet",
        message="This page is part of the prototype but has not been built yet.",
    )


def stub_view(view: Callable[..., HttpResponse]) -> Callable[..., HttpResponse]:
    """Replace ``view`` with the 501 page and mark it as a stub."""

    @functools.wraps(view)
    def wrapper(request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        return not_built_response(request)

    setattr(wrapper, STUB_ATTRIBUTE, True)
    return wrapper


def is_stub(view: object) -> bool:
    """True when ``view`` (also when wrapped by ``functools.wraps`` decorators) is a stub."""
    return bool(getattr(view, STUB_ATTRIBUTE, False))
