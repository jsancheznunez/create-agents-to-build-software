"""Step 2 form: category, map point and typed location (contract 4.2, STORY-004 to 006)."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from decimal import Decimal, InvalidOperation
from typing import Any

from django import forms
from django.utils.translation import pgettext_lazy

from incident_reporting.catalog.selectors import CategoryView
from incident_reporting.geo import is_in_service_area
from incident_reporting.reports.domain.rules import LOCATION_TEXT_MAX, LOCATION_TEXT_MIN

SIX_PLACES = Decimal("0.000001")
LOCATION_SOURCES = ("map", "device", "keyboard")
CATEGORY_CODE_RE = re.compile(r"[a-z0-9_]{2,40}")

CATEGORY_ERROR = pgettext_lazy("where.cat.error", "Choose a category")
OUTSIDE_ERROR = pgettext_lazy(
    "where.outside",
    "This location is outside Miami-Dade County. This tool only accepts reports inside the county.",
)
TEXT_ERROR = pgettext_lazy(
    "where.text.error",
    "Describe the location (at least 5 characters) or place a point on the map.",
)
TOO_LONG = pgettext_lazy("common.too_long", "Use at most %(max)s characters.")


def parse_point(lat: str | None, lng: str | None) -> tuple[Decimal, Decimal] | None:
    """Both coordinates as 6-decimal values, or ``None`` when blank, partial or not a place."""
    try:
        latitude = Decimal((lat or "").strip())
        longitude = Decimal((lng or "").strip())
    except InvalidOperation:
        return None
    if not (latitude.is_finite() and longitude.is_finite()):
        return None
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        return None
    return latitude.quantize(SIX_PLACES), longitude.quantize(SIX_PLACES)


def lenient_values(data: Mapping[str, Any]) -> dict[str, str | None]:
    """Entered values cleaned just enough to store, without validating (Back, language switch)."""
    code = str(data.get("category", "")).strip()
    point = parse_point(str(data.get("lat", "")), str(data.get("lng", "")))
    source = str(data.get("location_source", ""))
    return {
        "category": code if CATEGORY_CODE_RE.fullmatch(code) else None,
        "lat": str(point[0]) if point else None,
        "lng": str(point[1]) if point else None,
        "location_source": source if point and source in LOCATION_SOURCES else None,
        "location_text": str(data.get("location_text", "")).strip()[:LOCATION_TEXT_MAX] or None,
    }


class WhereForm(forms.Form):
    """Category (an active one), an optional map point inside the county, and a typed location."""

    category = forms.ChoiceField(
        required=True,
        error_messages={"required": CATEGORY_ERROR, "invalid_choice": CATEGORY_ERROR},
    )
    lat = forms.CharField(required=False, widget=forms.HiddenInput)
    lng = forms.CharField(required=False, widget=forms.HiddenInput)
    location_source = forms.CharField(required=False, widget=forms.HiddenInput)
    location_text = forms.CharField(required=False, strip=True)
    # Never rendered as an input: the anchor of the "outside the county" error.
    location = forms.CharField(required=False, widget=forms.HiddenInput)

    def __init__(
        self,
        data: Mapping[str, Any] | None = None,
        *,
        categories: Sequence[CategoryView],
        initial: Mapping[str, Any] | None = None,
    ) -> None:
        super().__init__(data, initial=dict(initial) if initial else None)
        self.fields["category"].choices = [(item.code, item.name) for item in categories]  # type: ignore[attr-defined]
        self.point: tuple[Decimal, Decimal] | None = None

    def clean(self) -> dict[str, Any]:
        cleaned = super().clean() or {}
        text = str(cleaned.get("location_text") or "")
        point = parse_point(cleaned.get("lat"), cleaned.get("lng"))
        if point is not None and not is_in_service_area(*point):
            self.add_error("location", OUTSIDE_ERROR)
            point = None
        if len(text) > LOCATION_TEXT_MAX:
            self.add_error("location_text", TOO_LONG % {"max": LOCATION_TEXT_MAX})
        elif point is None and "location" not in self.errors and len(text) < LOCATION_TEXT_MIN:
            self.add_error("location_text", TEXT_ERROR)
        self.point = point
        source = str(cleaned.get("location_source") or "")
        cleaned["location_source"] = source if point and source in LOCATION_SOURCES else None
        return cleaned

    def draft_values(self) -> dict[str, str | None]:
        """What to store in the draft once the form is valid."""
        text = str(self.cleaned_data.get("location_text") or "")
        return {
            "category": str(self.cleaned_data["category"]),
            "lat": str(self.point[0]) if self.point else None,
            "lng": str(self.point[1]) if self.point else None,
            "location_source": self.cleaned_data["location_source"],
            "location_text": text or None,
        }
