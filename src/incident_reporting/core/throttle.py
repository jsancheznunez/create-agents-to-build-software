"""Throttle interface (contract 9.3). STUB from WP-001: ``hit`` always allows. WP-003 builds it."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from django.http import HttpRequest


class ThrottleScope(StrEnum):
    """The eight scopes of ADR-008."""

    SUBMIT = "SUBMIT"
    LOOKUP = "LOOKUP"
    DRAFT = "DRAFT"
    UPLOAD = "UPLOAD"
    SIGNIN_IP = "SIGNIN_IP"
    SIGNIN_ACCT = "SIGNIN_ACCT"
    SIGNIN_LOCK = "SIGNIN_LOCK"
    SIGNIN_ACCT_ALL = "SIGNIN_ACCT_ALL"


@dataclass(frozen=True, slots=True)
class ThrottleResult:
    """Outcome of one throttle hit."""

    allowed: bool
    retry_after_seconds: int
    count: int


def hit(
    scope: ThrottleScope,
    request: HttpRequest,
    *,
    subject: str | None = None,
    amount: int = 1,
    now: datetime | None = None,
) -> ThrottleResult:
    """Count ``amount`` hits for ``scope``. Stub: always allowed."""
    return ThrottleResult(allowed=True, retry_after_seconds=0, count=amount)
