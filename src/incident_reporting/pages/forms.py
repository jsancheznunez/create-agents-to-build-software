"""The lookup form (contract 4.5)."""

from __future__ import annotations

from django import forms
from django.utils.translation import pgettext_lazy

REFERENCE_INPUT_LENGTH = 40
REFERENCE_PARSE_LENGTH = 64  # the server never normalises more than this many characters


class LookupForm(forms.Form):
    """One field. Blank is the only form error: a malformed reference is a "not found" (404)."""

    reference = forms.CharField(
        label=pgettext_lazy("lookup.label", "Reference number"),
        error_messages={"required": pgettext_lazy("lookup.empty", "Enter your reference number.")},
        widget=forms.TextInput(
            attrs={
                "autocomplete": "off",
                "spellcheck": "false",
                "autocapitalize": "characters",
                "maxlength": str(REFERENCE_INPUT_LENGTH),
                "aria-describedby": "id_reference-hint",
            }
        ),
    )
