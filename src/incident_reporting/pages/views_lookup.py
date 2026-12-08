"""Lookup view. STUB from WP-001 (contract 2.1); WP-008 replaces this module."""

from __future__ import annotations

from typing import Any

from django.http import HttpRequest, HttpResponse

from incident_reporting.core.stubs import stub_view


@stub_view
def lookup(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError
