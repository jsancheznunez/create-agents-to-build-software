"""Teamwork views. STUBS from WP-001 (contract 2.2); WP-018 (SHOULD) replaces this module."""

from __future__ import annotations

from typing import Any

from django.http import HttpRequest, HttpResponse

from incident_reporting.core.stubs import stub_view
from incident_reporting.staff.decorators import staff_required


@staff_required
@stub_view
def assign(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError


@staff_required
@stub_view
def add_note(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError


@staff_required
@stub_view
def reopen(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError


@staff_required
@stub_view
def reverse_rejection(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError
