"""Lockout per email and network, identical for known and unknown emails (STORY-019 AC3, AC8, AC9;
ADR-005 R6 option B; SR-061 to SR-064, SR-080)."""

from __future__ import annotations

import io
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import pytest
from django.test import Client

from incident_reporting.staff.models import AccountEventType, StaffAccountEvent, StaffUser
from incident_reporting.staff.services import auth
from tests.integration.staff.conftest import (
    PASSWORD,
    message_of,
    post_sign_in,
)

pytestmark = pytest.mark.django_db
MakeUser = Callable[..., StaffUser]
WRONG = "wrong password 123"


def sequence(email: str, tries: int = 6, network: str = "10.0.0.1") -> list[tuple[int, str]]:
    """The (status, message) of repeated failed attempts from one network."""
    client = Client()
    results = []
    for _ in range(tries):
        response = post_sign_in(client, email, WRONG, network=network)
        results.append((response.status_code, message_of(response)))
    return results


def test_story_019_ac3_ac8_known_and_unknown_emails_get_the_same_sequence(
    make_user: MakeUser,
) -> None:
    known = make_user()
    expected = [(400, "invalid")] * 5 + [(429, "locked")]
    assert sequence(known.email) == expected
    assert sequence("nobody@example.org") == expected


def test_story_019_ac3_the_right_password_is_refused_while_locked(make_user: MakeUser) -> None:
    user = make_user()
    sequence(user.email, tries=5)
    client = Client()
    response = post_sign_in(client, user.email, PASSWORD)
    assert response.status_code == 429
    assert message_of(response) == "locked"
    assert client.get("/staff/password").status_code == 302  # no session was started


def test_story_019_ac9_another_network_can_sign_in_while_one_is_locked(
    make_user: MakeUser,
) -> None:
    user = make_user()
    sequence(user.email, network="10.0.0.1")
    assert post_sign_in(Client(), user.email, PASSWORD, network="10.0.0.1").status_code == 429
    assert post_sign_in(Client(), user.email, PASSWORD, network="10.0.0.2").status_code == 303


def test_the_lock_ends_after_the_lockout_time(
    make_user: MakeUser, freeze_now: Callable[[datetime | None], Any]
) -> None:
    clock = freeze_now(datetime(2026, 12, 8, 15, 0, tzinfo=UTC))
    user = make_user()
    sequence(user.email, tries=5)
    clock.advance(minutes=14)
    assert post_sign_in(Client(), user.email, PASSWORD).status_code == 429
    clock.advance(minutes=2)
    assert post_sign_in(Client(), user.email, PASSWORD).status_code == 303


def test_a_successful_sign_in_resets_the_failure_count(make_user: MakeUser) -> None:
    user = make_user()
    sequence(user.email, tries=4)
    assert post_sign_in(Client(), user.email, PASSWORD).status_code == 303
    assert sequence(user.email, tries=4) == [(400, "invalid")] * 4


def test_a_deactivated_account_counts_and_locks_like_any_other(make_user: MakeUser) -> None:
    user = make_user()
    StaffUser.objects.filter(pk=user.pk).update(is_active=False)
    client = Client()
    results = [post_sign_in(client, user.email, PASSWORD).status_code for _ in range(6)]
    assert results == [400] * 5 + [429]


def test_sr064_the_hasher_is_not_called_while_locked(
    make_user: MakeUser, monkeypatch: pytest.MonkeyPatch
) -> None:
    user = make_user()
    sequence(user.email, tries=5)

    def fail(*args: object, **kwargs: object) -> bool:
        raise AssertionError("the password hasher must not run for a locked attempt")

    monkeypatch.setattr(auth, "_verify", fail)
    assert post_sign_in(Client(), user.email, PASSWORD).status_code == 429


def test_sr080_the_network_throttle_refuses_the_21st_attempt(make_user: MakeUser) -> None:
    make_user()
    codes = [
        post_sign_in(Client(), f"nobody{number}@example.org", WRONG).status_code
        for number in range(21)
    ]
    assert codes == [400] * 20 + [429]


def test_sr063_the_cross_network_alert_writes_an_event_and_does_not_lock(
    make_user: MakeUser, settings: Any, captured_logging: io.StringIO
) -> None:
    settings.SIGNIN_ALERT_PER_DAY = 3
    user = make_user()
    for number in range(5):
        post_sign_in(Client(), user.email, WRONG, network=f"10.5.0.{number}")
    events = StaffAccountEvent.objects.filter(
        subject=user, event_type=AccountEventType.SIGNIN_ATTACK_SUSPECTED
    )
    assert events.count() == 1  # once per window
    assert events.get().actor is None
    assert "signin_attack_suspected" in captured_logging.getvalue()
    assert post_sign_in(Client(), user.email, PASSWORD, network="10.5.1.1").status_code == 303


def test_sr063_an_unknown_email_logs_the_alert_with_a_null_staff_id(
    make_user: MakeUser, settings: Any, captured_logging: io.StringIO
) -> None:
    settings.SIGNIN_ALERT_PER_DAY = 2
    for number in range(2):
        post_sign_in(Client(), "nobody@example.org", WRONG, network=f"10.6.0.{number}")
    output = captured_logging.getvalue()
    alert = [line for line in output.splitlines() if "signin_attack_suspected" in line]
    assert len(alert) == 1
    assert '"staff_id": null' in alert[0]
    assert not StaffAccountEvent.objects.exists()
