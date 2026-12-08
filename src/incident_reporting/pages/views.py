"""Home, About and Privacy views (contract 2.1, STORY-002 AC3, STORY-018)."""

from __future__ import annotations

from django.conf import settings
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils import translation
from django.views.decorators.http import require_safe

from incident_reporting.catalog import selectors as catalog


def current_language() -> str:
    """The active public language code (``en`` or ``es``)."""
    return translation.get_language() or settings.LANGUAGE_CODE


@require_safe
def home(request: HttpRequest) -> HttpResponse:
    """The home page with the official-channel text (STORY-002 AC3)."""
    official = catalog.site_text("official_channel", current_language())
    return render(request, "pages/home.html", {"official_channel": official.value})


@require_safe
def about(request: HttpRequest) -> HttpResponse:
    """Independence, the 911 and official-channel texts with their verification dates."""
    lang = current_language()
    context = {
        "emergency_line1": catalog.site_text("emergency_line1", lang).value,
        "emergency_line2": catalog.site_text("emergency_line2", lang).value,
        "official": catalog.site_text("official_channel", lang),
        "hours": catalog.site_text("hours_311", lang),
    }
    return render(request, "pages/about.html", context)


@require_safe
def privacy(request: HttpRequest) -> HttpResponse:
    """The privacy notice. The retention period is read from the setting (STORY-018 AC4)."""
    return render(request, "pages/privacy.html", {"months": catalog.retention_months()})
