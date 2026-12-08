"""Catalog tables: categories, translations, site texts and the settings singleton.

Data model sections 4.2 and 4.3.
"""

from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils import timezone

from incident_reporting.core.dbconstraints import (
    between,
    length_between,
    null_or_length_between,
    one_of,
)

SITE_TEXT_KEYS = ("emergency_line1", "emergency_line2", "official_channel", "hours_311")


class Category(models.Model):
    """A report category. ``code`` is also the Open311 ``service_code``."""

    code = models.CharField(max_length=40, unique=True)
    sort_order = models.IntegerField(default=100)
    is_fallback = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "categories"
        constraints = [
            models.CheckConstraint(
                condition=length_between("code", 2, 40), name="ck_categories__code_length"
            ),
            # At most one fallback ("Other"), which is always listed last.
            models.UniqueConstraint(
                fields=["is_fallback"],
                condition=models.Q(is_fallback=True),
                name="uq_categories__one_fallback",
            ),
        ]


class CategoryTranslation(models.Model):
    """Name, description and emergency hint of a category in one language."""

    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, related_name="translations", db_index=False
    )
    lang = models.CharField(max_length=8)
    name = models.CharField(max_length=80)
    description = models.CharField(max_length=200, null=True, blank=True)
    emergency_hint = models.CharField(max_length=250, null=True, blank=True)

    class Meta:
        db_table = "category_translations"
        constraints = [
            models.UniqueConstraint(
                fields=["category", "lang"], name="uq_category_translations__category_lang"
            ),
            models.CheckConstraint(
                condition=length_between("lang", 2, 8), name="ck_category_translations__lang"
            ),
            models.CheckConstraint(
                condition=length_between("name", 1, 80), name="ck_category_translations__name"
            ),
            models.CheckConstraint(
                condition=null_or_length_between("description", 1, 200),
                name="ck_category_translations__description",
            ),
            models.CheckConstraint(
                condition=null_or_length_between("emergency_hint", 1, 250),
                name="ck_category_translations__hint",
            ),
        ]


class SiteTextEntry(models.Model):
    """A configurable text per language. Read through ``catalog.selectors.site_text``."""

    key = models.CharField(max_length=30)
    lang = models.CharField(max_length=8)
    value = models.CharField(max_length=1000)
    last_verified_on = models.DateField(null=True, blank=True)
    updated_at = models.DateTimeField(default=timezone.now)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        db_index=False,
    )

    class Meta:
        db_table = "site_texts"
        constraints = [
            models.UniqueConstraint(fields=["key", "lang"], name="uq_site_texts__key_lang"),
            models.CheckConstraint(
                condition=one_of("key", SITE_TEXT_KEYS), name="ck_site_texts__key"
            ),
            models.CheckConstraint(
                condition=length_between("lang", 2, 8), name="ck_site_texts__lang"
            ),
            models.CheckConstraint(
                condition=length_between("value", 1, 1000), name="ck_site_texts__value"
            ),
        ]


class AppSettings(models.Model):
    """The singleton settings row (``id = 1``). Read through ``selectors.retention_months``."""

    retention_months = models.PositiveSmallIntegerField()
    updated_at = models.DateTimeField(default=timezone.now)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        db_index=False,
    )

    class Meta:
        db_table = "app_settings"
        constraints = [
            models.CheckConstraint(condition=models.Q(id=1), name="ck_app_settings__singleton"),
            models.CheckConstraint(
                condition=between("retention_months", 1, 12), name="ck_app_settings__retention"
            ),
        ]
