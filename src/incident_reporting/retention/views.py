"""Retention settings views. STUBS from WP-001 (contract 2.2); WP-014 replaces this module."""

from __future__ import annotations

from typing import Any

from django.http import HttpRequest, HttpResponse

from incident_reporting.core.stubs import stub_view
from incident_reporting.staff.decorators import admin_required


@admin_required
@stub_view
def settings_page(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError


@admin_required
@stub_view
def run_now(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError
