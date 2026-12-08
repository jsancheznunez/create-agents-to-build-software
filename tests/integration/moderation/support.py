"""Helpers shared by the moderation page tests."""

from __future__ import annotations

from typing import Any

from django.http import HttpResponse
from django.test import Client

from incident_reporting.reports.models import Report
from incident_reporting.reports.selectors.staff import form_timestamp
from incident_reporting.staff.models import StaffUser


def signed_in(user: StaffUser) -> Client:
    """A client that enforces CSRF like a browser, signed in as ``user``."""
    client = Client(enforce_csrf_checks=True)
    client.force_login(user)
    return client


def post(client: Client, path: str, data: dict[str, Any]) -> HttpResponse:
    """POST with a CSRF token obtained from a GET of the staff queue, like a browser would."""
    client.get("/staff/queue")
    token = client.cookies["csrftoken"].value
    return client.post(path, data, HTTP_X_CSRFTOKEN=token)


def expected_fields(report: Report) -> dict[str, str]:
    """The hidden concurrency fields the report page renders (ADR-012)."""
    report.refresh_from_db()
    return {
        "expected_status": str(report.status),
        "expected_changed_at": form_timestamp(report.status_changed_at),
    }
