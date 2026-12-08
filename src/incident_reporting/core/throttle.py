"""Abuse protection without CAPTCHA: fixed-window counters keyed by an HMAC (ADR-008).

Counters live in the database so every gunicorn worker shares them. The raw network address and
the typed email never reach the database or a log: only ``HMAC-SHA256(THROTTLE_HMAC_KEY,
scope|parts)``. Counting uses the ORM only (SR-130): one short ``atomic()`` with an ``F()`` update,
a create when no row matched, and one retry when a concurrent create won.
"""

from __future__ import annotations

import hashlib
import hmac
import ipaddress
import logging
import math
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import F
from django.http import HttpRequest
from django.utils import timezone

from incident_reporting.core.models import ThrottleCounter, ThrottleScope

__all__ = [
    "ThrottleResult",
    "ThrottleScope",
    "hit",
    "is_locked",
    "lock",
    "network_of",
    "purge_older_than",
    "reset",
]

logger = logging.getLogger(__name__)

UNKNOWN_NETWORK = "unknown"
IPV6_PREFIX = 64


@dataclass(frozen=True, slots=True)
class ThrottleResult:
    """Outcome of one throttle hit. ``count`` includes this hit."""

    allowed: bool
    retry_after_seconds: int
    count: int


@dataclass(frozen=True, slots=True)
class _Rule:
    limit: int
    window_seconds: int
    needs_subject: bool
    uses_network: bool


def _rules() -> dict[ThrottleScope, _Rule]:
    """Limits from the settings (env), read on each call so tests may override them."""
    lock_seconds = settings.LOCKOUT_MINUTES * 60
    return {
        ThrottleScope.SUBMIT: _Rule(settings.SUBMIT_LIMIT_PER_HOUR, 3600, False, True),
        ThrottleScope.LOOKUP: _Rule(settings.LOOKUP_LIMIT_PER_10_MIN, 600, False, True),
        ThrottleScope.DRAFT: _Rule(settings.DRAFT_LIMIT_PER_HOUR, 3600, False, True),
        ThrottleScope.UPLOAD: _Rule(settings.UPLOAD_LIMIT_PER_HOUR, 3600, False, True),
        ThrottleScope.SIGNIN_IP: _Rule(settings.SIGNIN_LIMIT_PER_15_MIN, 900, False, True),
        ThrottleScope.SIGNIN_ACCT: _Rule(settings.LOCKOUT_THRESHOLD, lock_seconds, True, True),
        ThrottleScope.SIGNIN_LOCK: _Rule(1, lock_seconds, True, True),
        ThrottleScope.SIGNIN_ACCT_ALL: _Rule(settings.SIGNIN_ALERT_PER_DAY, 86400, True, False),
    }


