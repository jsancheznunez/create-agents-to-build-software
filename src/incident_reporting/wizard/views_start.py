"""Wizard start: the emergency check, the 911 guidance and cancel (contract 2.1, 4.1).

The report form never opens until the person answers "No" to the emergency check. The answer is
kept only in the draft and is asked again for every report (STORY-003 AC5).
"""

from __future__ import annotations

from django.http import HttpRequest, HttpResponse
from django.urls import reverse
from django.views.decorators.http import require_http_methods, require_safe

from incident_reporting.core import throttle
from incident_reporting.wizard import draft as drafts
from incident_reporting.wizard.draft import DraftData
from incident_reporting.wizard.steps import (
    SeeOther,
    redirect_home,
    render_step,
    see_other,
    switch_language,
)

CHECK_TEMPLATE = "wizard/check.html"
ANSWER_YES = "yes"
ANSWER_UNSURE = "unsure"
ANSWER_NO = "no"
ANSWERS = (ANSWER_YES, ANSWER_UNSURE, ANSWER_NO)
GUIDANCE_ANSWERS = (ANSWER_YES, ANSWER_UNSURE)


@require_safe
def start(request: HttpRequest) -> HttpResponse:
    """Every "Report an issue" link lands here, then on the emergency check."""
    return see_other("wizard:check")


def _limited(request: HttpRequest) -> HttpResponse:
    """429: too many new drafts from this network (SEC-010). Nothing was created."""
    return render_step(request, CHECK_TEMPLATE, {"limited": True}, status=429)


def _new_draft(request: HttpRequest) -> DraftData | None:
    """Count the new draft against the ``DRAFT`` throttle, then create it (``None``: refused)."""
    if not throttle.hit(throttle.ThrottleScope.DRAFT, request).allowed:
        return None
    return drafts.create(request.session)


def _show_check(request: HttpRequest) -> HttpResponse:
    draft = drafts.load(request.session)
    if draft is None:
        draft = _new_draft(request)
        if draft is None:
            return _limited(request)
    draft["check_passed"] = False  # opening the check always asks again (STORY-003 AC5)
    drafts.save(request.session, draft)
    return render_step(request, CHECK_TEMPLATE, {})


def _answer_check(request: HttpRequest) -> HttpResponse:
    switched = switch_language(request, "wizard:check")
    if switched is not None:
        return switched
    answer = request.POST.get("answer", "")
    if answer not in ANSWERS:
        return render_step(request, CHECK_TEMPLATE, {"unanswered": True}, status=400)
    if answer in GUIDANCE_ANSWERS:
        return SeeOther(f"{reverse('wizard:call_911')}?answer={answer}")
    draft = drafts.load(request.session)
    if draft is None:
        draft = _new_draft(request)
        if draft is None:
            return _limited(request)
    draft["check_passed"] = True
    drafts.save(request.session, draft)
    return see_other("wizard:where")


@require_http_methods(["GET", "HEAD", "POST"])
def check(request: HttpRequest) -> HttpResponse:
    """Step 1: "Is anyone in danger?" Yes and Not sure show the 911 guidance."""
    if request.method == "POST":
        return _answer_check(request)
    return _show_check(request)


@require_safe
def call_911(request: HttpRequest) -> HttpResponse:
    """The 911 guidance for "Yes" and "Not sure". There is no way on from here but back."""
    answer = request.GET.get("answer", "")
    if answer not in GUIDANCE_ANSWERS:
        return see_other("wizard:check")
    return render_step(request, "wizard/call_911.html", {"answer": answer})


@require_http_methods(["GET", "HEAD", "POST"])
def cancel(request: HttpRequest) -> HttpResponse:
    """Ask before throwing away what was entered; the POST discards the draft and its photos."""
    if request.method == "POST":
        drafts.discard(request.session)
        return redirect_home()
    draft = drafts.load(request.session)
    if draft is None or not drafts.has_content(draft):
        return redirect_home()
    resume = drafts.first_incomplete(draft) or "wizard:review"
    if resume == "wizard:check":
        resume = "wizard:where"
    return render_step(request, "wizard/cancel.html", {"resume_url": reverse(resume)})
