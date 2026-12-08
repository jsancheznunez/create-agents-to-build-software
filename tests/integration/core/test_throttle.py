"""The throttle: scopes, windows, keys, locks and what the table may hold (WP-003).

Covers SR-016 (network address), SR-062 (key composition), SR-080 (mechanism: request n+1 is
refused), SR-081 (no raw address or email in the table, purge after 24 h), ADR-008.
"""

from __future__ import annotations

import hashlib
import hmac
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from django.conf import settings as django_settings
from django.db import connections
from django.http import HttpRequest
from django.test import RequestFactory

from incident_reporting.core import throttle
from incident_reporting.core.models import ThrottleCounter
from incident_reporting.core.throttle import ThrottleScope, hit, is_locked, lock, network_of, reset

T0 = datetime(2026, 12, 8, 15, 0, 0, tzinfo=UTC)
IP_A = "203.0.113.7"
IP_B = "203.0.113.8"
EMAIL = "Moderator.Person@Example.org"

MakeRequest = Callable[..., HttpRequest]


@pytest.fixture
def make_request() -> MakeRequest:
    factory = RequestFactory()

    def build(ip: str = IP_A, forwarded: str | None = None) -> HttpRequest:
        extra = {"REMOTE_ADDR": ip}
        if forwarded is not None:
            extra["HTTP_X_FORWARDED_FOR"] = forwarded
        return factory.get("/", **extra)

    return build


# ---- network_of (SR-016) --------------------------------------------------------------------


def test_sr016_a_spoofed_forwarded_header_is_ignored_at_zero_hops(
    make_request: MakeRequest,
) -> None:
    request = make_request(IP_A, forwarded="198.51.100.99, 10.0.0.1")
    assert network_of(request) == IP_A


def test_sr016_one_trusted_hop_uses_the_last_entry(
    make_request: MakeRequest, settings: Any
) -> None:
    settings.TRUSTED_PROXY_HOPS = 1
    request = make_request("10.0.0.1", forwarded="198.51.100.99, 192.0.2.55")
    assert network_of(request) == "192.0.2.55"


def test_sr016_two_hops_use_the_second_from_the_right(
    make_request: MakeRequest, settings: Any
) -> None:
    settings.TRUSTED_PROXY_HOPS = 2
    request = make_request("10.0.0.1", forwarded="6.6.6.6, 192.0.2.55, 10.0.0.2")
    assert network_of(request) == "192.0.2.55"


@pytest.mark.parametrize("forwarded", [None, "", "not-an-ip", "1.2.3.4", "garbage, also garbage"])
def test_sr016_a_missing_short_or_malformed_header_falls_back_to_the_remote_address(
    make_request: MakeRequest, settings: Any, forwarded: str | None
) -> None:
    settings.TRUSTED_PROXY_HOPS = 2
    assert network_of(make_request("10.0.0.1", forwarded=forwarded)) == "10.0.0.1"


def test_ipv6_addresses_are_grouped_by_their_64_bit_prefix(make_request: MakeRequest) -> None:
    same_a = network_of(make_request("2001:db8:abcd:12::1"))
    same_b = network_of(make_request("2001:db8:abcd:12:ffff:ffff:ffff:ffff"))
    other = network_of(make_request("2001:db8:abcd:13::1"))
    assert same_a == same_b == "2001:db8:abcd:12::"
    assert other != same_a


def test_a_request_without_an_address_still_gets_a_key(make_request: MakeRequest) -> None:
    request = RequestFactory().get("/")
    request.META.pop("REMOTE_ADDR", None)
    assert network_of(request) == "unknown"


# ---- limits per scope (SR-080) --------------------------------------------------------------

LIMITS = [
    (ThrottleScope.SUBMIT, "SUBMIT_LIMIT_PER_HOUR", 3600),
    (ThrottleScope.LOOKUP, "LOOKUP_LIMIT_PER_10_MIN", 600),
    (ThrottleScope.DRAFT, "DRAFT_LIMIT_PER_HOUR", 3600),
    (ThrottleScope.SIGNIN_IP, "SIGNIN_LIMIT_PER_15_MIN", 900),
]


