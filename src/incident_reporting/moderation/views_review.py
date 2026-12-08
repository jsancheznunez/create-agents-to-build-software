"""Approve, reject and photo decisions (contract 2.2 and 5, STORY-021, STORY-022).

Domain errors are mapped to HTTP here, in one place: 404 for an unknown report or photo, 409 for a
change somebody else made first or a transition that is not allowed, 400 for input the person can
fix. A failed POST shows the report page again with the message and keeps the entered values.
"""

from __future__ import annotations

from django.contrib import messages
from django.http import Http404, HttpRequest, HttpResponse, HttpResponseRedirect
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format
from django.views.decorators.http import require_POST

from incident_reporting.moderation import forms_review as texts
from incident_reporting.moderation.forms_review import ApproveForm, PhotoDecisionForm, RejectForm
from incident_reporting.moderation.views_detail import render_detail, staff_actor
from incident_reporting.photos.errors import PhotoNotFound
from incident_reporting.photos.models import PhotoDecision
from incident_reporting.reports.domain.enums import RejectionReason
from incident_reporting.reports.errors import (
    ConcurrentChange,
    InvalidInput,
    PublishPreconditionFailed,
    ReportLocked,
    ReportNotFound,
    TransitionNotAllowed,
)
from incident_reporting.reports.selectors import staff
from incident_reporting.reports.services import moderation
from incident_reporting.staff.decorators import staff_required

STATUS_SEE_OTHER = 303
STATUS_INVALID = 400
STATUS_CONFLICT = 409
NOT_ALLOWED = "This status change is not allowed."
ANONYMISED = "This report was anonymised and can no longer be changed."


def _see_other(route: str, **kwargs: int) -> HttpResponse:
    return HttpResponseRedirect(reverse(route, kwargs=kwargs or None), status=STATUS_SEE_OTHER)


def _already_reviewed(error: ConcurrentChange) -> str:
    when = date_format(timezone.localtime(error.decided_at), "DATETIME_FORMAT")
    return f"This report was already reviewed by {error.decided_by} at {when} ET."


def _waiting_message(headline: str) -> str:
    waiting = staff.queue_count()
    noun = "report" if waiting == 1 else "reports"
    return f"{headline} {waiting} {noun} waiting for review."


@staff_required
@require_POST
def approve(request: HttpRequest, id: int) -> HttpResponse:
    """Publish the report: needs a map point and every photo decided."""
    form = ApproveForm(request.POST)
    if not form.is_valid():
        return render_detail(request, id, status=STATUS_INVALID, approve_form=form)
    try:
        moderation.approve_report(
            id, staff_actor(request), form.expected, form.cleaned_data["public_note"]
        )
    except ReportNotFound:
        raise Http404 from None
    except ConcurrentChange as error:
        return render_detail(request, id, status=STATUS_CONFLICT, errors=[_already_reviewed(error)])
    except TransitionNotAllowed:
        return render_detail(request, id, status=STATUS_CONFLICT, errors=[NOT_ALLOWED])
    except PublishPreconditionFailed as error:
        message = (
            texts.NEEDS_MAP_POINT if error.code == "no_map_point" else texts.NEEDS_PHOTO_DECISIONS
        )
        return render_detail(
            request, id, status=STATUS_INVALID, approve_form=form, errors=[message]
        )
    except InvalidInput:
        form.add_error("public_note", texts.NOTE_TOO_LONG)
        return render_detail(request, id, status=STATUS_INVALID, approve_form=form)
    messages.success(request, _waiting_message("Report published."))
    return _see_other("moderation:queue")


@staff_required
@require_POST
def reject(request: HttpRequest, id: int) -> HttpResponse:
    """Refuse to publish the report. A reason is required, and an original for a duplicate."""
    form = RejectForm(request.POST)
    if not form.is_valid():
        return render_detail(request, id, status=STATUS_INVALID, reject_form=form)
    try:
        moderation.reject_report(
            id,
            staff_actor(request),
            form.expected,
            RejectionReason(form.cleaned_data["reason"]),
            form.cleaned_data["duplicate_reference"] or None,
            form.cleaned_data["public_note"],
        )
    except ReportNotFound:
        raise Http404 from None
    except ConcurrentChange as error:
        return render_detail(request, id, status=STATUS_CONFLICT, errors=[_already_reviewed(error)])
    except TransitionNotAllowed:
        return render_detail(request, id, status=STATUS_CONFLICT, errors=[NOT_ALLOWED])
    except InvalidInput as error:
        message = (
            texts.DUPLICATE_REFERENCE
            if error.field == "duplicate_reference"
            else texts.NOTE_TOO_LONG
        )
        form.add_error(
            "duplicate_reference" if error.field == "duplicate_reference" else "public_note",
            message,
        )
        return render_detail(request, id, status=STATUS_INVALID, reject_form=form)
    messages.success(request, _waiting_message("Report rejected."))
    return _see_other("moderation:queue")


@staff_required
@require_POST
def photo_decision(request: HttpRequest, id: int, photo_id: int) -> HttpResponse:
    """Approve or hide one photo. Takes effect at once, also on a published report."""
    form = PhotoDecisionForm(request.POST)
    if not form.is_valid():
        errors = [str(text) for texts_ in form.errors.values() for text in texts_]
        return render_detail(request, id, status=STATUS_INVALID, errors=errors)
    try:
        moderation.decide_photo(
            id, photo_id, PhotoDecision(form.cleaned_data["decision"]), staff_actor(request)
        )
    except (ReportNotFound, PhotoNotFound):
        raise Http404 from None
    except ReportLocked:
        return render_detail(request, id, status=STATUS_CONFLICT, errors=[ANONYMISED])
    except InvalidInput:
        return render_detail(request, id, status=STATUS_INVALID, errors=[texts.CHOOSE_REASON])
    messages.success(request, "Photo decision saved.")
    return _see_other("moderation:report", id=id)
