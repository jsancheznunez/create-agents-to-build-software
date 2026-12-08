"""Map-points API. STUB from WP-001 (contract 2.1 and 6); WP-009 replaces this module."""

from __future__ import annotations

from typing import Any

from django.http import HttpRequest, HttpResponse

from incident_reporting.core.stubs import stub_view


@stub_view
def map_points(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError
