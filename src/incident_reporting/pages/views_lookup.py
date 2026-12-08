"""Lookup by reference number (contract 4.5, STORY-012, STORY-011 AC4).

The reference is a bearer secret, so it is only ever sent in a POST body and never put in a URL.
The ``LOOKUP`` throttle is counted before the report is read (SR-080).
"""

from __future__ import annotations

from typing import Any

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_http_methods

from incident_reporting.core import throttle
from incident_reporting.pages.forms import REFERENCE_PARSE_LENGTH, LookupForm
from incident_reporting.pages.views import current_language
from incident_reporting.reports.domain.references import format_reference, normalise_reference
from incident_reporting.reports.selectors import public

TEMPLATE = "pages/lookup.html"
STATUS_NOT_FOUND = 404
STATUS_RATE_LIMITED = 429


def _page(request: HttpRequest, context: dict[str, Any], status: int = 200) -> HttpResponse:
    return render(request, TEMPLATE, context, status=status)


@require_http_methods(["GET", "POST"])
def lookup(request: HttpRequest) -> HttpResponse:
    """GET shows the form. POST looks the reference up and shows the result for its state."""
    if request.method == "GET":
        return _page(request, {"form": LookupForm()})
    form = LookupForm(request.POST)
    if not form.is_valid():
        return _page(request, {"form": form}, status=400)

    throttled = throttle.hit(throttle.ThrottleScope.LOOKUP, request)
    if not throttled.allowed:
        response = _page(request, {"form": form, "rate_limited": True}, STATUS_RATE_LIMITED)
        response["Retry-After"] = str(throttled.retry_after_seconds)
        return response

    reference = normalise_reference(form.cleaned_data["reference"][:REFERENCE_PARSE_LENGTH])
    result = public.lookup(reference, current_language()) if reference else None
    if result is None or reference is None:
        return _page(request, {"form": form, "not_found": True}, STATUS_NOT_FOUND)
    context = {
        "form": form,
        "result": result,
        "reference_display": format_reference(reference),
        # The selector exposes the label, not the status code; the chip colour only needs the group.
        "chip_status": "APPROVED" if result.shows_disclaimer else "RESOLVED",
    }
    return _page(request, context)
