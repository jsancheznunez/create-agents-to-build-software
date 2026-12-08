"""Staff session timeouts (ADR-005, SR-053, REQ-113).

On ``/staff/*`` a signed-in session ends when it was idle for more than ``STAFF_IDLE_MINUTES`` or
older than ``STAFF_ABSOLUTE_HOURS`` since sign-in (``auth_at``). Every other staff request moves
``last_activity`` forward; nothing ever moves ``auth_at``. A session without the two clocks is
treated as expired (deny by default).
"""

from __future__ import annotations

from collections.abc import Callable
from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth import SESSION_KEY
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect
from django.urls import reverse
from django.utils import timezone

from incident_reporting.core.views import problem_response
from incident_reporting.staff.services.auth import AUTH_AT_KEY, LAST_ACTIVITY_KEY

STAFF_PREFIX = "/staff"
SECONDS_PER_MINUTE = 60
SECONDS_PER_HOUR = 3600
EXPIRED_QUERY = "expired"


def _is_staff_path(path: str) -> bool:
    return path == STAFF_PREFIX or path.startswith(STAFF_PREFIX + "/")


def _is_expired(request: HttpRequest, now: int) -> bool:
    auth_at = request.session.get(AUTH_AT_KEY)
    last_activity = request.session.get(LAST_ACTIVITY_KEY)
    if not isinstance(auth_at, int) or not isinstance(last_activity, int):
        return True
    too_old = now - auth_at > settings.STAFF_ABSOLUTE_HOURS * SECONDS_PER_HOUR
    idle = now - last_activity > settings.STAFF_IDLE_MINUTES * SECONDS_PER_MINUTE
    return too_old or idle


class StaffSessionMiddleware:
    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if not _is_staff_path(request.path_info) or SESSION_KEY not in request.session:
            return self.get_response(request)
        now = int(timezone.now().timestamp())
        if _is_expired(request, now):
            request.session.flush()
            return self._expired_response(request)
        request.session[LAST_ACTIVITY_KEY] = now
        return self.get_response(request)

    @staticmethod
    def _expired_response(request: HttpRequest) -> HttpResponse:
        if request.path_info == reverse("staff:extend"):
            return problem_response(401, "/problems/not-authenticated", "Not signed in")
        query = urlencode({"next": request.get_full_path(), EXPIRED_QUERY: "1"})
        return HttpResponseRedirect(f"{reverse('staff:sign_in')}?{query}")
