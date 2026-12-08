"""Approve, reject and photo-decision views. STUBS from WP-001; WP-012 replaces this module."""

from __future__ import annotations

from typing import Any

from django.http import HttpRequest, HttpResponse

from incident_reporting.core.stubs import stub_view
from incident_reporting.staff.decorators import staff_required


@staff_required
@stub_view
def approve(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError


@staff_required
@stub_view
def reject(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError


@staff_required
@stub_view
def photo_decision(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError
