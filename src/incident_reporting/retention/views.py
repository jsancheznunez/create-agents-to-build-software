"""Retention settings page and the manual run (contract 2.2, STORY-034 AC4). Administrators only."""

from __future__ import annotations

import logging
from typing import Any

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_http_methods, require_safe

from incident_reporting.catalog import selectors as catalog
from incident_reporting.retention import services
from incident_reporting.retention.models import RetentionRun, RetentionTrigger
from incident_reporting.staff.decorators import admin_required
from incident_reporting.staff.models import StaffUser

logger = logging.getLogger(__name__)

STATUS_SEE_OTHER = 303
STATUS_INVALID = 400
STATUS_CONFLICT = 409
STATUS_FAILED = 500
RECENT_RUNS = 5
CONFIRM_TEMPLATE = "retention/run_confirm.html"
SETTINGS_ROUTE = "retention:settings"
RUNNING_MESSAGE = "A retention run is already in progress. Try again in a few minutes."
FAILED_MESSAGE = (
    "The retention run failed and stopped part way. Some reports may already have been "
    "anonymised or deleted. Run it again to finish; repeating it is safe."
)
CONFIRM_MESSAGE = "Confirm the run to continue."


def _staff_user(request: HttpRequest) -> StaffUser:
    user = request.user
    if not isinstance(user, StaffUser):
        raise PermissionDenied
    return user


@admin_required
@require_safe
def settings_page(request: HttpRequest) -> HttpResponse:
    """The retention period, the last runs and the "Run retention now" button."""
    runs = RetentionRun.objects.select_related("triggered_by").order_by("-started_at", "-id")
    context = {"months": catalog.retention_months(), "runs": list(runs[:RECENT_RUNS])}
    return render(request, "retention/settings.html", context)


def _confirm_context(**extra: Any) -> dict[str, Any]:
    months = catalog.retention_months()
    would_anonymise, would_delete = services.preview(months)
    return {
        "months": months,
        "would_anonymise": would_anonymise,
        "would_delete": would_delete,
        **extra,
    }


@admin_required
@require_http_methods(["GET", "POST"])
def run_now(request: HttpRequest) -> HttpResponse:
    """GET: confirm page with the counts. POST with ``confirm=yes``: run and go back to settings."""
    if request.method == "GET":
        return render(request, CONFIRM_TEMPLATE, _confirm_context())
    if request.POST.get("confirm") != "yes":
        context = _confirm_context(error=CONFIRM_MESSAGE)
        return render(request, CONFIRM_TEMPLATE, context, status=STATUS_INVALID)
    try:
        result = services.run_retention(
            trigger=RetentionTrigger.MANUAL, actor_id=_staff_user(request).pk
        )
    except Exception:  # the service already logged and recorded the failure
        context = _confirm_context(error=FAILED_MESSAGE)
        return render(request, CONFIRM_TEMPLATE, context, status=STATUS_FAILED)
    if result.skipped:
        context = _confirm_context(error=RUNNING_MESSAGE)
        return render(request, CONFIRM_TEMPLATE, context, status=STATUS_CONFLICT)
    messages.success(
        request,
        f"Retention run finished: {result.anonymised} reports anonymised, "
        f"{result.deleted} reports deleted.",
    )
    return HttpResponseRedirect(reverse(SETTINGS_ROUTE), status=STATUS_SEE_OTHER)