@pytest.mark.django_db
@pytest.mark.parametrize(("scope", "setting", "window"), LIMITS)
def test_sr080_request_n_plus_one_is_refused(
    make_request: MakeRequest,
    settings: Any,
    scope: ThrottleScope,
    setting: str,
    window: int,
) -> None:
    limit = getattr(settings, setting)
    request = make_request()
    for number in range(1, limit + 1):
        result = hit(scope, request, now=T0)
        assert result.allowed
        assert result.count == number
    refused = hit(scope, request, now=T0)
    assert not refused.allowed
    assert refused.count == limit + 1
    assert 0 < refused.retry_after_seconds <= window


@pytest.mark.django_db
def test_the_documented_default_limits(settings: Any) -> None:
    assert settings.SUBMIT_LIMIT_PER_HOUR == 5
    assert settings.LOOKUP_LIMIT_PER_10_MIN == 20
    assert settings.DRAFT_LIMIT_PER_HOUR == 60
    assert settings.UPLOAD_LIMIT_PER_HOUR == 30
    assert settings.SIGNIN_LIMIT_PER_15_MIN == 20
    assert settings.LOCKOUT_THRESHOLD == 5
    assert settings.LOCKOUT_MINUTES == 15
    assert settings.SIGNIN_ALERT_PER_DAY == 50


@pytest.mark.django_db
def test_upload_counts_files_not_requests(make_request: MakeRequest) -> None:
    request = make_request()
    assert hit(ThrottleScope.UPLOAD, request, amount=30, now=T0).allowed
    refused = hit(ThrottleScope.UPLOAD, request, amount=1, now=T0)
    assert not refused.allowed
    assert refused.count == 31


@pytest.mark.django_db
def test_a_new_window_starts_a_new_count(make_request: MakeRequest) -> None:
    request = make_request()
    for _ in range(6):
        hit(ThrottleScope.SUBMIT, request, now=T0)
    assert not hit(ThrottleScope.SUBMIT, request, now=T0).allowed
    later = hit(ThrottleScope.SUBMIT, request, now=T0 + timedelta(hours=1))
    assert later.allowed
    assert later.count == 1


@pytest.mark.django_db
def test_two_networks_and_two_scopes_count_separately(make_request: MakeRequest) -> None:
    for _ in range(5):
        hit(ThrottleScope.SUBMIT, make_request(IP_A), now=T0)
    assert hit(ThrottleScope.SUBMIT, make_request(IP_B), now=T0).count == 1
    assert hit(ThrottleScope.LOOKUP, make_request(IP_A), now=T0).count == 1


# ---- keys (SR-062, ADR-008) -----------------------------------------------------------------


def expected_key(scope: str, parts: list[str]) -> str:
    message = f"{scope}|{'|'.join(parts)}"
    return hmac.new(
        django_settings.THROTTLE_HMAC_KEY.encode(), message.encode(), hashlib.sha256
    ).hexdigest()


@pytest.mark.django_db
def test_the_stored_key_is_an_hmac_of_scope_and_network(make_request: MakeRequest) -> None:
    hit(ThrottleScope.SUBMIT, make_request(), now=T0)
    row = ThrottleCounter.objects.get()
    assert row.key_hash == expected_key("SUBMIT", [IP_A])
    assert len(row.key_hash) == 64


@pytest.mark.django_db
def test_a_different_hmac_key_gives_a_different_stored_key(
    make_request: MakeRequest, settings: Any
) -> None:
    hit(ThrottleScope.SUBMIT, make_request(), now=T0)
    settings.THROTTLE_HMAC_KEY = "another-hmac-key-of-sufficient-length-0123456789"
    hit(ThrottleScope.SUBMIT, make_request(), now=T0)
    assert ThrottleCounter.objects.values("key_hash").distinct().count() == 2


