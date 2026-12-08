"""Step 3 form: description, noticed-on date and the optional email (contract 4.3)."""

from __future__ import annotations

import re
from collections.abc import Mapping
from datetime import date, datetime
from typing import Any
from zoneinfo import ZoneInfo

from django import forms
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.utils import timezone
from django.utils.translation import pgettext_lazy

from incident_reporting.reports.domain.rules import DESCRIPTION_MAX, DESCRIPTION_MIN, EMAIL_MAX

DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")

DESCRIPTION_ERROR = pgettext_lazy(
    "details.desc.error", "Describe the issue in at least 10 characters."
)
TOO_LONG = pgettext_lazy("common.too_long", "Use at most %(max)s characters.")
FUTURE_ERROR = pgettext_lazy("details.date.error", "The date cannot be in the future.")
DATE_INVALID = pgettext_lazy("details.date.invalid", "Enter a real date.")
EMAIL_ERROR = pgettext_lazy("details.email.error", "Enter a valid email address or leave it empty.")


def today() -> date:
    """Today's date in the county's time zone (the date a reporter means by "today")."""
    return timezone.now().astimezone(ZoneInfo(settings.TIME_ZONE)).date()


def parse_date(raw: str) -> date | None:
    """A real ``YYYY-MM-DD`` date, or ``None``."""
    if not DATE_RE.fullmatch(raw):
        return None
    try:
        return datetime.strptime(raw, "%Y-%m-%d").date()
    except ValueError:
        return None


def lenient_values(data: Mapping[str, Any]) -> dict[str, str | None]:
    """Entered values kept without validating (Back, language switch, removing a photo)."""
    raw_date = str(data.get("noticed_on", "")).strip()
    values: dict[str, str | None] = {
        "description": str(data.get("description", "")).strip()[:DESCRIPTION_MAX] or None,
        "noticed_on": raw_date if parse_date(raw_date) else None,
    }
    if settings.FEATURE_EMAIL_UPDATES:
        values["email"] = str(data.get("email", "")).strip()[:EMAIL_MAX] or None
    return values


class DetailsForm(forms.Form):
    """Everything but the photos, which the view stages and reports through ``photos``."""

    description = forms.CharField(required=False, strip=True)
    noticed_on = forms.CharField(required=False, strip=True)
    # Never rendered as an input: the anchor of the photo error messages.
    photos = forms.Field(required=False)

    def __init__(
        self, data: Mapping[str, Any] | None = None, *, initial: Mapping[str, Any] | None = None
    ) -> None:
        super().__init__(data, initial=dict(initial) if initial else None)
        if settings.FEATURE_EMAIL_UPDATES:
            self.fields["email"] = forms.CharField(required=False, strip=True)
        self.noticed_date: date | None = None

    def clean_description(self) -> str:
        text = str(self.cleaned_data["description"])
        if len(text) < DESCRIPTION_MIN:
            raise ValidationError(DESCRIPTION_ERROR)
        if len(text) > DESCRIPTION_MAX:
            raise ValidationError(TOO_LONG % {"max": DESCRIPTION_MAX})
        return text

    def clean_noticed_on(self) -> str:
        raw = str(self.cleaned_data["noticed_on"])
        if not raw:
            return ""
        parsed = parse_date(raw)
        if parsed is None:
            raise ValidationError(DATE_INVALID)
        if parsed > today():
            raise ValidationError(FUTURE_ERROR)
        self.noticed_date = parsed
        return raw

    def clean_email(self) -> str:
        address = str(self.cleaned_data["email"])
        if not address:
            return ""
        try:
            validate_email(address)
        except ValidationError as error:
            raise ValidationError(EMAIL_ERROR) from error
        if len(address) > EMAIL_MAX:
            raise ValidationError(EMAIL_ERROR)
        return address

    def draft_values(self) -> dict[str, str | None]:
        values: dict[str, str | None] = {
            "description": str(self.cleaned_data["description"]),
            "noticed_on": str(self.cleaned_data["noticed_on"]) or None,
        }
        if settings.FEATURE_EMAIL_UPDATES:
            values["email"] = str(self.cleaned_data.get("email", "")) or None
        return values
