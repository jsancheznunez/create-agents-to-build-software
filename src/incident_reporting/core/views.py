"""Health endpoints, error handlers and the CSRF failure page (contract sections 2.3 and 3)."""

from __future__ import annotations

import os
from pathlib import Path

from django.conf import settings
from django.contrib.sessions.models import Session
from django.db import Error as DatabaseErrorBase
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.template.loader import render_to_string
from django.utils import translation
from django.utils.translation import pgettext
from django.views.decorators.http import require_safe

ERROR_TEMPLATE = "core/base_error.html"
PROBLEM_CONTENT_TYPE = "application/problem+json"
API_PREFIX = "/api/"
STAFF_PREFIX = "/staff/"


def render_error_page(
    request: HttpRequest | None, status: int, *, title: str, message: str
) -> HttpResponse:
    """Render an error page inside the shell template with the given HTTP status.

    With ``request=None`` no context processor runs, so the page also works while the app is
    failing (the 500 handler relies on this).
    """
    context: dict[str, object] = {
        "status": status,
        "title": title,
        "message": message,
        "demo_mode": settings.DEMO_MODE,
        "LANGUAGE_CODE": translation.get_language() or settings.LANGUAGE_CODE,
        "base_template": "core/base.html",
    }
    if request is not None and request.path_info.startswith(STAFF_PREFIX):
        context["base_template"] = "core/base_staff.html"
    body = render_to_string(ERROR_TEMPLATE, context, request=request)
    return HttpResponse(body, status=status)


def problem_response(
    status: int, problem_type: str, title: str, detail: str | None = None
) -> JsonResponse:
    """Return an RFC 9457 problem document. Never carries a stack trace."""
    payload: dict[str, object] = {"type": problem_type, "title": title, "status": status}
    if detail:
        payload["detail"] = detail
    return JsonResponse(payload, status=status, content_type=PROBLEM_CONTENT_TYPE)


@require_safe
def healthz(request: HttpRequest) -> JsonResponse:
    """Liveness: the process is up. No database access."""
    response = JsonResponse({"status": "ok"})
    response["Cache-Control"] = "no-store"
    return response


def _database_check() -> str:
    try:
        Session.objects.exists()
    except DatabaseErrorBase:
        return "fail"
    return "ok"


def _media_check() -> str:
    root = Path(settings.MEDIA_ROOT)
    try:
        root.mkdir(parents=True, exist_ok=True)
        return "ok" if os.access(root, os.W_OK) else "fail"
    except OSError:
        return "fail"


@require_safe
def readyz(request: HttpRequest) -> JsonResponse:
    """Readiness: the database answers and the media directory is writable."""
    checks = {"db": _database_check(), "media": _media_check()}
    if all(result == "ok" for result in checks.values()):
        response = JsonResponse({"status": "ok"})
    else:
        response = JsonResponse({"status": "unavailable", "checks": checks}, status=503)
    response["Cache-Control"] = "no-store"
    return response


def bad_request(request: HttpRequest, exception: Exception) -> HttpResponse:
    """400 page. Also used for a disallowed ``Host`` header."""
    return render_error_page(
        request,
        400,
        title=pgettext("err.400.title", "Bad request"),
        message=pgettext("err.400", "The request could not be understood."),
    )


def permission_denied(request: HttpRequest, exception: Exception) -> HttpResponse:
    """403 page for a moderator on an admin route."""
    return render_error_page(
        request,
        403,
        title=pgettext("err.403.title", "No access"),
        message=pgettext("err.403", "You do not have access to this page."),
    )


def csrf_failure(request: HttpRequest, reason: str = "") -> HttpResponse:
    """403 page for a failed CSRF check. Draft data stays server-side, so nothing is lost."""
    return render_error_page(
        request,
        403,
        title=pgettext("err.csrf.title", "Please try again"),
        message=pgettext("err.csrf", "The form could not be verified. Go back and try again."),
    )


def page_not_found(request: HttpRequest, exception: Exception) -> HttpResponse:
    """404 page with no detail about why the page is missing."""
    return render_error_page(
        request,
        404,
        title=pgettext("err.404.title", "Not found"),
        message=pgettext("err.404", "Page not found."),
    )


def server_error(request: HttpRequest) -> HttpResponse:
    """500 page: shell-style, no stack trace, built without context processors."""
    if request.path_info.startswith(API_PREFIX):
        return problem_response(500, "/problems/internal", "Internal error")
    return render_error_page(
        None,
        500,
        title=pgettext("err.500.title", "Error"),
        message=pgettext("err.500", "Something went wrong on our side. Please try again."),
    )
