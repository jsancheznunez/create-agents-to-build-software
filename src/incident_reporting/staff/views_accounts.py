"""Staff account views. STUBS from WP-001 (contract 2.2); WP-011 replaces this module."""

from __future__ import annotations

from typing import Any

from django.http import HttpRequest, HttpResponse

from incident_reporting.core.stubs import stub_view
from incident_reporting.staff.decorators import admin_required, staff_required


@staff_required
@stub_view
def change_password(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError


@admin_required
@stub_view
def account_list(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError


@admin_required
@stub_view
def account_create(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError


@admin_required
@stub_view
def account_edit(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError


@admin_required
@stub_view
def account_deactivate(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError


@admin_required
@stub_view
def account_reactivate(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError
