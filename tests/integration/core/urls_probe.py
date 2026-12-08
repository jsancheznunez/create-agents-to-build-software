"""A test-only URLconf: the real routes plus probe views that the stubs cannot provide.

Select it with ``@pytest.mark.urls("tests.integration.core.urls_probe")``.
"""

from __future__ import annotations

from django.http import HttpRequest, HttpResponse
from django.middleware.csrf import get_token
from django.urls import include, path

CALLS: list[str] = []

handler400 = "incident_reporting.core.views.bad_request"
handler403 = "incident_reporting.core.views.permission_denied"
handler404 = "incident_reporting.core.views.page_not_found"
handler500 = "incident_reporting.core.views.server_error"


def session_probe(request: HttpRequest) -> HttpResponse:
    request.session["probe"] = 1
    return HttpResponse("ok")


def csrf_probe(request: HttpRequest) -> HttpResponse:
    return HttpResponse(get_token(request))


def boom(request: HttpRequest) -> HttpResponse:
    raise RuntimeError("explosion for owner@example.org from 203.0.113.9")


def api_boom(request: HttpRequest) -> HttpResponse:
    raise RuntimeError("api failure for owner@example.org")


def recording_details(request: HttpRequest) -> HttpResponse:
    CALLS.append(request.method or "")
    return HttpResponse("recorded")


def recording_check(request: HttpRequest) -> HttpResponse:
    CALLS.append(request.method or "")
    return HttpResponse("recorded")


urlpatterns = [
    path("probe/session", session_probe),
    path("probe/csrf", csrf_probe),
    path("probe/boom", boom),
    path("api/probe-boom", api_boom),
    path("report/details", recording_details, name="recording_details"),
    path("report/check", recording_check, name="recording_check"),
    path("", include("incident_reporting.config.urls")),
]