@pytest.mark.django_db
def test_sr062_signin_account_key_differs_per_email_and_per_network(
    make_request: MakeRequest,
) -> None:
    hit(ThrottleScope.SIGNIN_ACCT, make_request(IP_A), subject="a@example.org", now=T0)
    hit(ThrottleScope.SIGNIN_ACCT, make_request(IP_A), subject="b@example.org", now=T0)
    hit(ThrottleScope.SIGNIN_ACCT, make_request(IP_B), subject="a@example.org", now=T0)
    assert ThrottleCounter.objects.count() == 3
    assert ThrottleCounter.objects.values("key_hash").distinct().count() == 3


@pytest.mark.django_db
def test_sr062_the_all_networks_key_ignores_the_network(make_request: MakeRequest) -> None:
    hit(ThrottleScope.SIGNIN_ACCT_ALL, make_request(IP_A), subject="a@example.org", now=T0)
    result = hit(ThrottleScope.SIGNIN_ACCT_ALL, make_request(IP_B), subject="a@example.org", now=T0)
    assert result.count == 2
    assert ThrottleCounter.objects.get().key_hash == expected_key(
        "SIGNIN_ACCT_ALL", ["a@example.org"]
    )


@pytest.mark.django_db
def test_the_subject_is_trimmed_and_lower_cased(make_request: MakeRequest) -> None:
    hit(ThrottleScope.SIGNIN_ACCT, make_request(), subject=EMAIL, now=T0)
    result = hit(ThrottleScope.SIGNIN_ACCT, make_request(), subject=f"  {EMAIL.lower()} ", now=T0)
    assert result.count == 2


@pytest.mark.django_db
def test_a_subject_is_required_for_signin_account_scopes_and_refused_elsewhere(
    make_request: MakeRequest,
) -> None:
    with pytest.raises(ValueError, match="needs a subject"):
        hit(ThrottleScope.SIGNIN_ACCT, make_request(), now=T0)
    with pytest.raises(ValueError, match="needs a subject"):
        hit(ThrottleScope.SIGNIN_ACCT_ALL, make_request(), now=T0)
    with pytest.raises(ValueError, match="does not take a subject"):
        hit(ThrottleScope.SUBMIT, make_request(), subject="a@example.org", now=T0)
    with pytest.raises(ValueError, match="lock"):
        hit(ThrottleScope.SIGNIN_LOCK, make_request(), subject="a@example.org", now=T0)


@pytest.mark.django_db
def test_sr081_no_raw_address_or_email_is_stored(make_request: MakeRequest) -> None:
    request = make_request(IP_A, forwarded=f"{IP_B}")
    hit(ThrottleScope.SUBMIT, request, now=T0)
    hit(ThrottleScope.SIGNIN_IP, request, now=T0)
    for _ in range(5):
        hit(ThrottleScope.SIGNIN_ACCT, request, subject=EMAIL, now=T0)  # also writes a lock
    hit(ThrottleScope.SIGNIN_ACCT_ALL, request, subject=EMAIL, now=T0)
    dump = " ".join(str(row) for row in ThrottleCounter.objects.values())
    assert set(ThrottleCounter.objects.values_list("scope", flat=True)) == {
        "SUBMIT",
        "SIGNIN_IP",
        "SIGNIN_ACCT",
        "SIGNIN_LOCK",
        "SIGNIN_ACCT_ALL",
    }
    for secret in (IP_A, IP_B, EMAIL, EMAIL.lower(), "example.org", "203.0.113"):
        assert secret not in dump


@pytest.mark.django_db
def test_sr081_rows_older_than_24_hours_are_purged(make_request: MakeRequest) -> None:
    hit(ThrottleScope.SUBMIT, make_request(), now=T0)
    hit(ThrottleScope.SUBMIT, make_request(), now=T0 + timedelta(hours=23))
    # the worker purges with cutoff = now - 24 h
    assert throttle.purge_older_than(T0 + timedelta(hours=23) - timedelta(hours=24)) == 0
    assert throttle.purge_older_than(T0 + timedelta(hours=25) - timedelta(hours=24)) == 1
    assert ThrottleCounter.objects.count() == 1


