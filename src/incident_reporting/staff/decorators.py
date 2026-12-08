"""Deny-by-default decorators for every staff view (REQ-110, SR-070, SR-071).

Both decorators set ``view.staff_access`` (``"staff"`` or ``"admin"``). The standing test builds the
URL list from the URL resolver and asserts the marker on every ``/staff/`` view.
"""

from __future__ import annotations

import functools
import logging
from collections.abc import Callable
from typing import Any, overload
from urllib.parse import urlencode

from django.contrib.auth import SESSION_KEY
from django.core.exceptions import PermissionDenied
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect
from django.urls import reverse

from incident_reporting.core.views import problem_response
from incident_reporting.staff.models import StaffUser

logger = logging.getLogger(__name__)

View = Callable[..., HttpResponse]
ACCESS_ATTRIBUTE = "staff_access"
ACCESS_STAFF = "staff"
ACCESS_ADMIN = "admin"
SIGN_IN_ROUTE = "staff:sign_in"


def _current_staff(request: HttpRequest) -> StaffUser | None:
    user = getattr(request, "user", None)
    if isinstance(user, StaffUser) and user.is_authenticated and user.is_active:
        return user
    return None


def _not_signed_in(request: HttpRequest, problem_json: bool) -> HttpResponse:
    if SESSION_KEY in request.session:
        request.session.flush()  # a deactivated user's session ends at the next request
    if problem_json:
        return problem_response(401, "/problems/not-authenticated", "Not signed in")
    query = urlencode({"next": request.get_full_path()})
    return HttpResponseRedirect(f"{reverse(SIGN_IN_ROUTE)}?{query}")


def _guard(view: View, access: str, problem_json: bool) -> View:
    @functools.wraps(view)
    def wrapper(request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        user = _current_staff(request)
        if user is None:
            return _not_signed_in(request, problem_json)
        if access == ACCESS_ADMIN and not user.is_admin:
            match = getattr(request, "resolver_match", None)
            logger.warning(
                "permission_denied",
                extra={
                    "event": "permission_denied",
                    "staff_id": user.pk,
                    "route": getattr(match, "view_name", "unresolved"),
                },
            )
            raise PermissionDenied
        return view(request, *args, **kwargs)

    setattr(wrapper, ACCESS_ATTRIBUTE, access)
    return wrapper


@overload
def staff_required(view: View) -> View: ...


@overload
def staff_required(*, problem_json: bool = ...) -> Callable[[View], View]: ...


def staff_required(
    view: View | None = None, *, problem_json: bool = False
) -> View | Callable[[View], View]:
    """Require a signed-in, active staff user: 302 to sign-in otherwise.

    ``problem_json=True`` answers 401 ``application/problem+json`` instead (the session extend
    endpoint, contract 2.2).
    """
    if view is None:
        return lambda inner: _guard(inner, ACCESS_STAFF, problem_json)
    return _guard(view, ACCESS_STAFF, problem_json)


def admin_required(view: View) -> View:
    """``staff_required`` plus the ``ADMIN`` role: a moderator gets the 403 page."""
    return _guard(view, ACCESS_ADMIN, False)
