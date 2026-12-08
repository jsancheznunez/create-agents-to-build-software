"""The staff report page: the report, its photos, the actions and the history (STORY-021 to 025)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from django.core.exceptions import PermissionDenied
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_safe

from incident_reporting.moderation.forms_review import ApproveForm, RejectForm
from incident_reporting.photos import selectors as photo_selectors
from incident_reporting.photos.models import PhotoDecision
from incident_reporting.reports.domain.enums import ReportStatus
from incident_reporting.reports.selectors import staff
from incident_reporting.reports.services.events import Actor
from incident_reporting.staff.decorators import staff_required
from incident_reporting.staff.models import StaffUser

TEMPLATE = "moderation/report_detail.html"
DECISION_LABELS = {
    PhotoDecision.PENDING: "Not decided",
    PhotoDecision.APPROVED: "Approved",
    PhotoDecision.HIDDEN: "Hidden",
}


@dataclass(frozen=True, slots=True)
class PhotoRow:
    id: int
    position: int
    state: str
    decided: bool


def staff_actor(request: HttpRequest) -> Actor:
    """The signed-in staff member as an event actor. Never taken from the form (SR-073)."""
    user = request.user
    if not isinstance(user, StaffUser):
        raise PermissionDenied
    return Actor.staff(user)


def render_detail(
    request: HttpRequest,
    report_id: int,
    *,
    status: int = 200,
    errors: Sequence[str] = (),
    approve_form: ApproveForm | None = None,
    reject_form: RejectForm | None = None,
) -> HttpResponse:
    """Render the report page, fresh from the database. 404 when the report does not exist.

    ``errors`` are shown in an ErrorSummary at the top of the page (conflicts, preconditions).
    A bound form keeps the values the person entered.
    """
    report = staff.staff_report(report_id)
    if report is None:
        raise Http404
    photos = photo_selectors.staff_photos(report_id)
    initial = {
        "expected_status": report.status.value,
        "expected_changed_at": report.expected_changed_at,
    }
    undecided = sum(1 for photo in photos if photo.decision == PhotoDecision.PENDING)
    context: dict[str, Any] = {
        "report": report,
        "photos": [
            PhotoRow(
                photo.id,
                photo.position,
                DECISION_LABELS[photo.decision],
                photo.decision != PhotoDecision.PENDING,
            )
            for photo in photos
        ],
        "photo_total": len(photos),
        "history": staff.history(report_id),
        "errors": list(errors),
        "approve_form": approve_form or ApproveForm(initial=initial),
        "reject_form": reject_form or RejectForm(initial=initial),
        "is_submitted": report.status == ReportStatus.SUBMITTED,
        "missing_map_point": not report.has_map_point,
        "undecided_photos": undecided,
    }
    return render(request, TEMPLATE, context, status=status)


@staff_required
@require_safe
def report_detail(request: HttpRequest, id: int) -> HttpResponse:
    """One report with every private field staff need to decide."""
    return render_detail(request, id)
