"""Staff account forms (contract 5). Only the fields below are read: a ``role`` on the password
form or an ``is_active`` on any form is ignored (SR-073)."""

from __future__ import annotations

from typing import Any

from django import forms

from incident_reporting.staff.models import EMAIL_MAX_LENGTH, NAME_MAX_LENGTH, StaffRole

RULES_HINT = "At least 12 characters. Common passwords are not accepted."
MISMATCH = "The passwords do not match."
DUPLICATE_EMAIL = "An account with this email already exists."
WRONG_CURRENT = "Your current password is incorrect."
LAST_ADMIN = "There must be at least one active administrator."


class AccountEditForm(forms.Form):
    """Name, email and role of an account (create and edit)."""

    name = forms.CharField(label="Name", max_length=NAME_MAX_LENGTH)
    email = forms.EmailField(
        label="Email",
        max_length=EMAIL_MAX_LENGTH,
        widget=forms.EmailInput(attrs={"autocomplete": "off"}),
    )
    role = forms.ChoiceField(label="Role", choices=StaffRole.choices, widget=forms.RadioSelect)


class AccountCreateForm(AccountEditForm):
    """Adds the initial password and its confirmation (create only)."""

    password = forms.CharField(
        label="Initial password",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )
    password_confirm = forms.CharField(
        label="Confirm initial password",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    def clean(self) -> dict[str, Any]:
        cleaned = super().clean() or {}
        first, second = cleaned.get("password"), cleaned.get("password_confirm")
        if first is not None and second is not None and first != second:
            self.add_error("password_confirm", MISMATCH)
        return cleaned


class PasswordChangeForm(forms.Form):
    """Current password plus the new one twice (STORY-031 AC6)."""

    current_password = forms.CharField(
        label="Current password",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )
    new_password = forms.CharField(
        label="New password",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )
    new_password_confirm = forms.CharField(
        label="Confirm new password",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    def clean(self) -> dict[str, Any]:
        cleaned = super().clean() or {}
        first, second = cleaned.get("new_password"), cleaned.get("new_password_confirm")
        if first is not None and second is not None and first != second:
            self.add_error("new_password_confirm", MISMATCH)
        return cleaned
