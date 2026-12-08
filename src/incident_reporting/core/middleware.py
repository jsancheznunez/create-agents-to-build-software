"""Request middleware: body size, request id, security headers, staff English, staff switch."""

from __future__ import annotations

import logging
import uuid
from collections.abc import Callable

from django.conf import settings
from django.http import Http404, HttpRequest, HttpResponse
from django.urls import Resolver404, resolve
from django.utils import translation
from django.utils.translation import pgettext

from incident_reporting.core.limits import body_cap_for
from incident_reporting.core.logging import REQUEST_ID
from incident_reporting.core.security import apply_security_headers
from incident_reporting.core.views import render_error_page

logger = logging.getLogger(__name__)

BODY_METHODS = frozenset({"POST", "PUT", "PATCH"})
STAFF_PREFIX = "/staff"
STAFF_LANGUAGE = "en"
STATUS_LENGTH_REQUIRED = 411
STATUS_TOO_LARGE = 413
UNRESOLVED_ROUTE = "unresolved"

GetResponse = Callable[[HttpRequest], HttpResponse]


def _is_staff_path(path: str) -> bool:
    return path == STAFF_PREFIX or path.startswith(STAFF_PREFIX + "/")


class BodySizeLimitMiddleware:
    """Refuse an oversized or length-less body before anything reads it (SR-090).

    Must be first in ``MIDDLEWARE``. A POST over the route cap gets 413, a POST without
    ``Content-Length`` (chunked) gets 411, and the view is never called.
    """

    def __init__(self, get_response: GetResponse) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if request.method in BODY_METHODS:
            refusal = self._refusal_status(request)
            if refusal is not None:
                return self._refuse(request, refusal)
        return self.get_response(request)

    @staticmethod
    def _refusal_status(request: HttpRequest) -> int | None:
        declared = request.META.get("CONTENT_LENGTH", "").strip()
        if not declared:
            return STATUS_LENGTH_REQUIRED
        try:
            length = int(declared)
        except ValueError:
            return 400
        if length < 0:
            return 400
        return STATUS_TOO_LARGE if length > body_cap_for(request.path_info) else None

    @staticmethod
    def _refuse(request: HttpRequest, status: int) -> HttpResponse:
        try:
            route = resolve(request.path_info).view_name
        except Resolver404:
            route = UNRESOLVED_ROUTE
        if status in {STATUS_LENGTH_REQUIRED, STATUS_TOO_LARGE}:
            logger.warning(
                "request_too_large",
                extra={"event": "request_too_large", "route": route, "status": status},
            )
        language = translation.get_language_from_request(request, check_path=False)
        with translation.override(language):
            if status == 400:
                title = pgettext("err.400.title", "Bad request")
                message = pgettext("err.400", "The request could not be understood.")
            else:
                title = pgettext("err.413.title", "Upload too large")
                message = pgettext(
                    "err.413",
                    "The upload is too large. Go back and add fewer or smaller photos.",
                )
            response = render_error_page(None, status, title=title, message=message)
        apply_security_headers(request, response)
        return response


class RequestIdMiddleware:
    """Give every request an id for the JSON logs. The id is never sent to the client."""

    def __init__(self, get_response: GetResponse) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        token = REQUEST_ID.set(uuid.uuid4().hex)
        try:
            return self.get_response(request)
        finally:
            REQUEST_ID.reset(token)


class SecurityHeadersMiddleware:
    """Add the security headers and the per-route cache rules to every response."""

    def __init__(self, get_response: GetResponse) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        response = self.get_response(request)
        apply_security_headers(request, response)
        return response


class StaffEnglishMiddleware:
    """Staff pages are English only (ADR-005): force ``en`` on ``/staff/*``."""

    def __init__(self, get_response: GetResponse) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if _is_staff_path(request.path_info):
            translation.activate(STAFF_LANGUAGE)
            request.LANGUAGE_CODE = STAFF_LANGUAGE  # type: ignore[attr-defined,unused-ignore]
        return self.get_response(request)


class StaffAreaSwitchMiddleware:
    """``STAFF_AREA_ENABLED=false`` makes every ``/staff/*`` route answer 404 (SR-144)."""

    def __init__(self, get_response: GetResponse) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if not settings.STAFF_AREA_ENABLED and _is_staff_path(request.path_info):
            raise Http404
        return self.get_response(request)
