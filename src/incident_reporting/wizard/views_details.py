"""Wizard step 3: details and photos, and the draft thumbnail (contract 4.3, STORY-007, STORY-008).

Photos are processed and staged while this step is submitted, so a later error or a failed submit
never loses them. Order of checks (contract 4.3): files over the size cap were already skipped by
the upload handler, then the ``UPLOAD`` throttle counts the files before any decode, then the
three-photo cap, then each file goes through the pipeline.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from django.conf import settings
from django.http import Http404, HttpRequest, HttpResponse
from django.utils.translation import pgettext
from django.views.decorators.http import require_http_methods, require_safe

from incident_reporting.core import throttle
from incident_reporting.photos import services as photo_services
from incident_reporting.photos.errors import PhotoTooLarge, PhotoTypeNotAllowed, StagingFull
from incident_reporting.photos.upload import skipped_uploads, upload_was_stopped
from incident_reporting.photos.views import CACHE_PRIVATE, image_response
from incident_reporting.reports.domain.rules import PHOTOS_MAX
from incident_reporting.wizard import draft as drafts
from incident_reporting.wizard.draft import DraftData
from incident_reporting.wizard.forms_details import DetailsForm, lenient_values, today
from incident_reporting.wizard.steps import gate, render_step, see_other, switch_language

TEMPLATE = "wizard/details.html"
ACTION_BACK = "back"
STATUS_TOO_MANY_REQUESTS = 429
STATUS_UNAVAILABLE = 503


def _message_size(name: str) -> str:
    return pgettext("details.photos.size", "%(name)s is larger than 10 MB.") % {"name": name}


def _message_type(name: str) -> str:
    return pgettext("details.photos.type", "%(name)s is not a JPEG, PNG or WebP image.") % {
        "name": name
    }


def _message_max() -> str:
    return pgettext("details.photos.max", "You can add up to 3 photos.")


def _message_limit() -> str:
    return pgettext(
        "details.photos.limit",
        "You have added too many photos for now. Try again later. Your report is kept.",
    )


def _message_busy() -> str:
    return pgettext(
        "details.photos.busy",
        "Photos cannot be added right now. Try again later. Your report is kept.",
    )


@dataclass
class StageOutcome:
    """Messages for the files of one request, and the HTTP status they call for (200: none)."""

    errors: list[str] = field(default_factory=list)
    status: int = 200


def _stage_files(request: HttpRequest, draft: DraftData) -> StageOutcome:
    """Process the uploaded files into the draft. Valid files are kept even if others fail."""
    outcome = StageOutcome()
    if not settings.FEATURE_PHOTOS:
        return outcome
    files = request.FILES.getlist("photos")
    outcome.errors.extend(_message_size(name) for name in skipped_uploads(request))
    received = len(files) + len(skipped_uploads(request))
    if (
        received
        and not throttle.hit(throttle.ThrottleScope.UPLOAD, request, amount=received).allowed
    ):
        return StageOutcome([_message_limit()], STATUS_TOO_MANY_REQUESTS)
    room = PHOTOS_MAX - len(draft["photos"])
    for index, uploaded in enumerate(files):
        if index >= room:
            outcome.errors.append(_message_max())
            break
        try:
            staged = photo_services.process_upload(uploaded)
        except PhotoTooLarge as error:
            outcome.errors.append(_message_size(error.file_name))
        except PhotoTypeNotAllowed as error:
            outcome.errors.append(_message_type(error.file_name))
        except StagingFull:
            outcome.errors.append(_message_busy())
            outcome.status = STATUS_UNAVAILABLE
            break
        else:
            draft["photos"].append(
                {
                    "token": staged.token,
                    "name": staged.original_name,
                    "width": staged.width,
                    "height": staged.height,
                    "bytes": staged.byte_size,
                }
            )
    return outcome


def _initial(draft: DraftData) -> dict[str, Any]:
    return {
        "description": draft["description"],
        "noticed_on": draft["noticed_on"],
        "email": draft["email"],
    }


def _render(
    request: HttpRequest,
    form: DetailsForm,
    draft: DraftData,
    *,
    status: int = 200,
) -> HttpResponse:
    context = {
        "form": form,
        "draft": draft,
        "photos": draft["photos"],
        "photos_enabled": settings.FEATURE_PHOTOS,
        "free_slots": range(max(PHOTOS_MAX - len(draft["photos"]), 0)),
        "photos_max": PHOTOS_MAX,
        "today": today().isoformat(),
    }
    return render_step(request, TEMPLATE, context, status=status)


def _too_large(request: HttpRequest) -> HttpResponse:
    """413: the stream passed the total cap. The draft is untouched (STORY-008 AC7)."""
    return render_step(
        request,
        "wizard/upload_too_large.html",
        {
            "title": pgettext("err.413.title", "Upload too large"),
            "message": pgettext(
                "err.413", "The upload is too large. Go back and add fewer or smaller photos."
            ),
        },
        status=413,
    )


def _remove_photo(request: HttpRequest, draft: DraftData) -> HttpResponse:
    """Remove one staged photo of this draft. A token that is not this draft's is ignored."""
    draft.update(lenient_values(request.POST))  # type: ignore[typeddict-item]
    token = drafts.owned_token(request.session, request.POST.get("remove_photo", ""))
    if token is not None:
        photo_services.discard_staged(token)
        draft["photos"] = [item for item in draft["photos"] if item["token"] != token]
    drafts.save(request.session, draft)
    return _render(request, DetailsForm(initial=_initial(draft)), draft)


@require_http_methods(["GET", "HEAD", "POST"])
def details(request: HttpRequest) -> HttpResponse:
    """Describe the issue, give an optional date and add up to three photos."""
    draft, redirect = gate(request, needs="wizard:details")
    if redirect is not None or draft is None:
        return redirect or see_other("wizard:check")
    if request.method != "POST":
        return _render(request, DetailsForm(initial=_initial(draft)), draft)
    if upload_was_stopped(request):
        return _too_large(request)

    if "remove_photo" in request.POST:
        return _remove_photo(request, draft)
    leaving = request.POST.get("action") == ACTION_BACK
    switching = bool(request.POST.get("switch_language"))
    if leaving or switching:
        draft.update(lenient_values(request.POST))  # type: ignore[typeddict-item]
        drafts.save(request.session, draft)
        switched = switch_language(request, "wizard:details") if switching else None
        if switched is not None:
            return switched
        if leaving:
            return see_other("wizard:where")

    outcome = _stage_files(request, draft)
    form = DetailsForm(request.POST)
    form.is_valid()  # runs the field checks; photo messages are added next
    for message in outcome.errors:
        form.add_error("photos", message)
    draft.update(lenient_values(request.POST))  # type: ignore[typeddict-item]
    if form.errors:
        drafts.save(request.session, draft)
        status = outcome.status if outcome.status != 200 else 400
        return _render(request, form, draft, status=status)
    draft.update(form.draft_values())  # type: ignore[typeddict-item]
    drafts.save(request.session, draft)
    return see_other("wizard:review")


@require_safe
def draft_thumbnail(request: HttpRequest, token: str) -> HttpResponse:
    """The thumbnail of a photo staged in this session's draft, and nothing else (SR-096)."""
    drafts.load(request.session)  # an expired draft is dropped first
    owned = drafts.owned_token(request.session, token)
    path = photo_services.staged_thumbnail_path(owned) if owned else None
    if path is None:
        raise Http404
    return image_response(path, cache_control=CACHE_PRIVATE)
