"""Wizard start views. STUBS from WP-001 (contract 2.1); WP-006 replaces this module."""

from __future__ import annotations

from typing import Any

from django.http import HttpRequest, HttpResponse

from incident_reporting.core.stubs import stub_view


@stub_view
def start(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError


@stub_view
def check(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError


@stub_view
def call_911(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError


@stub_view
def cancel(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError
