"""Photo serving views. STUBS from WP-001 (contract 2.1, 2.2); WP-005 replaces this module."""

from __future__ import annotations

from typing import Any

from django.http import HttpRequest, HttpResponse

from incident_reporting.core.stubs import stub_view
from incident_reporting.staff.decorators import staff_required


@stub_view
def public_photo(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError


@stub_view
def public_thumb(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError


@staff_required
@stub_view
def staff_photo(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError


@staff_required
@stub_view
def staff_thumb(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError
