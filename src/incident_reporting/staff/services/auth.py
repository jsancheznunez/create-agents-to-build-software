"""Staff sign-in rules (ADR-005, ADR-008, SR-052, SR-061 to SR-066, SR-094).

Order of work for one attempt: ``SIGNIN_IP`` hit, the ``SIGNIN_LOCK`` check, and only then the
password hash, so a throttled or locked attempt never costs a hash. Failures are counted per
(email, network) for every submitted email, whether an account exists or not, so a known and an
unknown email get exactly the same sequence of answers.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from functools import lru_cache
from typing import Any

from django.conf import settings
from django.contrib.auth import login
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver
from django.http import HttpRequest
from django.utils import timezone

from incident_reporting.core import throttle
from incident_reporting.core.throttle import ThrottleScope
from incident_reporting.staff.models import AccountEventType, StaffAccountEvent, StaffUser

logger = logging.getLogger(__name__)

AUTH_AT_KEY = "auth_at"
LAST_ACTIVITY_KEY = "last_activity"
EMAIL_MAX_LENGTH = 254
PASSWORD_MAX_LENGTH = 1024
_DUMMY_PASSWORD = "dummy-password-for-timing"  # noqa: S105 - only ever hashed, never accepted


class SignInOutcome(Enum):
    OK = "ok"
    INVALID = "invalid"  # unknown email, wrong password or inactive account: one message (SR-061)
    REFUSED = "refused"  # throttled or locked: 429, even with the right password


@dataclass(frozen=True, slots=True)
class SignInResult:
    outcome: SignInOutcome
    user: StaffUser | None = None


@lru_cache(maxsize=4)
def _hash_semaphore(size: int) -> threading.BoundedSemaphore:
    return threading.BoundedSemaphore(size)


@contextmanager
def hashing_slot() -> Iterator[None]:
    """Run a password hash inside the process-wide semaphore (Argon2 uses ~100 MiB, SR-094)."""
    with _hash_semaphore(settings.PASSWORD_HASH_CONCURRENCY):
        yield


@lru_cache(maxsize=1)
def _dummy_hash() -> str:
    return make_password(_DUMMY_PASSWORD)


def stamp_session(request: HttpRequest, now: datetime | None = None) -> None:
    """Record ``auth_at`` (never changed again) and ``last_activity`` in the session."""
    stamp = int((now or timezone.now()).timestamp())
    request.session[AUTH_AT_KEY] = stamp
    request.session[LAST_ACTIVITY_KEY] = stamp


@receiver(user_logged_in)
def _stamp_session_on_login(
    sender: type[Any], request: HttpRequest | None, user: Any, **kwargs: Any
) -> None:
    """Every staff session starts with its two clocks, whichever code path signed the user in."""
    if request is not None and isinstance(user, StaffUser):
        stamp_session(request)


def _verify(user: StaffUser | None, password: str) -> bool:
    """Check the password. A hash is always computed, also for an unknown email (SR-061)."""
    with hashing_slot():
        if user is None or not user.has_usable_password():
            check_password(password, _dummy_hash())
            return False
        return bool(user.check_password(password))


def sign_in(request: HttpRequest, raw_email: str, raw_password: str) -> SignInResult:
    """Run one sign-in attempt and, on success, log the user in (the session key rotates)."""
    email = raw_email.strip().lower()[:EMAIL_MAX_LENGTH]
    password = raw_password[:PASSWORD_MAX_LENGTH]

    if not throttle.hit(ThrottleScope.SIGNIN_IP, request).allowed:
        return SignInResult(SignInOutcome.REFUSED)
    if email and throttle.is_locked(request, subject=email):
        logger.warning("signin_refused_locked", extra={"event": "signin_refused_locked"})
        return SignInResult(SignInOutcome.REFUSED)

    user = StaffUser.objects.filter(email=email).first() if email else None
    verified = _verify(user, password)
    if verified and user is not None and user.is_active:
        throttle.reset(ThrottleScope.SIGNIN_ACCT, request, subject=email)
        login(request, user)
        logger.info("signin_success", extra={"event": "signin_success", "staff_id": user.pk})
        return SignInResult(SignInOutcome.OK, user)

    _record_failure(request, email, user)
    return SignInResult(SignInOutcome.INVALID)


def _record_failure(request: HttpRequest, email: str, user: StaffUser | None) -> None:
    staff_id = user.pk if user is not None else None
    logger.info("signin_failed", extra={"event": "signin_failed", "staff_id": staff_id})
    if not email:
        return
    per_network = throttle.hit(ThrottleScope.SIGNIN_ACCT, request, subject=email)
    if per_network.count == settings.LOCKOUT_THRESHOLD:  # the hit wrote the lock row
        logger.warning("signin_locked", extra={"event": "signin_locked", "staff_id": staff_id})
    across_networks = throttle.hit(ThrottleScope.SIGNIN_ACCT_ALL, request, subject=email)
    if across_networks.count == settings.SIGNIN_ALERT_PER_DAY:  # once per window, never a lock
        logger.warning(
            "signin_attack_suspected",
            extra={"event": "signin_attack_suspected", "staff_id": staff_id},
        )
        if user is not None:
            StaffAccountEvent.objects.create(
                subject=user,
                actor=None,
                event_type=AccountEventType.SIGNIN_ATTACK_SUSPECTED,
                details={"failures": across_networks.count},
            )
