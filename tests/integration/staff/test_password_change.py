"""Changing one's own password (STORY-031 AC6; SR-055, SR-060, SR-073)."""

from __future__ import annotations

from collections.abc import Callable

import pytest
from django.test import Client

from incident_reporting.staff.models import AccountEventType, StaffAccountEvent, StaffUser
from tests.integration.staff.conftest import NEW_PASSWORD, PASSWORD, post_sign_in

pytestmark = pytest.mark.django_db
MakeUser = Callable[..., StaffUser]
URL = "/staff/password"


def form(current: str = PASSWORD, new: str = NEW_PASSWORD, confirm: str | None = None) -> dict:
    return {
        "current_password": current,
        "new_password": new,
        "new_password_confirm": new if confirm is None else confirm,
    }


def test_story_031_ac6_the_new_password_works_and_the_old_one_does_not(
    make_user: MakeUser,
) -> None:
    user = make_user()
    client = Client()
    post_sign_in(client, user.email, PASSWORD)
    response = client.post(URL, form())
    assert response.status_code == 303
    assert response["Location"] == "/staff/queue"
    assert post_sign_in(Client(), user.email, PASSWORD, network="10.4.0.1").status_code == 400
    assert post_sign_in(Client(), user.email, NEW_PASSWORD, network="10.4.0.2").status_code == 303
    user.refresh_from_db()
    assert user.password.startswith("argon2$argon2id$")
    assert user.password_changed_at is not None
    event = StaffAccountEvent.objects.get(
        subject=user, event_type=AccountEventType.PASSWORD_CHANGED
    )
    assert event.actor == user
    assert PASSWORD not in str(event.details)
    assert NEW_PASSWORD not in str(event.details)


def test_the_success_message_is_shown_on_the_next_staff_page(make_user: MakeUser) -> None:
    user = make_user()
    client = Client()
    post_sign_in(client, user.email, PASSWORD)
    client.post(URL, form())
    assert "Your password was changed." in client.get(URL).content.decode()


def test_sr055_the_current_session_stays_and_other_sessions_end(make_user: MakeUser) -> None:
    user = make_user()
    here, elsewhere = Client(), Client()
    post_sign_in(here, user.email, PASSWORD, network="10.4.1.1")
    post_sign_in(elsewhere, user.email, PASSWORD, network="10.4.1.2")
    assert elsewhere.get(URL).status_code == 200
    here.post(URL, form())
    assert here.get(URL).status_code == 200
    assert elsewhere.get(URL).status_code == 302


def test_a_wrong_current_password_is_refused_and_nothing_changes(make_user: MakeUser) -> None:
    user = make_user()
    client = Client()
    post_sign_in(client, user.email, PASSWORD)
    response = client.post(URL, form(current="not my password 1"))
    assert response.status_code == 400
    assert "Your current password is incorrect." in response.content.decode()
    user.refresh_from_db()
    assert user.check_password(PASSWORD)
    assert not StaffAccountEvent.objects.filter(
        event_type=AccountEventType.PASSWORD_CHANGED
    ).exists()


@pytest.mark.parametrize(
    ("new", "confirm", "message"),
    [
        ("tiny", None, "too short"),
        ("1q2w3e4r5t6y", None, "too common"),
        (NEW_PASSWORD, "something else", "The passwords do not match."),
    ],
)
def test_weak_or_mismatched_new_passwords_are_refused(
    make_user: MakeUser, new: str, confirm: str | None, message: str
) -> None:
    user = make_user()
    client = Client()
    post_sign_in(client, user.email, PASSWORD)
    response = client.post(URL, form(new=new, confirm=confirm))
    assert response.status_code == 400
    assert message in response.content.decode()
    user.refresh_from_db()
    assert user.check_password(PASSWORD)


def test_sr073_extra_post_fields_cannot_change_the_role_or_status(make_user: MakeUser) -> None:
    user = make_user()
    client = Client()
    post_sign_in(client, user.email, PASSWORD)
    client.post(URL, {**form(), "role": "ADMIN", "is_active": "", "email": "x@example.org"})
    user.refresh_from_db()
    assert user.role == "MODERATOR"
    assert user.is_active
    assert user.email != "x@example.org"


def test_the_password_form_fields_are_labelled_and_paste_is_allowed(make_user: MakeUser) -> None:
    user = make_user()
    client = Client()
    post_sign_in(client, user.email, PASSWORD)
    html = client.get(URL).content.decode()
    assert 'autocomplete="current-password"' in html
    assert html.count('autocomplete="new-password"') == 2
    assert "onpaste" not in html.lower()
