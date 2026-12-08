"""Seed data: 12 categories (EN/ES), site texts, the settings row (WP-002, STORY-004 AC1/AC4)."""

from __future__ import annotations

import pytest

from incident_reporting.catalog import reference_data
from incident_reporting.catalog.models import (
    AppSettings,
    Category,
    CategoryTranslation,
    SiteTextEntry,
)
from tests.factories import ensure_reference_data

pytestmark = pytest.mark.django_db


def counts() -> tuple[int, int, int]:
    return (
        Category.objects.count(),
        CategoryTranslation.objects.count(),
        SiteTextEntry.objects.count(),
    )


def test_twelve_categories_in_two_languages_with_other_last() -> None:
    ensure_reference_data()
    ordered = list(Category.objects.order_by("is_fallback", "sort_order", "id"))
    assert len(ordered) == reference_data.CATEGORY_COUNT == 12
    assert ordered[-1].code == "other"
    assert ordered[-1].is_fallback
    assert [c.is_fallback for c in ordered].count(True) == 1
    for lang in ("en", "es"):
        assert CategoryTranslation.objects.filter(lang=lang).count() == 12
    assert all(c.is_active for c in ordered)


def test_no_category_describes_an_emergency() -> None:
    ensure_reference_data()
    names = " ".join(t.name.lower() for t in CategoryTranslation.objects.all())
    for word in ("emergency", "emergencia", "crime", "fire", "incendio"):
        # "Other non-emergency issue" is the only name that may contain the word, as a negation
        cleaned = names.replace("non-emergency", "").replace("no es una emergencia", "")
        assert word not in cleaned


def test_hints_exist_where_the_prd_asks_for_them() -> None:
    ensure_reference_data()
    hints = {
        t.category.code: t.emergency_hint
        for t in CategoryTranslation.objects.filter(lang="en").select_related("category")
    }
    assert hints["sidewalk"] is None
    assert "911" in (hints["pothole"] or "")
    assert "911" in (hints["other"] or "")
    es_hint = CategoryTranslation.objects.get(category__code="flooding", lang="es").emergency_hint
    assert es_hint is not None
    assert "911" in es_hint


def test_site_texts_and_settings_row() -> None:
    ensure_reference_data()
    assert SiteTextEntry.objects.count() == 8
    assert not SiteTextEntry.objects.exclude(last_verified_on=None).exists()
    emergency = SiteTextEntry.objects.get(key="emergency_line1", lang="en").value
    assert "911" in emergency
    row = AppSettings.objects.get()
    assert row.retention_months == reference_data.RETENTION_MONTHS_SEED == 12
    assert row.updated_by_id is None  # not saved by an administrator yet


def test_a_rerun_keeps_an_administrators_edit_and_adds_nothing() -> None:
    ensure_reference_data()
    Category.objects.filter(code="pothole").update(is_active=False, sort_order=5)
    CategoryTranslation.objects.filter(category__code="pothole", lang="en").update(name="Roads")
    SiteTextEntry.objects.filter(key="hours_311", lang="en").update(value="Edited hours")
    AppSettings.objects.filter(pk=1).update(retention_months=6)
    before = counts()

    ensure_reference_data()

    assert counts() == before
    pothole = Category.objects.get(code="pothole")
    assert (pothole.is_active, pothole.sort_order) == (False, 5)
    assert CategoryTranslation.objects.get(category=pothole, lang="en").name == "Roads"
    assert SiteTextEntry.objects.get(key="hours_311", lang="en").value == "Edited hours"
    assert AppSettings.objects.get().retention_months == 6


def test_a_missing_row_is_restored_without_touching_the_others() -> None:
    ensure_reference_data()
    Category.objects.filter(code="animal").delete()
    ensure_reference_data()
    assert Category.objects.count() == 12
