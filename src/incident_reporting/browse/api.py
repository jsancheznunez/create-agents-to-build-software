"""The public map-points API (contract 6, STORY-014, REQ-133).

Read-only and public. The data come from ``reports.selectors.public.map_points`` and carry the
rounded point only. The response is ``no-cache`` (added by the security middleware, SR-033).
"""

from __future__ import annotations

import re
from typing import cast

from django.conf import settings
from django.http import HttpRequest, JsonResponse
from django.utils import translation
from django.views.decorators.http import require_safe

from incident_reporting.reports.selectors import public
from incident_reporting.reports.selectors.public import StatusGroup

PROBLEM_CONTENT_TYPE = "application/problem+json"
VALIDATION_PROBLEM = "/problems/validation"
STATUS_GROUPS = ("open", "done", "all")
CATEGORY_RE = re.compile(r"[a-z0-9_]{2,40}")
MAX_CATEGORIES = 30


def _problem(errors: list[tuple[str, str]]) -> JsonResponse:
    """A 400 RFC 9457 document naming each bad parameter."""
    field, message = errors[0]
    payload = {
        "type": VALIDATION_PROBLEM,
        "title": "Validation failed",
        "status": 400,
        "detail": f"{field} {message}",
        "errors": [{"field": name, "message": text} for name, text in errors],
    }
    return JsonResponse(payload, status=400, content_type=PROBLEM_CONTENT_TYPE)


def parse_filters(request: HttpRequest) -> tuple[StatusGroup, list[str], list[tuple[str, str]]]:
    """``(status group, category codes, errors)`` from the query string. Unknown codes that match
    the pattern are accepted here and ignored by the selector (contract 4.6)."""
    errors: list[tuple[str, str]] = []
    status = request.GET.get("status", "all")
    if status not in STATUS_GROUPS:
        errors.append(("status", "must be one of open, done, all"))
        status = "all"
    categories = request.GET.getlist("category")
    if len(categories) > MAX_CATEGORIES or not all(CATEGORY_RE.fullmatch(c) for c in categories):
        errors.append(("category", "must be category codes of 2 to 40 letters, digits or _"))
        categories = []
    return cast(StatusGroup, status), categories, errors


@require_safe
def map_points(request: HttpRequest) -> JsonResponse:
    """Published reports for the browse map: newest first, capped at ``MAP_MARKER_CAP``."""
    status, categories, errors = parse_filters(request)
    if errors:
        return _problem(errors)
    lang = translation.get_language() or settings.LANGUAGE_CODE
    result = public.map_points(
        lang, categories=categories, status_group=status, cap=settings.MAP_MARKER_CAP
    )
    return JsonResponse(
        {
            "total": result.total,
            "shown": result.shown,
            "capped": result.capped,
            "points": result.points,
        }
    )