def network_of(request: HttpRequest) -> str:
    """The client network: ``REMOTE_ADDR``, or the n-th ``X-Forwarded-For`` entry from the right.

    With ``TRUSTED_PROXY_HOPS = 0`` (default) the header is ignored, so it cannot be spoofed.
    IPv6 addresses are reduced to their /64 prefix. The result is never logged or stored raw.
    """
    remote = request.META.get("REMOTE_ADDR", "")
    candidate = remote
    hops = settings.TRUSTED_PROXY_HOPS
    if hops > 0:
        entries = [part.strip() for part in request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")]
        if len(entries) >= hops and _parse_ip(entries[-hops]) is not None:
            candidate = entries[-hops]
    address = _parse_ip(candidate) or _parse_ip(remote)
    if address is None:
        return UNKNOWN_NETWORK
    if address.version == 6:
        return str(ipaddress.ip_network(f"{address}/{IPV6_PREFIX}", strict=False).network_address)
    return str(address)


def _parse_ip(text: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    try:
        return ipaddress.ip_address(text)
    except ValueError:
        return None


def _normalise_subject(subject: str) -> str:
    return subject.strip().lower()


def _key_hash(scope: ThrottleScope, request: HttpRequest, subject: str | None) -> str:
    """The stored key: HMAC over the scope and its parts (ADR-008 key table)."""
    rule = _rules()[scope]
    if rule.needs_subject and not subject:
        raise ValueError(f"{scope} needs a subject")
    if not rule.needs_subject and subject is not None:
        raise ValueError(f"{scope} does not take a subject")
    parts = []
    if subject is not None:
        parts.append(_normalise_subject(subject))
    if rule.uses_network:
        parts.append(network_of(request))
    message = f"{scope.value}|{'|'.join(parts)}"
    key = settings.THROTTLE_HMAC_KEY.encode()
    return hmac.new(key, message.encode(), hashlib.sha256).hexdigest()


def _window_start(now: datetime, window_seconds: int) -> datetime:
    floor = int(now.timestamp()) // window_seconds * window_seconds
    return datetime.fromtimestamp(floor, tz=UTC)


def _add(scope: ThrottleScope, key_hash: str, window_start: datetime, amount: int) -> int:
    """Add ``amount`` to the counter and return the new count."""
    rows = ThrottleCounter.objects.filter(scope=scope, key_hash=key_hash, window_start=window_start)
    for _attempt in range(2):
        with transaction.atomic():
            if rows.update(count=F("count") + amount):
                break
            try:
                with transaction.atomic():
                    ThrottleCounter.objects.create(
                        scope=scope, key_hash=key_hash, window_start=window_start, count=amount
                    )
                break
            except IntegrityError:
                continue  # a concurrent request created the row first: update it on the retry
    return int(rows.values_list("count", flat=True).get())


def hit(
    scope: ThrottleScope,
    request: HttpRequest,
    *,
    subject: str | None = None,
    amount: int = 1,
    now: datetime | None = None,
) -> ThrottleResult:
    """Count ``amount`` hits for ``scope`` and report whether the count is within the limit.

    ``SIGNIN_ACCT`` writes the ``SIGNIN_LOCK`` row when the count reaches the threshold.
    ``SIGNIN_LOCK`` is written by ``lock`` only.
    """
    scope = ThrottleScope(scope)
    if scope == ThrottleScope.SIGNIN_LOCK:
        raise ValueError("use lock() and is_locked() for SIGNIN_LOCK")
    now = now or timezone.now()
    rule = _rules()[scope]
    key_hash = _key_hash(scope, request, subject)
    start = _window_start(now, rule.window_seconds)
    count = _add(scope, key_hash, start, amount)
    allowed = count <= rule.limit
    if scope == ThrottleScope.SIGNIN_ACCT and count >= rule.limit:
        lock(request, subject=subject or "", now=now)
    if allowed:
        return ThrottleResult(True, 0, count)
    retry = math.ceil((start + timedelta(seconds=rule.window_seconds) - now).total_seconds())
    logger.warning("rate_limited", extra={"scope": scope.value})
    return ThrottleResult(False, max(retry, 1), count)


def is_locked(request: HttpRequest, *, subject: str, now: datetime | None = None) -> bool:
    """True while a ``SIGNIN_LOCK`` row for (email, network) is younger than ``LOCKOUT_MINUTES``."""
    now = now or timezone.now()
    key_hash = _key_hash(ThrottleScope.SIGNIN_LOCK, request, subject)
    oldest = now - timedelta(minutes=settings.LOCKOUT_MINUTES)
    return ThrottleCounter.objects.filter(
        scope=ThrottleScope.SIGNIN_LOCK, key_hash=key_hash, window_start__gt=oldest
    ).exists()


def lock(request: HttpRequest, *, subject: str, now: datetime | None = None) -> None:
    """Start a sign-in lock for (email, network). A lock that is already active is kept."""
    now = now or timezone.now()
    if is_locked(request, subject=subject, now=now):
        return
    key_hash = _key_hash(ThrottleScope.SIGNIN_LOCK, request, subject)
    ThrottleCounter.objects.create(
        scope=ThrottleScope.SIGNIN_LOCK, key_hash=key_hash, window_start=now, count=1
    )


def reset(scope: ThrottleScope, request: HttpRequest, *, subject: str | None = None) -> None:
    """Delete the counters of one key (for example ``SIGNIN_ACCT`` after a successful sign-in)."""
    scope = ThrottleScope(scope)
    key_hash = _key_hash(scope, request, subject)
    ThrottleCounter.objects.filter(scope=scope, key_hash=key_hash).delete()


def purge_older_than(cutoff: datetime) -> int:
    """Delete rows whose window started before ``cutoff`` (worker, hourly; SR-081)."""
    deleted, _ = ThrottleCounter.objects.filter(window_start__lt=cutoff).delete()
    return deleted
