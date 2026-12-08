"""Catalog selectors (contract 9.3): categories and configurable texts, with a language fallback.

Text lookup order: the requested language, then English, then the built-in gettext default, so the
safety texts are never empty (STORY-001, STORY-002, ADR-011).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from django.conf import settings
from django.utils import translation
from django.utils.translation import pgettext_lazy

from incident_reporting.catalog.models import (
    AppSettings,
    Category,
    CategoryTranslation,
    SiteTextEntry,
)

FALLBACK_LANGUAGE = "en"

# Built-in defaults for the four configurable texts (ui-spec section 6). Safety texts never empty.
_DEFAULT_TEXTS = {
    "emergency_line1": pgettext_lazy(
        "shell.emergency.line1", "Emergency, or a crime or fire in progress? Call 911."
    ),
    "emergency_line2": pgettext_lazy(
        "shell.emergency.line2",
        "If you cannot speak safely, you can text 911. This app is not monitored for emergencies.",
    ),
    "official_channel": pgettext_lazy(
        "official.text",
        "This is an independent community tool. It is not an official Miami-Dade County "
        "service and does not send your report to the County. To request County service, call "
        "311 (or 305-468-5900) or visit miamidade.gov/311. Some cities, such as Miami Beach, "
        "have their own channels.",
    ),
    "hours_311": pgettext_lazy(
        "official.hours", "311 hours: Mon-Fri 7am-7pm, Sat 8am-5pm (may change)."
    ),
}


@dataclass(frozen=True, slots=True)
class CategoryView:
    code: str
    name: str
    description: str
    emergency_hint: str | None
    is_active: bool


@dataclass(frozen=True, slots=True)
class SiteText:
    key: str
    value: str
    last_verified_on: date | None


def _pick(rows: dict[str, CategoryTranslation], lang: str) -> CategoryTranslation | None:
    """The translation in ``lang``, else English, else any (an admin form requires EN and ES)."""
    return rows.get(lang) or rows.get(FALLBACK_LANGUAGE) or next(iter(rows.values()), None)


def _view(category: Category, rows: dict[str, CategoryTranslation], lang: str) -> CategoryView:
    chosen = _pick(rows, lang)
    return CategoryView(
        code=category.code,
        name=chosen.name if chosen else category.code,
        description=(chosen.description or "") if chosen else "",
        emergency_hint=chosen.emergency_hint if chosen else None,
        is_active=category.is_active,
    )


def _translations_by_category(category_ids: list[int]) -> dict[int, dict[str, CategoryTranslation]]:
    grouped: dict[int, dict[str, CategoryTranslation]] = {}
    for row in CategoryTranslation.objects.filter(category_id__in=category_ids):
        grouped.setdefault(row.category_id, {})[row.lang] = row
    return grouped


def active_categories(lang: str) -> list[CategoryView]:
    """Active categories ordered ``(is_fallback, sort_order, id)``: "Other" is always last."""
    categories = list(
        Category.objects.filter(is_active=True).order_by("is_fallback", "sort_order", "id")
    )
    rows = _translations_by_category([category.pk for category in categories])
    return [_view(category, rows.get(category.pk, {}), lang) for category in categories]


def category_by_code(code: str, lang: str) -> CategoryView | None:
    """Any category by code, active or not (``is_active`` tells the caller)."""
    category = Category.objects.filter(code=code).first()
    if category is None:
        return None
    return _view(category, _translations_by_category([category.pk]).get(category.pk, {}), lang)


def category_names(lang: str) -> dict[int, str]:
    """Names of every category by id, for list pages (one query, no N+1)."""
    codes = dict(Category.objects.values_list("id", "code"))
    names = dict(codes)
    for category_id, rows in _translations_by_category(list(codes)).items():
        chosen = _pick(rows, lang)
        if chosen:
            names[category_id] = chosen.name
    return names


def category_name(category_id: int, lang: str) -> str:
    """The name of one category in ``lang`` (English fallback); empty when it does not exist."""
    return category_names(lang).get(category_id, "")


def site_text(key: str, lang: str) -> SiteText:
    """The text for ``key``: requested language, then English, then the built-in default."""
    rows = {
        row.lang: row
        for row in SiteTextEntry.objects.filter(key=key, lang__in={lang, FALLBACK_LANGUAGE})
    }
    row = rows.get(lang) or rows.get(FALLBACK_LANGUAGE)
    if row is not None and row.value:
        return SiteText(key=key, value=row.value, last_verified_on=row.last_verified_on)
    with translation.override(lang):
        default = str(_DEFAULT_TEXTS.get(key, ""))
    return SiteText(key=key, value=default, last_verified_on=None)


def retention_months() -> int:
    """The effective retention period: the saved value once an administrator has saved it
    (``updated_by`` is set), before that ``RETENTION_MONTHS_DEFAULT`` from the environment."""
    saved = AppSettings.objects.filter(id=1, updated_by__isnull=False).first()
    if saved is not None:
        return int(saved.retention_months)
    return int(settings.RETENTION_MONTHS_DEFAULT)
