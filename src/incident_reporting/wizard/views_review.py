"""Wizard step 4 and the confirmation: review, submit, done (contract 4.4, STORY-010, STORY-011).

Submit order (ADR-008): the honeypot and the minimum time first, then the ``SUBMIT`` throttle, then
the service. A bot gets a normal-looking confirmation with a random reference that is not stored.
"""

from __future__ import annotations

import logging
from datetime import date
from decimal import Decimal
from typing import Any

from django.conf import settings
from django.db import OperationalError
from django.http import HttpRequest, HttpResponse
from django.utils.translation import pgettext
from django.views.decorators.http import require_POST, require_safe

from incident_reporting.catalog.selectors import category_by_code
from incident_reporting.core import throttle
from incident_reporting.photos import services as photo_services
from incident_reporting.photos.errors import PhotoError
from incident_reporting.reports.domain.references import format_reference, new_reference
from incident_reporting.reports.errors import InvalidInput
from incident_reporting.reports.services.submission import SubmissionData, submit_report
from incident_reporting.wizard import draft as drafts
from incident_reporting.wizard.draft import DraftData
from incident_reporting.wizard.forms_details import parse_date
from incident_reporting.wizard.steps import gate, language, render_step, see_other

logger = logging.getLogger(__name__)

REVIEW_TEMPLATE = "wizard/review.html"
STATUS_TOO_MANY_REQUESTS = 429
STATUS_UNAVAILABLE = 503
# The step that owns each field, for a server-side validation failure at submit.
FIELD_STEP = {
    "category": "wizard:where",
    "lat": "wizard:where",
    "location_text": "wizard:where",
    "description": "wizard:details",
    "noticed_on": "wizard:details",
    "email": "wizard:details",
    "photos": "wizard:details",
}


def _staged(draft: DraftData) -> list[photo_services.StagedPhoto]:
    """The draft's photos whose staged files still exist (the worker removes old ones)."""
    return [
        photo_services.StagedPhoto(
            item["token"], item["name"], item["width"], item["height"], item["bytes"]
        )
        for item in draft["photos"]
        if photo_services.staged_exists(item["token"])
    ]


def _review_context(request: HttpRequest, draft: DraftData) -> dict[str, Any] | None:
    """What the review page shows, or ``None`` when the draft names an unusable category."""
    category = category_by_code(draft["category"] or "", language())
    if category is None or not category.is_active:
        return None
    noticed = parse_date(draft["noticed_on"] or "")
    return {
        "draft": draft,
        "category": category,
        "has_point": drafts.has_point(draft),
        "noticed_on": noticed,
        "photos": _staged(draft),
        "email": draft["email"] if settings.FEATURE_EMAIL_UPDATES else None,
        "photos_enabled": settings.FEATURE_PHOTOS,
    }


def _show_review(
    request: HttpRequest, draft: DraftData, *, error: str | None = None, status: int = 200
) -> HttpResponse:
    context = _review_context(request, draft)
    if context is None:
        return see_other("wizard:where")
    context["error"] = error
    return render_step(request, REVIEW_TEMPLATE, context, status=status)


@require_safe
def review(request: HttpRequest) -> HttpResponse:
    """Show every field with a Change link. A draft with a gap goes to the first open step."""
    draft, redirect = gate(request, needs="wizard:review")
    if redirect is not None or draft is None:
        return redirect or see_other("wizard:check")
    return _show_review(request, draft)


def _fake_confirmation(request: HttpRequest) -> HttpResponse:
    """A bot or a too-fast submit: no report, a random reference that is stored nowhere (SR-082)."""
    logger.info("honeypot_triggered", extra={"event": "honeypot_triggered"})
    drafts.discard(request.session)  # also removes the staged files: no photo is moved
    request.session[drafts.LAST_REFERENCE_KEY] = new_reference()
    return see_other("wizard:done")


def _submission_data(draft: DraftData) -> SubmissionData:
    lat = Decimal(draft["lat"]) if draft["lat"] is not None else None
    lng = Decimal(draft["lng"]) if draft["lng"] is not None else None
    noticed: date | None = parse_date(draft["noticed_on"] or "")
    return SubmissionData(
        category_code=draft["category"] or "",
        description=draft["description"] or "",
        location_text=draft["location_text"],
        lat=lat,
        lng=lng,
        noticed_on=noticed,
        language=language(),
        reporter_email=draft["email"] if settings.FEATURE_EMAIL_UPDATES else None,
    )


@require_POST
def submit(request: HttpRequest) -> HttpResponse:
    """Store the report once, however many times the button is pressed (STORY-010 AC5)."""
    if drafts.load(request.session) is None and request.session.get(drafts.LAST_REFERENCE_KEY):
        return see_other("wizard:done")  # a second press that arrived after the first finished
    draft, redirect = gate(request, needs="wizard:review")
    if redirect is not None or draft is None:
        return redirect or see_other("wizard:check")

    too_fast = drafts.age_seconds(draft) < settings.MIN_SUBMIT_SECONDS
    if request.POST.get("website") or too_fast:
        return _fake_confirmation(request)
    if not throttle.hit(throttle.ThrottleScope.SUBMIT, request).allowed:
        error = pgettext(
            "review.limit", "Too many reports from your connection. Please try again later."
        )
        return _show_review(request, draft, error=error, status=STATUS_TOO_MANY_REQUESTS)
    try:
        result = submit_report(_submission_data(draft), _staged(draft), draft["submission_token"])
    except OperationalError:
        error = pgettext("review.fail", "Your report was not sent. Please try again.")
        return _show_review(request, draft, error=error, status=STATUS_UNAVAILABLE)
    except InvalidInput as problem:
        return see_other(FIELD_STEP.get(problem.field, "wizard:where"))
    except PhotoError:
        return see_other("wizard:details")
    drafts.discard(request.session, remove_files=False)  # the photos belong to the report now
    request.session[drafts.LAST_REFERENCE_KEY] = result.reference
    return see_other("wizard:done")


@require_safe
def done(request: HttpRequest) -> HttpResponse:
    """The confirmation. Reloading it shows the same reference and never submits again."""
    reference = request.session.get(drafts.LAST_REFERENCE_KEY)
    if not reference:
        return see_other("pages:home")
    return render_step(request, "wizard/done.html", {"reference": format_reference(reference)})
