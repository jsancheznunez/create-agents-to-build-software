"""Staff accounts and their append-only audit trail (data-model 4.1 and 4.10, ADR-005)."""

from __future__ import annotations

from typing import Any

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models
from django.db.models.functions import Length, Lower
from django.db.models.lookups import GreaterThanOrEqual, LessThanOrEqual
from django.utils import timezone

EMAIL_MAX_LENGTH = 254
NAME_MAX_LENGTH = 100


def _length_between(column: str, low: int, high: int) -> models.Q:
    """A CHECK condition: ``low <= length(column) <= high``."""
    return models.Q(GreaterThanOrEqual(Length(column), low), LessThanOrEqual(Length(column), high))


class StaffRole(models.TextChoices):
    MODERATOR = "MODERATOR", "Moderator"
    ADMIN = "ADMIN", "Administrator"


class AccountEventType(models.TextChoices):
    CREATED = "CREATED"
    UPDATED = "UPDATED"
    ROLE_CHANGED = "ROLE_CHANGED"
    DEACTIVATED = "DEACTIVATED"
    REACTIVATED = "REACTIVATED"
    PASSWORD_CHANGED = "PASSWORD_CHANGED"  # noqa: S105 - an event code, not a secret
    PASSWORD_SET_BY_ADMIN = "PASSWORD_SET_BY_ADMIN"  # noqa: S105 - an event code, not a secret
    SIGNIN_ATTACK_SUSPECTED = "SIGNIN_ATTACK_SUSPECTED"


class StaffUserManager(BaseUserManager["StaffUser"]):
    def create_user(
        self,
        email: str,
        name: str,
        password: str | None = None,
        role: str = StaffRole.MODERATOR,
        **extra: Any,
    ) -> StaffUser:
        """Create an account. Without a password the account cannot sign in."""
        user = self.model(email=email.strip().lower(), name=name, role=role, **extra)
        if password is None:
            user.set_unusable_password()
        else:
            user.set_password(password)
        user.save(using=self._db)
        return user


class StaffUser(AbstractBaseUser):
    """A moderator or administrator. Roles come from ``role``, not Django permissions."""

    email = models.EmailField(max_length=254, unique=True)
    name = models.CharField(max_length=100)
    role = models.CharField(max_length=10, choices=StaffRole.choices, default=StaffRole.MODERATOR)
    is_active = models.BooleanField(default=True)
    password_changed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(default=timezone.now)

    objects = StaffUserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name"]

    class Meta:
        db_table = "staff_users"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(email=Lower("email")),
                name="ck_staff_users__email_lower",
            ),
            models.CheckConstraint(
                condition=_length_between("email", 3, EMAIL_MAX_LENGTH),
                name="ck_staff_users__email_length",
            ),
            models.CheckConstraint(
                condition=_length_between("name", 1, NAME_MAX_LENGTH),
                name="ck_staff_users__name_length",
            ),
            models.CheckConstraint(
                condition=models.Q(role__in=[choice.value for choice in StaffRole]),
                name="ck_staff_users__role",
            ),
        ]

    def __str__(self) -> str:
        return f"StaffUser {self.pk}"

    @property
    def is_admin(self) -> bool:
        return self.role == StaffRole.ADMIN

    def save(self, *args: Any, **kwargs: Any) -> None:
        self.email = self.email.strip().lower()
        super().save(*args, **kwargs)


class StaffAccountEvent(models.Model):
    """Append-only account audit (REQ-118). ``details`` never holds passwords, hashes or emails."""

    occurred_at = models.DateTimeField(default=timezone.now)
    actor = models.ForeignKey(
        StaffUser,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        db_index=False,
    )
    subject = models.ForeignKey(
        StaffUser, on_delete=models.PROTECT, related_name="account_events", db_index=False
    )
    event_type = models.CharField(max_length=30, choices=AccountEventType.choices)
    details = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "staff_account_events"
        # Django limits index names to 30 characters, so the data-model name is shortened.
        indexes = [models.Index(fields=["subject"], name="idx_staff_acct_events__subject")]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(event_type__in=[choice.value for choice in AccountEventType]),
                name="ck_staff_account_events__type",
            ),
        ]
