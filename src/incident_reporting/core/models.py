"""Shared tables: the throttle counters (data-model 4.8, ADR-008)."""

from __future__ import annotations

from django.db import models

from incident_reporting.core.dbconstraints import length_is, one_of

KEY_HASH_LENGTH = 64


class ThrottleScope(models.TextChoices):
    """The eight scopes of ADR-008. Key composition lives in ``core.throttle``."""

    SUBMIT = "SUBMIT"
    LOOKUP = "LOOKUP"
    DRAFT = "DRAFT"
    UPLOAD = "UPLOAD"
    SIGNIN_IP = "SIGNIN_IP"
    SIGNIN_ACCT = "SIGNIN_ACCT"
    SIGNIN_LOCK = "SIGNIN_LOCK"
    SIGNIN_ACCT_ALL = "SIGNIN_ACCT_ALL"


class ThrottleCounter(models.Model):
    """A fixed-window counter or a sign-in lock, keyed by an HMAC (never a raw address)."""

    scope = models.CharField(max_length=20, choices=ThrottleScope.choices)
    key_hash = models.CharField(max_length=KEY_HASH_LENGTH)
    window_start = models.DateTimeField()
    count = models.PositiveIntegerField()

    class Meta:
        db_table = "throttle_counters"
        constraints = [
            models.UniqueConstraint(
                fields=["scope", "key_hash", "window_start"],
                name="uq_throttle_counters__window",
            ),
            models.CheckConstraint(
                condition=one_of("scope", ThrottleScope.values),
                name="ck_throttle_counters__scope",
            ),
            models.CheckConstraint(
                condition=length_is("key_hash", KEY_HASH_LENGTH),
                name="ck_throttle_counters__key_hash",
            ),
            models.CheckConstraint(
                condition=models.Q(count__gte=0), name="ck_throttle_counters__count"
            ),
        ]
