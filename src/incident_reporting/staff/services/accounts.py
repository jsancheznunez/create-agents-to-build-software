"""Staff account management (contract 9.6, STORY-031, REQ-111, REQ-118).

Every function is one ``transaction.atomic()`` (IMMEDIATE on SQLite, so the last-administrator check
and the write cannot interleave with another writer). Each change writes an append-only
``StaffAccountEvent`` with the actor. Event details never hold a password, a hash or an email.
"""

from __future__ import annotations

from datetime import datetime

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.utils import timezone

from incident_reporting.staff.errors import (
    AccountNotFoundError,
    DuplicateEmailError,
    LastAdministratorError,
    WrongCurrentPasswordError,
)
from incident_reporting.staff.models import (
    EMAIL_MAX_LENGTH,
    NAME_MAX_LENGTH,
    AccountEventType,
    StaffAccountEvent,
    StaffRole,
    StaffUser,
)
from incident_reporting.staff.services.auth import hashing_slot


def _clean_name(name: str) -> str:
    cleaned = name.strip()
    if not 1 <= len(cleaned) <= NAME_MAX_LENGTH:
        raise ValidationError(f"Enter a name of 1 to {NAME_MAX_LENGTH} characters.")
    return cleaned


def _clean_email(email: str) -> str:
    cleaned = email.strip().lower()
    if len(cleaned) > EMAIL_MAX_LENGTH:
        raise ValidationError("Enter a valid email address.")
    validate_email(cleaned)
    return cleaned


def _clean_role(role: str) -> StaffRole:
    try:
        return StaffRole(role)
    except ValueError:
        raise ValidationError("Choose a role.") from None


def _get(account_id: int) -> StaffUser:
    account = StaffUser.objects.filter(pk=account_id).first()
    if account is None:
        raise AccountNotFoundError(account_id)
    return account


def _ensure_email_free(email: str, *, except_id: int | None = None) -> None:
    others = StaffUser.objects.filter(email__iexact=email)
    if except_id is not None:
        others = others.exclude(pk=except_id)
    if others.exists():
        raise DuplicateEmailError


def _other_active_admin_exists(account_id: int) -> bool:
    return (
        StaffUser.objects.filter(role=StaffRole.ADMIN, is_active=True)
        .exclude(pk=account_id)
        .exists()
    )


def _record(
    subject: StaffUser,
    event_type: AccountEventType,
    actor_id: int | None,
    now: datetime,
    details: dict[str, object] | None = None,
) -> None:
    StaffAccountEvent.objects.create(
        subject=subject,
        actor_id=actor_id,
        event_type=event_type,
        occurred_at=now,
        details=details or {},
    )


def create_account(
    name: str,
    email: str,
    role: StaffRole,
    password: str,
    actor_id: int | None,
    *,
    now: datetime | None = None,
    source: str | None = None,
) -> int:
    """Create an account that can sign in at once. Returns its id.

    ``source`` is a short non-personal tag stored in the CREATED event (``seed_demo``, SEC-013).
    Raises ``DuplicateEmailError`` and Django's ``ValidationError`` (password rules, name, email).
    """
    now = now or timezone.now()
    clean_name, clean_email, clean_role = _clean_name(name), _clean_email(email), _clean_role(role)
    validate_password(password, user=StaffUser(email=clean_email, name=clean_name))
    try:
        with transaction.atomic():
            _ensure_email_free(clean_email)
            with hashing_slot():
                account = StaffUser.objects.create_user(
                    clean_email, clean_name, password=password, role=clean_role
                )
            details: dict[str, object] = {"role": clean_role.value}
            if source:
                details["source"] = source
            _record(account, AccountEventType.CREATED, actor_id, now, details)
    except IntegrityError:
        raise DuplicateEmailError from None  # a concurrent create won (UNIQUE email)
    return account.pk


def update_account(
    account_id: int,
    name: str,
    email: str,
    role: StaffRole,
    actor_id: int,
    *,
    now: datetime | None = None,
) -> None:
    """Change name, email and role. Demoting the last active administrator is refused."""
    now = now or timezone.now()
    clean_name, clean_email, clean_role = _clean_name(name), _clean_email(email), _clean_role(role)
    try:
        with transaction.atomic():
            account = _get(account_id)
            _ensure_email_free(clean_email, except_id=account_id)
            demoting = account.role == StaffRole.ADMIN and clean_role != StaffRole.ADMIN
            if demoting and account.is_active and not _other_active_admin_exists(account_id):
                raise LastAdministratorError
            changed = [
                field
                for field, old, new in (
                    ("name", account.name, clean_name),
                    ("email", account.email, clean_email),
                )
                if old != new
            ]
            old_role = account.role
            account.name, account.email, account.role = clean_name, clean_email, clean_role
            account.updated_at = now
            account.save(update_fields=["name", "email", "role", "updated_at"])
            if changed:
                _record(account, AccountEventType.UPDATED, actor_id, now, {"fields": changed})
            if old_role != clean_role:
                _record(
                    account,
                    AccountEventType.ROLE_CHANGED,
                    actor_id,
                    now,
                    {"from": old_role, "to": clean_role.value},
                )
    except IntegrityError:
        raise DuplicateEmailError from None


def deactivate(account_id: int, actor_id: int, *, now: datetime | None = None) -> None:
    """Deactivate an account. Its sessions end at their next request (SR-055).

    Raises ``LastAdministratorError`` for the last active administrator, also when it is the actor.
    """
    now = now or timezone.now()
    with transaction.atomic():
        account = _get(account_id)
        if not account.is_active:
            return
        if account.role == StaffRole.ADMIN and not _other_active_admin_exists(account_id):
            raise LastAdministratorError
        account.is_active = False
        account.updated_at = now
        account.save(update_fields=["is_active", "updated_at"])
        _record(account, AccountEventType.DEACTIVATED, actor_id, now)


def reactivate(account_id: int, actor_id: int, *, now: datetime | None = None) -> None:
    """Make a deactivated account active again."""
    now = now or timezone.now()
    with transaction.atomic():
        account = _get(account_id)
        if account.is_active:
            return
        account.is_active = True
        account.updated_at = now
        account.save(update_fields=["is_active", "updated_at"])
        _record(account, AccountEventType.REACTIVATED, actor_id, now)


def change_own_password(
    account_id: int, current: str, new: str, *, now: datetime | None = None
) -> None:
    """Change one's own password after proving the current one (STORY-031 AC6).

    Raises ``WrongCurrentPasswordError`` and Django's ``ValidationError`` (password rules). The
    caller keeps the current session with ``update_session_auth_hash``; others end (SR-055).
    """
    now = now or timezone.now()
    with transaction.atomic():
        account = _get(account_id)
        with hashing_slot():
            correct = account.check_password(current)
        if not correct:
            raise WrongCurrentPasswordError
        validate_password(new, user=account)
        with hashing_slot():
            account.set_password(new)
        account.password_changed_at = now
        account.updated_at = now
        account.save(update_fields=["password", "password_changed_at", "updated_at"])
        _record(account, AccountEventType.PASSWORD_CHANGED, account_id, now)
