"""Category admin views. STUBS from WP-001 (contract 2.2); WP-019 (SHOULD) replaces this module."""

from __future__ import annotations

from typing import Any

from django.http import HttpRequest, HttpResponse

from incident_reporting.core.stubs import stub_view
from incident_reporting.staff.decorators import admin_required


@admin_required
@stub_view
def category_list(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError


@admin_required
@stub_view
def category_create(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError


@admin_required
@stub_view
def category_edit(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError


@admin_required
@stub_view
def category_deactivate(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError


@admin_required
@stub_view
def category_activate(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError
