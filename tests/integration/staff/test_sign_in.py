"""Staff sign-in and sign-out (STORY-019 AC1, AC2, AC4, AC6, AC7; SR-052, SR-054, SR-061, SR-065,
SR-066, SR-094)."""

from __future__ import annotations

import io
import statistics
import threading
import time
from collections.abc import Callable
from typing import Any

import pytest
from django.contrib.sessions.models import Session
from django.test import Client

from incident_reporting.staff.models import StaffUser
from incident_reporting.staff.services import auth
from tests.integration.staff.conftest import (
    PASSWORD,
    PROTECTED_PAGE,
    SIGN_IN,
    message_of,
    post_sign_in,
)

pytestmark = pytest.mark.django_db
MakeUser = Callable[..., StaffUser]


def test_story_019_ac1_signing_in_shows_the_name_and_role(make_user: MakeUser) -> None:
    user = make_user(name="Grace Hopper")
    client = Client()
    response = post_sign_in(client, user.email, PASSWORD)
    assert response.status_code == 303
    assert response["Location"] == "/staff/queue"
    page = client.get(PROTECTED_PAGE).content.decode()
    assert "Grace Hopper" in page
    assert "Moderator" in page


def test_the_sign_in_form_has_the_documented_autocomplete_and_no_captcha() -> None:
    html = Client().get(SIGN_IN).content.decode()
    assert 'autocomplete="username"' in html
    assert 'autocomplete="current-password"' in html
    assert "captcha" not in html.lower()


def test_story_019_ac2_ac7_sr061_one_message_for_every_kind_of_failure(
    make_user: MakeUser,
) -> None:
    known = make_user()
    inactive = make_user()
    StaffUser.objects.filter(pk=inactive.pk).update(is_active=False)
    cases = [
        (known.email, "wrong password 123"),
        ("nobody@example.org", PASSWORD),
        (inactive.email, PASSWORD),  # the right password of a deactivated account
        ("", ""),
    ]
    seen = set()
    for number, (email, password) in enumerate(cases):
        response = post_sign_in(Client(), email, password, network=f"10.2.0.{number}")
        seen.add((response.status_code, message_of(response)))
    assert seen == {(400, "invalid")}


def test_sr061_unknown_and_wrong_password_take_about_the_same_time(make_user: MakeUser) -> None:
    known = make_user()
    wrong_times, unknown_times = [], []
    for number in range(20):
        for email, times in ((known.email, wrong_times), ("nobody@example.org", unknown_times)):
            start = time.perf_counter()
            post_sign_in(Client(), email, "wrong password 123", network=f"10.3.{number}.1")
            times.append(time.perf_counter() - start)
    median_wrong, median_unknown = statistics.median(wrong_times), statistics.median(unknown_times)
    assert abs(median_wrong - median_unknown) <= 0.25 * median_wrong


def test_sr052_the_session_key_rotates_and_the_old_key_is_dead(make_user: MakeUser) -> None:
    user = make_user()
    client = Client()
    session = client.session
    session["pre_login"] = "x"
    session.save()
    old_key = client.cookies["sid"].value
    post_sign_in(client, user.email, PASSWORD)
    new_key = client.cookies["sid"].value
    assert new_key != old_key
    assert not Session.objects.filter(session_key=old_key).exists()
    stale = Client()
    stale.cookies["sid"] = old_key
    assert stale.get(PROTECTED_PAGE).status_code == 302


@pytest.mark.parametrize(
    "payload",
    ["//evil.example", "/\\evil.example", "https://evil.example", "javascript:alert(1)", "/staffx"],
)
def test_sr065_unsafe_next_values_go_to_the_queue(make_user: MakeUser, payload: str) -> None:
    user = make_user()
    response = post_sign_in(Client(), user.email, PASSWORD, next=payload)
    assert response.status_code == 303
    assert response["Location"] == "/staff/queue"


def test_sr065_a_local_staff_path_is_kept(make_user: MakeUser) -> None:
    user = make_user()
    response = post_sign_in(Client(), user.email, PASSWORD, next="/staff/password?x=1")
    assert response["Location"] == "/staff/password?x=1"


