"""Catalog selectors: active categories and the site-text fallback chain (WP-003).

Covers STORY-004 AC1/AC5, STORY-001/002 configurable texts, REQ-144 (per-language rows).
"""

from __future__ import annotations

from datetime import date
from typing import Any

import pytest

from incident_reporting.catalog import selectors
from incident_reporting.catalog.models import (
    AppSettings,
    Category,
    CategoryTranslation,
    SiteTextEntry,
)
from tests.factories import ensure_reference_data, make_category, make_staff

pytestmark = pytest.mark.django_db

SAFETY_KEYS = ("emergency_line1", "emergency_line2", "official_channel", "hours_311")


@pytest.fixture(autouse=True)
def reference_data() -> None:
    ensure_reference_data()


def test_twelve_active_categories_with_other_last() -> None:
    categories = selectors.active_categories("en")
    assert len(categories) == 12
    assert categories[0].code == "pothole"
    assert categories[-1].code == "other"
    assert categories[-1].name == "Other non-emergency issue"
    assert all(c.is_active for c in categories)


def test_names_and_hints_follow_the_language() -> None:
    en = {c.code: c for c in selectors.active_categories("en")}
    es = {c.code: c for c in selectors.active_categories("es")}
    assert en["pothole"].name == "Pothole or road damage"
    assert es["pothole"].name == "Bache o daño en la calzada"
    assert es["pothole"].emergency_hint is not None
    assert "911" in es["pothole"].emergency_hint
    assert en["sidewalk"].emergency_hint is None
    assert en["sidewalk"].description


def test_an_inactive_category_is_not_offered_but_can_still_be_found() -> None:
    Category.objects.filter(code="animal").update(is_active=False)
    assert "animal" not in [c.code for c in selectors.active_categories("en")]
    found = selectors.category_by_code("animal", "en")
    assert found is not None
    assert not found.is_active
    assert selectors.category_by_code("nope", "en") is None


def test_the_order_is_fallback_then_sort_order_then_id() -> None:
    first = make_category("zzz_first", sort_order=1)
    tie_a = make_category("tie_a", sort_order=500)
    tie_b = make_category("tie_b", sort_order=500)
    codes = [c.code for c in selectors.active_categories("en")]
    assert codes[0] == first.code
    assert codes.index(tie_a.code) < codes.index(tie_b.code)
    assert codes[-1] == "other"  # "Other" stays last whatever its sort order
    Category.objects.filter(code="other").update(sort_order=0)
    assert selectors.active_categories("en")[-1].code == "other"


def test_a_category_without_a_spanish_name_shows_the_english_one() -> None:
    category = make_category("english_only")
    CategoryTranslation.objects.filter(category=category, lang="es").delete()
    es = {c.code: c.name for c in selectors.active_categories("es")}
    assert es["english_only"] == CategoryTranslation.objects.get(category=category, lang="en").name


def test_category_name_by_id() -> None:
    pothole = Category.objects.get(code="pothole")
    assert selectors.category_name(pothole.pk, "es") == "Bache o daño en la calzada"
    assert selectors.category_name(pothole.pk, "fr") == "Pothole or road damage"
    assert selectors.category_name(999_999, "en") == ""


@pytest.mark.parametrize("key", SAFETY_KEYS)
def test_site_text_comes_from_the_requested_language(key: str) -> None:
    en = selectors.site_text(key, "en")
    es = selectors.site_text(key, "es")
    assert en.key == key
    assert en.value
    assert es.value
    assert en.value != es.value
    assert en.last_verified_on is None


def test_site_text_falls_back_to_english_then_to_the_built_in_default() -> None:
    SiteTextEntry.objects.filter(key="official_channel", lang="es").delete()
    english = SiteTextEntry.objects.get(key="official_channel", lang="en").value
    assert selectors.site_text("official_channel", "es").value == english
    SiteTextEntry.objects.filter(key="official_channel").delete()
    built_in_es = selectors.site_text("official_channel", "es").value
    assert built_in_es.startswith("Esta es una herramienta comunitaria independiente")
    assert selectors.site_text("official_channel", "en").value.startswith("This is an independent")


@pytest.mark.parametrize("key", SAFETY_KEYS)
@pytest.mark.parametrize("lang", ["en", "es", "ht"])
def test_site_text_is_never_empty_even_with_no_rows(key: str, lang: str) -> None:
    SiteTextEntry.objects.all().delete()
    assert selectors.site_text(key, lang).value.strip()


def test_the_emergency_text_always_says_911() -> None:
    SiteTextEntry.objects.all().delete()
    for lang in ("en", "es"):
        assert "911" in selectors.site_text("emergency_line1", lang).value


def test_an_administrators_edit_and_verification_date_are_returned() -> None:
    SiteTextEntry.objects.filter(key="hours_311", lang="en").update(
        value="311 hours: always open.", last_verified_on=date(2026, 12, 1)
    )
    text = selectors.site_text("hours_311", "en")
    assert text.value == "311 hours: always open."
    assert text.last_verified_on == date(2026, 12, 1)


def test_retention_uses_the_environment_value_until_an_administrator_saves(
    settings: Any,
) -> None:
    settings.RETENTION_MONTHS_DEFAULT = 9
    assert AppSettings.objects.get().retention_months == 12  # the migration's constant
    assert selectors.retention_months() == 9
    AppSettings.objects.filter(pk=1).update(retention_months=6, updated_by=make_staff())
    assert selectors.retention_months() == 6


def test_retention_without_a_settings_row_uses_the_environment_value(settings: Any) -> None:
    AppSettings.objects.all().delete()
    assert selectors.retention_months() == settings.RETENTION_MONTHS_DEFAULT
