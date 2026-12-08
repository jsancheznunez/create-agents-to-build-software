"""Helpers shared by every wizard step: gates, redirects and the in-flow language switch."""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.contrib import messages
from django.http import HttpRequest, HttpResponse
from django.http.response import HttpResponseRedirectBase
from django.shortcuts import render
from django.urls import reverse
from django.utils import translation
from django.utils.translation import pgettext

from incident_reporting.wizard import draft as drafts
from incident_reporting.wizard.draft import DraftData

PROGRESS_TOTAL = 4


class SeeOther(HttpResponseRedirectBase):
    """303: after a POST the browser follows with a GET (post-redirect-get, contract 1)."""

    status_code = 303


def see_other(url_name: str) -> HttpResponse:
    return SeeOther(reverse(url_name))


def language() -> str:
    return translation.get_language() or settings.LANGUAGE_CODE


def render_step(
    request: HttpRequest, template: str, context: dict[str, Any], *, status: int = 200
) -> HttpResponse:
    return render(request, template, context, status=status)


def switch_language(request: HttpRequest, step_url_name: str) -> HttpResponse | None:
    """Handle the language buttons inside a step form (ADR-006, STORY-017 AC3).

    The caller has saved the entered fields first. Returns the 303 back to the same step with the
    language cookie set, or ``None`` when the POST is not a language switch.
    """
    code = request.POST.get("switch_language", "")
    if code not in dict(settings.LANGUAGES):
        return None
    response = SeeOther(reverse(step_url_name))
    response.set_cookie(
        settings.LANGUAGE_COOKIE_NAME,
        code,
        max_age=settings.LANGUAGE_COOKIE_AGE,
        path=settings.LANGUAGE_COOKIE_PATH,
        domain=settings.LANGUAGE_COOKIE_DOMAIN,
        secure=bool(settings.LANGUAGE_COOKIE_SECURE),
        httponly=settings.LANGUAGE_COOKIE_HTTPONLY,
        samesite=settings.LANGUAGE_COOKIE_SAMESITE,
    )
    return response


def gate(request: HttpRequest, *, needs: str) -> tuple[DraftData | None, HttpResponse | None]:
    """Return the draft when the person may be on step ``needs``, else the redirect to send.

    A missing or expired draft, or an unanswered emergency check, goes to the check with the
    "answer this question first" message (STORY-003 AC4). Later steps with missing input go to
    the first incomplete step.
    """
    draft = drafts.load(request.session)
    if draft is None or not draft["check_passed"]:
        messages.info(request, pgettext("check.redirect", "Please answer this question first."))
        return None, see_other("wizard:check")
    incomplete = drafts.first_incomplete(draft)
    steps = ("wizard:where", "wizard:details", "wizard:review")
    if incomplete is not None and steps.index(needs) > steps.index(incomplete):
        return None, see_other(incomplete)
    return draft, None


def redirect_home() -> HttpResponse:
    return SeeOther(reverse("pages:home"))
