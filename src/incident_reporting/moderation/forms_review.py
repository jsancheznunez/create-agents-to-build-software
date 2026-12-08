"""Forms of the review actions (contract 5). Only the fields below are read: a ``status`` or an
``actor`` in the POST is ignored (SR-073). Every status-changing form carries the status and the
``status_changed_at`` it was rendered with (ADR-012)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from django import forms
from django.utils import translation

from incident_reporting.photos.models import PhotoDecision
from incident_reporting.reports.domain import lifecycle
from incident_reporting.reports.domain.enums import RejectionReason, ReportStatus
from incident_reporting.reports.domain.rules import PUBLIC_NOTE_MAX
from incident_reporting.reports.services.events import Expected

STALE_FORM = "This page is out of date. Reload it and try again."
CHOOSE_REASON = "Choose a reason."
NOTE_HINT = "Do not include personal details or promise dates."
NEEDS_MAP_POINT = "Set a map point before publishing."
NEEDS_PHOTO_DECISIONS = "Approve or hide every photo before publishing."
DUPLICATE_REFERENCE = "Enter the reference of another published report."
NOTE_TOO_LONG = f"Use at most {PUBLIC_NOTE_MAX} characters."


class ExpectedStateForm(forms.Form):
    """The hidden ``expected_status`` and ``expected_changed_at`` fields."""

    expected_status = forms.ChoiceField(choices=ReportStatus.choices, widget=forms.HiddenInput)
    expected_changed_at = forms.CharField(widget=forms.HiddenInput)

    def clean_expected_changed_at(self) -> datetime:
        raw = self.cleaned_data["expected_changed_at"]
        try:
            moment = datetime.fromisoformat(raw)
        except ValueError as error:
            raise forms.ValidationError(STALE_FORM) from error
        return moment if moment.tzinfo else moment.replace(tzinfo=UTC)

    @property
    def expected(self) -> Expected:
        """The validated pair, for the service call."""
        return Expected(
            ReportStatus(self.cleaned_data["expected_status"]),
            self.cleaned_data["expected_changed_at"],
        )


def _note_field() -> forms.CharField:
    return forms.CharField(
        label="Public note (optional, up to 500)",
        required=False,
        max_length=PUBLIC_NOTE_MAX,
        strip=True,
        widget=forms.Textarea(attrs={"rows": 3, "maxlength": PUBLIC_NOTE_MAX}),
        error_messages={"max_length": NOTE_TOO_LONG},
    )


class ApproveForm(ExpectedStateForm):
    public_note = _note_field()


class RejectForm(ExpectedStateForm):
    reason = forms.ChoiceField(
        label="Reason",
        choices=RejectionReason.choices,
        widget=forms.RadioSelect,
        error_messages={"required": CHOOSE_REASON, "invalid_choice": CHOOSE_REASON},
    )
    duplicate_reference = forms.CharField(
        label="Reference of the original (only for Duplicate)",
        required=False,
        max_length=40,
        strip=True,
    )
    public_note = _note_field()

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        with translation.override("en"):  # staff pages are English only
            self.fields["reason"].choices = [  # type: ignore[attr-defined]
                (code, lifecycle.rejection_label(code)) for code in RejectionReason.values
            ]

    def clean(self) -> dict[str, Any]:
        cleaned = super().clean() or {}
        if cleaned.get("reason") == RejectionReason.DUPLICATE and not cleaned.get(
            "duplicate_reference"
        ):
            self.add_error("duplicate_reference", DUPLICATE_REFERENCE)
        return cleaned


class PhotoDecisionForm(forms.Form):
    decision = forms.ChoiceField(
        choices=[(PhotoDecision.APPROVED.value, "Approve"), (PhotoDecision.HIDDEN.value, "Hide")],
        error_messages={"required": CHOOSE_REASON, "invalid_choice": "Choose approve or hide."},
    )