# ---- sign-in locks --------------------------------------------------------------------------


@pytest.mark.django_db
def test_the_fifth_failure_writes_a_lock_that_lasts_exactly_the_lockout_time(
    make_request: MakeRequest, settings: Any
) -> None:
    request = make_request()
    for _ in range(4):
        hit(ThrottleScope.SIGNIN_ACCT, request, subject=EMAIL, now=T0)
    assert not is_locked(request, subject=EMAIL, now=T0)
    hit(ThrottleScope.SIGNIN_ACCT, request, subject=EMAIL, now=T0)
    minutes = settings.LOCKOUT_MINUTES
    assert is_locked(request, subject=EMAIL, now=T0)
    assert is_locked(request, subject=EMAIL, now=T0 + timedelta(minutes=minutes, seconds=-1))
    assert not is_locked(request, subject=EMAIL, now=T0 + timedelta(minutes=minutes))


@pytest.mark.django_db
def test_a_lock_applies_to_that_email_from_that_network_only(make_request: MakeRequest) -> None:
    lock(make_request(IP_A), subject=EMAIL, now=T0)
    assert is_locked(make_request(IP_A), subject=EMAIL.upper(), now=T0)
    assert not is_locked(make_request(IP_B), subject=EMAIL, now=T0)
    assert not is_locked(make_request(IP_A), subject="someone.else@example.org", now=T0)


@pytest.mark.django_db
def test_locking_twice_keeps_the_first_lock(make_request: MakeRequest) -> None:
    request = make_request()
    lock(request, subject=EMAIL, now=T0)
    lock(request, subject=EMAIL, now=T0 + timedelta(minutes=5))
    assert ThrottleCounter.objects.filter(scope=ThrottleScope.SIGNIN_LOCK).count() == 1


@pytest.mark.django_db
def test_reset_deletes_the_failure_counter_of_that_key_only(make_request: MakeRequest) -> None:
    hit(ThrottleScope.SIGNIN_ACCT, make_request(IP_A), subject=EMAIL, now=T0)
    hit(ThrottleScope.SIGNIN_ACCT, make_request(IP_B), subject=EMAIL, now=T0)
    reset(ThrottleScope.SIGNIN_ACCT, make_request(IP_A), subject=EMAIL)
    assert ThrottleCounter.objects.count() == 1
    assert hit(ThrottleScope.SIGNIN_ACCT, make_request(IP_B), subject=EMAIL, now=T0).count == 2


@pytest.mark.django_db
def test_the_account_wide_counter_never_locks(make_request: MakeRequest, settings: Any) -> None:
    limit = settings.SIGNIN_ALERT_PER_DAY
    for number in range(limit):
        assert hit(ThrottleScope.SIGNIN_ACCT_ALL, make_request(), subject=EMAIL, now=T0).allowed, (
            number
        )
    assert not hit(ThrottleScope.SIGNIN_ACCT_ALL, make_request(), subject=EMAIL, now=T0).allowed
    assert not is_locked(make_request(), subject=EMAIL, now=T0)


@pytest.mark.django_db
def test_a_refusal_is_logged_with_the_scope_only(
    make_request: MakeRequest, caplog: pytest.LogCaptureFixture
) -> None:
    request = make_request()
    for _ in range(6):
        hit(ThrottleScope.SUBMIT, request, now=T0)
    assert "rate_limited" in caplog.text
    assert IP_A not in caplog.text


# ---- concurrency ----------------------------------------------------------------------------


@pytest.mark.django_db(transaction=True)
def test_concurrent_first_hits_make_one_row_with_the_right_count() -> None:
    workers, per_worker = 6, 5

    def work() -> None:
        try:
            request = RequestFactory().get("/", REMOTE_ADDR=IP_A)
            for _ in range(per_worker):
                hit(ThrottleScope.LOOKUP, request, now=T0)
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=workers) as pool:
        for future in [pool.submit(work) for _ in range(workers)]:
            future.result()
    row = ThrottleCounter.objects.get()  # exactly one row
    assert row.count == workers * per_worker
