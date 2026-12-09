"""Staff account management and own password change (contract 2.2, STORY-031)."""

from __future__ import annotations

from typing import Any

from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404, HttpRequest, HttpResponse, HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from incident_reporting.staff import forms_accounts as texts
from incident_reporting.staff.decorators import admin_required, staff_required
from incident_reporting.staff.errors import (
    AccountNotFoundError,
    DuplicateEmailError,
    LastAdministratorError,
    WrongCurrentPasswordError,
)
from incident_reporting.staff.forms_accounts import (
    AccountCreateForm,
    AccountEditForm,
    PasswordChangeForm,
)
from incident_reporting.staff.models import StaffRole, StaffUser
from incident_reporting.staff.services import accounts

STATUS_SEE_OTHER = 303
STATUS_INVALID = 400
STATUS_CONFLICT = 409
LIST_ROUTE = "staff:accounts"
QUEUE_ROUTE = "moderation:queue"


def _see_other(route: str) -> HttpResponse:
    """303 after a successful POST (post/redirect/get)."""
    return HttpResponseRedirect(reverse(route), status=STATUS_SEE_OTHER)


def _staff_user(request: HttpRequest) -> StaffUser:
    """The signed-in staff user. The decorators already guarantee one; this keeps mypy honest."""
    user = request.user
    if not isinstance(user, StaffUser):
        raise PermissionDenied
    return user


def _actor_id(request: HttpRequest) -> int:
    return _staff_user(request).pk


def _account_or_404(account_id: int) -> StaffUser:
    account = StaffUser.objects.filter(pk=account_id).first()
    if account is None:
        raise Http404
    return account


def _page(
    request: HttpRequest, template: str, context: dict[str, Any], status: int = 200
) -> HttpResponse:
    return render(request, template, context, status=status)


def _add_validation_errors(form: Any, field: str, error: ValidationError) -> None:
    for message in error.messages:
        form.add_error(field, message)


@staff_required
@require_http_methods(["GET", "POST"])
def change_password(request: HttpRequest) -> HttpResponse:
    """Change one's own password. The current session stays; every other session ends (SR-055)."""
    user = _staff_user(request)
    template = "staff/password.html"
    if request.method == "GET":
        return _page(request, template, {"form": PasswordChangeForm()})
    form = PasswordChangeForm(request.POST)
    if not form.is_valid():
        return _page(request, template, {"form": form}, STATUS_INVALID)
    try:
        accounts.change_own_password(
            user.pk, form.cleaned_data["current_password"], form.cleaned_data["new_password"]
        )
    except WrongCurrentPasswordError:
        form.add_error("current_password", texts.WRONG_CURRENT)
    except ValidationError as error:
        _add_validation_errors(form, "new_password", error)
    else:
        user.refresh_from_db()
        update_session_auth_hash(request, user)
        messages.success(request, "Your password was changed.")
        return _see_other(QUEUE_ROUTE)
    return _page(request, template, {"form": form}, STATUS_INVALID)


@admin_required
@require_safe
def account_list(request: HttpRequest) -> HttpResponse:
    """All accounts with their role and status."""
    listing = StaffUser.objects.order_by("name", "id")
    return _page(request, "staff/accounts/list.html", {"accounts": listing})


@admin_required
@require_http_methods(["GET", "POST"])
def account_create(request: HttpRequest) -> HttpResponse:
    """Add an account. The actor is the signed-in administrator, never a form value."""
    context: dict[str, Any] = {"creating": True, "password_hint": texts.RULES_HINT}
    if request.method == "GET":
        context["form"] = AccountCreateForm(initial={"role": StaffRole.MODERATOR})
        return _page(request, "staff/accounts/form.html", context)
    form = AccountCreateForm(request.POST)
    context["form"] = form
    if form.is_valid():
        data = form.cleaned_data
        try:
            accounts.create_account(
                data["name"], data["email"], data["role"], data["password"], _actor_id(request)
            )
        except DuplicateEmailError:
            form.add_error("email", texts.DUPLICATE_EMAIL)
        except ValidationError as error:
            _add_validation_errors(form, "password", error)
        else:
            messages.success(request, "Account created.")
            return _see_other(LIST_ROUTE)
    return _page(request, "staff/accounts/form.html", context, STATUS_INVALID)


@admin_required
@require_http_methods(["GET", "POST"])
def account_edit(request: HttpRequest, id: int) -> HttpResponse:
    """Change name, email and role. The last active administrator cannot be demoted."""
    account = _account_or_404(id)
    context: dict[str, Any] = {"creating": False, "account": account}
    if request.method == "GET":
        initial = {"name": account.name, "email": account.email, "role": account.role}
        context["form"] = AccountEditForm(initial=initial)
        return _page(request, "staff/accounts/form.html", context)
    form = AccountEditForm(request.POST)
    context["form"] = form
    status = STATUS_INVALID
    if form.is_valid():
        data = form.cleaned_data
        try:
            accounts.update_account(
                account.pk, data["name"], data["email"], data["role"], _actor_id(request)
            )
        except DuplicateEmailError:
            form.add_error("email", texts.DUPLICATE_EMAIL)
        except LastAdministratorError:
            form.add_error("role", texts.LAST_ADMIN)
            status = STATUS_CONFLICT
        except AccountNotFoundError:
            raise Http404 from None
        else:
            messages.success(request, "Account saved.")
            return _see_other(LIST_ROUTE)
    return _page(request, "staff/accounts/form.html", context, status)


@admin_required
@require_http_methods(["GET", "POST"])
def account_deactivate(request: HttpRequest, id: int) -> HttpResponse:
    """Confirm page (GET) and deactivation (POST). Refuses the last active administrator."""
    account = _account_or_404(id)
    template = "staff/accounts/deactivate_confirm.html"
    context: dict[str, Any] = {"account": account}
    if request.method == "POST":
        try:
            accounts.deactivate(account.pk, _actor_id(request))
        except LastAdministratorError:
            context["error"] = texts.LAST_ADMIN
            return _page(request, template, context, STATUS_CONFLICT)
        except AccountNotFoundError:
            raise Http404 from None
        messages.success(request, "Account deactivated.")
        return _see_other(LIST_ROUTE)
    return _page(request, template, context)


@admin_required
@require_POST
def account_reactivate(request: HttpRequest, id: int) -> HttpResponse:
    """Make a deactivated account active again."""
    account = _account_or_404(id)
    accounts.reactivate(account.pk, _actor_id(request))
    messages.success(request, "Account reactivated.")
    return _see_other(LIST_ROUTE)
