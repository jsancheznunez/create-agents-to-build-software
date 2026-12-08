"""Staff sign-in, sign-out and session extension (contract 2.2, ADR-005)."""

from __future__ import annotations

from django.conf import settings
from django.contrib.auth import logout
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_http_methods, require_POST

from incident_reporting.staff.decorators import staff_required
from incident_reporting.staff.forms_auth import SignInForm
from incident_reporting.staff.middleware import EXPIRED_QUERY
from incident_reporting.staff.services import auth

QUEUE_ROUTE = "moderation:queue"
STAFF_PATH_PREFIX = "/staff/"
STATUS_REFUSED = 429
STATUS_INVALID = 400
STATUS_NO_CONTENT = 204


def safe_next(request: HttpRequest, candidate: str) -> str:
    """The ``next`` target when it is a local ``/staff/`` path, otherwise the queue (SR-065)."""
    allowed = (
        candidate.startswith(STAFF_PATH_PREFIX)
        and "\\" not in candidate
        and url_has_allowed_host_and_scheme(
            candidate, allowed_hosts={request.get_host()}, require_https=request.is_secure()
        )
    )
    return candidate if allowed else reverse(QUEUE_ROUTE)


@staff_required
def staff_home(request: HttpRequest) -> HttpResponse:
    """The staff entry point: straight to the queue."""
    return redirect(QUEUE_ROUTE)


def _sign_in_page(
    request: HttpRequest, form: SignInForm, *, status: int = 200, error: str = ""
) -> HttpResponse:
    context = {
        "form": form,
        "error": error,
        "expired": request.GET.get(EXPIRED_QUERY) == "1",
    }
    return render(request, "staff/sign_in.html", context, status=status)


@require_http_methods(["GET", "POST"])
def sign_in(request: HttpRequest) -> HttpResponse:
    """GET shows the form. POST signs in: 303 to ``next`` or the queue, 400 or 429 otherwise."""
    if request.user.is_authenticated and request.user.is_active:
        return redirect(QUEUE_ROUTE)
    if request.method == "GET":
        initial_next = safe_next(request, request.GET.get("next", ""))
        return _sign_in_page(request, SignInForm(initial={"next": initial_next}))

    form = SignInForm(request.POST)
    data = form.cleaned_data if form.is_valid() else {}
    target = safe_next(request, str(data.get("next", "")))
    result = auth.sign_in(request, str(data.get("email", "")), str(data.get("password", "")))
    if result.outcome == auth.SignInOutcome.OK:
        return HttpResponseRedirect(target, status=303)
    retry = SignInForm(initial={"next": target})  # the password is never sent back
    if result.outcome == auth.SignInOutcome.REFUSED:
        return _sign_in_page(request, retry, status=STATUS_REFUSED, error="refused")
    return _sign_in_page(request, retry, status=STATUS_INVALID, error="invalid")


@staff_required
@require_POST
def sign_out(request: HttpRequest) -> HttpResponse:
    """End the session and delete the cookie (SR-054)."""
    logout(request)
    response = HttpResponseRedirect(reverse("staff:sign_in"), status=303)
    response.delete_cookie(settings.SESSION_COOKIE_NAME)
    return response


@staff_required(problem_json=True)
@require_POST
def extend_session(request: HttpRequest) -> HttpResponse:
    """Keep the session alive. The middleware has already moved ``last_activity`` (and refused
    a session past the absolute limit with 401), so there is nothing else to do (SR-053)."""
    return HttpResponse(status=STATUS_NO_CONTENT)
