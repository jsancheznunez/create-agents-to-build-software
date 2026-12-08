"""Photo serving views (contract 7.2, SR-110, SR-111).

Files are served only through these views, after the permission check and before any
conditional-GET handling. Missing, hidden, unpublished and anonymised photos all give the same 404.
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

from django.http import FileResponse, Http404, HttpRequest, HttpResponse
from django.views.decorators.http import require_safe

from incident_reporting.photos import selectors
from incident_reporting.staff.decorators import staff_required

CACHE_PUBLIC = "no-cache"
CACHE_PRIVATE = "no-store"


def image_response(path: Path, *, cache_control: str) -> HttpResponse:
    """A JPEG response with the fixed header set (no sniffing, inline, same-origin only)."""
    response = FileResponse(path.open("rb"), content_type="image/jpeg")
    response["Content-Disposition"] = "inline"
    response["X-Content-Type-Options"] = "nosniff"
    response["Cross-Origin-Resource-Policy"] = "same-origin"
    response["Cache-Control"] = cache_control
    # A streaming response is served like any other; the view decorators are typed on HttpResponse.
    return cast(HttpResponse, response)


@require_safe
def public_photo(request: HttpRequest, photo_public_id: str) -> HttpResponse:
    path = selectors.public_file(photo_public_id, thumbnail=False)
    if path is None:
        raise Http404
    return image_response(path, cache_control=CACHE_PUBLIC)


@require_safe
def public_thumb(request: HttpRequest, photo_public_id: str) -> HttpResponse:
    path = selectors.public_file(photo_public_id, thumbnail=True)
    if path is None:
        raise Http404
    return image_response(path, cache_control=CACHE_PUBLIC)


@staff_required
@require_safe
def staff_photo(request: HttpRequest, photo_id: int) -> HttpResponse:
    path = selectors.staff_file(photo_id, thumbnail=False)
    if path is None:
        raise Http404
    return image_response(path, cache_control=CACHE_PRIVATE)


@staff_required
@require_safe
def staff_thumb(request: HttpRequest, photo_id: int) -> HttpResponse:
    path = selectors.staff_file(photo_id, thumbnail=True)
    if path is None:
        raise Http404
    return image_response(path, cache_control=CACHE_PRIVATE)