def test_the_next_value_survives_a_failed_attempt_but_the_password_does_not(
    make_user: MakeUser,
) -> None:
    user = make_user()
    response = post_sign_in(Client(), user.email, "wrong password 123", next="/staff/password")
    html = response.content.decode()
    assert 'value="/staff/password"' in html
    assert "wrong password 123" not in html


def test_a_signed_in_user_visiting_sign_in_goes_to_the_queue(make_user: MakeUser) -> None:
    user = make_user()
    client = Client()
    post_sign_in(client, user.email, PASSWORD)
    response = client.get(SIGN_IN)
    assert response.status_code == 302
    assert response["Location"] == "/staff/queue"


def test_story_019_ac4_sr054_sign_out_ends_the_session_and_deletes_the_cookie(
    make_user: MakeUser,
) -> None:
    user = make_user()
    client = Client()
    post_sign_in(client, user.email, PASSWORD)
    key = client.cookies["sid"].value
    response = client.post("/staff/sign-out")
    assert response.status_code == 303
    assert response["Location"] == SIGN_IN
    assert response.cookies["sid"]["max-age"] == 0
    assert not Session.objects.filter(session_key=key).exists()
    assert client.get(PROTECTED_PAGE).status_code == 302


def test_sign_out_needs_a_post(make_user: MakeUser) -> None:
    user = make_user()
    client = Client()
    post_sign_in(client, user.email, PASSWORD)
    assert client.get("/staff/sign-out").status_code == 405
    assert client.get(PROTECTED_PAGE).status_code == 200


def test_story_019_ac6_no_session_means_redirect_and_no_change(make_user: MakeUser) -> None:
    make_user()
    client = Client()
    response = client.post("/staff/accounts/new", {"name": "X"})
    assert response.status_code == 302
    assert response["Location"].startswith(f"{SIGN_IN}?next=")
    assert StaffUser.objects.count() == 1


def test_sr055_deactivation_ends_the_session_at_the_next_request(make_user: MakeUser) -> None:
    user = make_user()
    client = Client()
    post_sign_in(client, user.email, PASSWORD)
    assert client.get(PROTECTED_PAGE).status_code == 200
    StaffUser.objects.filter(pk=user.pk).update(is_active=False)
    assert client.get(PROTECTED_PAGE).status_code == 302
    assert client.get(PROTECTED_PAGE).status_code == 302  # and it stays ended


def test_sr064_the_hasher_is_not_called_when_the_network_is_throttled(
    make_user: MakeUser, settings: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    user = make_user()
    settings.SIGNIN_LIMIT_PER_15_MIN = 1
    post_sign_in(Client(), user.email, "wrong password 123")  # uses the one allowed attempt

    def fail(*args: object, **kwargs: object) -> bool:
        raise AssertionError("the password hasher must not run for a throttled attempt")

    monkeypatch.setattr(auth, "_verify", fail)
    response = post_sign_in(Client(), user.email, PASSWORD)
    assert response.status_code == 429
    assert message_of(response) == "locked"


def test_sr066_logs_carry_the_staff_id_only(
    make_user: MakeUser, captured_logging: io.StringIO
) -> None:
    user = make_user(email="private.person@example.org")
    post_sign_in(Client(), "nobody.else@example.org", "wrong password 123", network="10.7.7.7")
    post_sign_in(Client(), user.email, "wrong password 123", network="10.7.7.8")
    post_sign_in(Client(), user.email, PASSWORD, network="10.7.7.9")
    output = captured_logging.getvalue()
    assert "signin_failed" in output
    assert "signin_success" in output
    assert f'"staff_id": {user.pk}' in output
    assert '"staff_id": null' in output  # the unknown email
    for secret in ("private.person", "nobody.else", PASSWORD, "wrong password", "10.7.7"):
        assert secret not in output


def test_sr094_a_third_concurrent_hash_waits_for_a_free_slot(settings: Any) -> None:
    settings.PASSWORD_HASH_CONCURRENCY = 2
    entered = threading.Event()
    done = threading.Event()

    def third() -> None:
        with auth.hashing_slot():
            entered.set()
        done.set()

    with auth.hashing_slot(), auth.hashing_slot():
        thread = threading.Thread(target=third)
        thread.start()
        assert not entered.wait(0.3)  # both slots are taken: the third caller is waiting
    assert done.wait(5)
    thread.join()
