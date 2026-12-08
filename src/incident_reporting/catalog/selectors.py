"""Catalog selectors (contract 9.3). STUB from WP-001: built-in text defaults, no categories.

WP-003 builds the database-backed version with the language fallback chain.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from django.conf import settings
from django.utils.translation import pgettext_lazy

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


def active_categories(lang: str) -> list[CategoryView]:
    """Stub: no categories until WP-002 seeds them."""
    return []


def category_by_code(code: str, lang: str) -> CategoryView | None:
    return None


def category_name(category_id: int, lang: str) -> str:
    return ""


def site_text(key: str, lang: str) -> SiteText:
    """Return the built-in default for ``key`` (stub: the database is not consulted)."""
    return SiteText(key=key, value=str(_DEFAULT_TEXTS.get(key, "")), last_verified_on=None)


def retention_months() -> int:
    """Stub: the configured default."""
    return int(settings.RETENTION_MONTHS_DEFAULT)
