"""Wizard step 2: what and where (contract 4.2, STORY-004 to STORY-006)."""

from __future__ import annotations

from django.http import HttpRequest, HttpResponse
from django.views.decorators.http import require_http_methods

from incident_reporting.catalog.selectors import CategoryView, active_categories
from incident_reporting.wizard import draft as drafts
from incident_reporting.wizard.draft import DraftData
from incident_reporting.wizard.forms_where import WhereForm, lenient_values
from incident_reporting.wizard.steps import (
    gate,
    language,
    render_step,
    see_other,
    switch_language,
)

TEMPLATE = "wizard/where.html"
ACTION_BACK = "back"


def _initial(draft: DraftData, categories: list[CategoryView]) -> dict[str, str | None]:
    active = {item.code for item in categories}
    category = draft["category"] if draft["category"] in active else None
    return {
        "category": category,
        "lat": draft["lat"],
        "lng": draft["lng"],
        "location_source": draft["location_source"],
        "location_text": draft["location_text"],
    }


def _render(
    request: HttpRequest, form: WhereForm, categories: list[CategoryView], *, status: int = 200
) -> HttpResponse:
    return render_step(request, TEMPLATE, {"form": form, "categories": categories}, status=status)


@require_http_methods(["GET", "HEAD", "POST"])
def where(request: HttpRequest) -> HttpResponse:
    """Choose a category and give the location as a map point, in words, or both."""
    draft, redirect = gate(request, needs="wizard:where")
    if redirect is not None or draft is None:
        return redirect or see_other("wizard:check")
    categories = active_categories(language())
    if request.method != "POST":
        return _render(
            request,
            WhereForm(categories=categories, initial=_initial(draft, categories)),
            categories,
        )

    leaving = request.POST.get("action") == ACTION_BACK
    switching = bool(request.POST.get("switch_language"))
    if leaving or switching:
        draft.update(lenient_values(request.POST))  # type: ignore[typeddict-item]
        drafts.save(request.session, draft)
        if switching:
            switched = switch_language(request, "wizard:where")
            if switched is not None:
                return switched
        if leaving:
            return see_other("wizard:check")

    form = WhereForm(request.POST, categories=categories)
    if not form.is_valid():
        return _render(request, form, categories, status=400)
    draft.update(form.draft_values())  # type: ignore[typeddict-item]
    drafts.save(request.session, draft)
    return see_other("wizard:details")
