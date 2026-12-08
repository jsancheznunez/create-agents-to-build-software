"""Unsubscribe view. STUB from WP-001 (contract 2.1); WP-016 (SHOULD) replaces this module."""

from __future__ import annotations

from typing import Any

from django.http import HttpRequest, HttpResponse

from incident_reporting.core.stubs import stub_view


@stub_view
def unsubscribe(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError
