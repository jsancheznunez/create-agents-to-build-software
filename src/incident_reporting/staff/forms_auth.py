"""Staff sign-in form (contract 5, STORY-019)."""

from __future__ import annotations

from django import forms

from incident_reporting.staff.services.auth import EMAIL_MAX_LENGTH, PASSWORD_MAX_LENGTH


class SignInForm(forms.Form):
    """Both fields are optional here: a blank or over-long value is just a failed sign-in, with
    the same message as a wrong password (SR-061). ``next`` is checked by the view."""

    email = forms.CharField(
        label="Email",
        required=False,
        max_length=EMAIL_MAX_LENGTH,
        widget=forms.EmailInput(attrs={"autocomplete": "username", "autocapitalize": "none"}),
    )
    password = forms.CharField(
        label="Password",
        required=False,
        strip=False,
        max_length=PASSWORD_MAX_LENGTH,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )
    next = forms.CharField(required=False, max_length=512, widget=forms.HiddenInput())
