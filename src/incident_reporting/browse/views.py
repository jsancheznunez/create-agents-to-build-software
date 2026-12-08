"""Browse: the list of published reports and the public report page (STORY-014, STORY-016).

Both read only through ``reports.selectors.public`` and ``photos.selectors`` (the privacy firewall,
REQ-121). The list is the complete view; the map next to it is capped and loads its points from the
map-points API.
"""

from __future__ import annotations

from urllib.parse import urlencode

from django.conf import settings
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils import translation
from django.views.decorators.http import require_safe

from incident_reporting.browse.api import parse_filters
from incident_reporting.photos import selectors as photo_selectors
from incident_reporting.reports.selectors import public

STATUS_NOT_FOUND = 404


def _language() -> str:
    return translation.get_language() or settings.LANGUAGE_CODE


def _page_number(request: HttpRequest) -> int:
    raw = request.GET.get("page", "1")
    return int(raw) if raw.isdigit() and int(raw) >= 1 else 1


def _filter_query(status: str, categories: list[str]) -> str:
    """The filters that are in effect, as a query string (also used by the map's API call)."""
    pairs = [("status", status)] if status != "all" else []
    pairs.extend(("category", code) for code in categories)
    return urlencode(pairs)


@require_safe
def report_list(request: HttpRequest) -> HttpResponse:
    """Published reports, newest first, 20 per page, with the map above or beside them."""
    status, categories, errors = parse_filters(request)
    if errors:  # the page ignores a bad parameter; only the API refuses it
        status, categories = "all", []
    number = _page_number(request)
    page = public.list_published(_language(), number, categories=categories, status_group=status)
    if page.total > 0 and number > page.pages:
        raise Http404
    filter_query = _filter_query(status, categories)
    base_query = f"{filter_query}&" if filter_query else ""
    context = {
        "page": page,
        "filtered": bool(filter_query),
        "api_query": filter_query,
        "base_query": base_query,
        "previous_page": page.page - 1 if page.page > 1 else None,
        "next_page": page.page + 1 if page.page < page.pages else None,
        "map_capped": page.total > settings.MAP_MARKER_CAP,
        "marker_cap": settings.MAP_MARKER_CAP,
    }
    return render(request, "browse/list.html", context)


def _not_available(request: HttpRequest) -> HttpResponse:
    """The same 404 page for a missing, unpublished or rejected report (``report.na``)."""
    return render(request, "browse/report.html", {"report": None}, status=STATUS_NOT_FOUND)


@require_safe
def report_detail(request: HttpRequest, public_id: str) -> HttpResponse:
    """One published report. Submitted, rejected and unknown reports are all the same 404."""
    report = public.get_published(public_id, _language())
    if report is None:
        return _not_available(request)
    photos = [] if report.anonymised else photo_selectors.public_photos(report.report_pk)
    context = {"report": report, "photos": photos, "photo_total": len(photos)}
    return render(request, "browse/report.html", context)
