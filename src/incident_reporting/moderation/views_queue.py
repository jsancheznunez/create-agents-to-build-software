"""The review queue: SUBMITTED reports, oldest first (STORY-020)."""

from __future__ import annotations

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_safe

from incident_reporting.reports.selectors import staff
from incident_reporting.staff.decorators import staff_required


def _page_number(request: HttpRequest) -> int:
    raw = request.GET.get("page", "1")
    return int(raw) if raw.isdigit() else 1


@staff_required
@require_safe
def queue(request: HttpRequest) -> HttpResponse:
    """The reports waiting for review, oldest first, with a count."""
    page = staff.queue(_page_number(request))
    return render(request, "moderation/queue.html", {"page": page, "total": page.paginator.count})
