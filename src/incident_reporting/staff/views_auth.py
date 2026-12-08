"""Staff sign-in views. STUBS from WP-001 (contract 2.2); WP-010 replaces this module."""

from __future__ import annotations

from typing import Any

from django.http import HttpRequest, HttpResponse

from incident_reporting.core.stubs import stub_view
from incident_reporting.staff.decorators import staff_required


@staff_required
@stub_view
def staff_home(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError


@stub_view
def sign_in(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError


@staff_required
@stub_view
def sign_out(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError


@staff_required(problem_json=True)
@stub_view
def extend_session(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError
