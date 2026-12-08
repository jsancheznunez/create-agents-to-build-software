"""Wizard review, submit and confirmation views. STUBS from WP-001; WP-007 replaces this module."""

from __future__ import annotations

from typing import Any

from django.http import HttpRequest, HttpResponse

from incident_reporting.core.stubs import stub_view


@stub_view
def review(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError


@stub_view
def submit(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError


@stub_view
def done(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError
