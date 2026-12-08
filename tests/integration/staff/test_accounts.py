"""Create, edit, deactivate and reactivate accounts (STORY-031 AC1 to AC3; REQ-118; SR-060,
SR-072, SR-073)."""

from __future__ import annotations

from collections.abc import Callable

import pytest
from django.test import Client

from incident_reporting.staff.models import (
    AccountEventType,
    StaffAccountEvent,
    StaffRole,
    StaffUser,
)
from tests.integration.staff.conftest import (
    GENERIC_ERROR,
    PASSWORD,
    PROTECTED_PAGE,
    message_of,
    post_sign_in,
)

pytestmark = pytest.mark.django_db
MakeUser = Callable[..., StaffUser]
NEW_ACCOUNT = {
    "name": "New Person",
    "email": "New.Person@Example.org",
    "role": "MODERATOR",
    "password": "a brand new passphrase 1",
    "password_confirm": "a brand new passphrase 1",
}


@pytest.fixture
def admin_client(make_user: MakeUser) -> tuple[Client, StaffUser]:
    admin = make_user(StaffRole.ADMIN, name="Ada Admin")
    client = Client()
    post_sign_in(client, admin.email, PASSWORD, network="10.9.0.1")
    return client, admin


def test_story_031_ac1_the_new_person_can_sign_in_and_the_event_names_the_admin(
    admin_client: tuple[Client, StaffUser],
) -> None:
    client, admin = admin_client
    response = client.post("/staff/accounts/new", NEW_ACCOUNT)
    assert response.status_code == 303
    assert response["Location"] == "/staff/accounts"
    created = StaffUser.objects.get(email="new.person@example.org")  # stored in lower case
    assert created.role == StaffRole.MODERATOR
    assert created.password.startswith("argon2$argon2id$")  # SR-060
    event = StaffAccountEvent.objects.get(subject=created)
    assert event.event_type == AccountEventType.CREATED
    assert event.actor == admin
    assert "example.org" not in str(event.details)
    assert "passphrase" not in str(event.details)
    signed = post_sign_in(Client(), "NEW.person@example.org", NEW_ACCOUNT["password"])
    assert signed.status_code == 303


def test_story_031_ac1_the_list_shows_every_account(
    admin_client: tuple[Client, StaffUser],
) -> None:
    client, _admin = admin_client
    client.post("/staff/accounts/new", NEW_ACCOUNT)
    html = client.get("/staff/accounts").content.decode()
    assert "Ada Admin" in html
    assert "New Person" in html
    assert "Deactivate New Person" in html


def test_story_031_ac2_a_duplicate_email_in_any_case_is_refused(
    admin_client: tuple[Client, StaffUser],
) -> None:
    client, admin = admin_client
    response = client.post("/staff/accounts/new", {**NEW_ACCOUNT, "email": admin.email.upper()})
    assert response.status_code == 400
    assert "An account with this email already exists." in response.content.decode()
    assert StaffUser.objects.count() == 1


@pytest.mark.parametrize(
    ("password", "message"),
    [
        ("elevenchar1", "too short"),
        ("1q2w3e4r5t6y", "too common"),
        ("12345678901234", "entirely numeric"),
        ("tiny", "too short"),
    ],
)
def test_story_031_ac2_weak_passwords_are_refused_with_the_specific_error(
    admin_client: tuple[Client, StaffUser], password: str, message: str
) -> None:
    client, _admin = admin_client
    data = {**NEW_ACCOUNT, "password": password, "password_confirm": password}
    response = client.post("/staff/accounts/new", data)
    assert response.status_code == 400
    assert message in response.content.decode()
    assert StaffUser.objects.count() == 1


def test_story_031_ac2_mismatched_passwords_are_refused(
    admin_client: tuple[Client, StaffUser],
) -> None:
    client, _admin = admin_client
    response = client.post("/staff/accounts/new", {**NEW_ACCOUNT, "password_confirm": "other one"})
    assert response.status_code == 400
    assert "The passwords do not match." in response.content.decode()
    assert StaffUser.objects.count() == 1


def test_a_form_that_fails_keeps_the_input_but_never_the_password(
    admin_client: tuple[Client, StaffUser],
) -> None:
    client, _admin = admin_client
    response = client.post("/staff/accounts/new", {**NEW_ACCOUNT, "password": "tiny"})
    html = response.content.decode()
    assert 'value="New Person"' in html
    assert NEW_ACCOUNT["password_confirm"] not in html


def test_story_031_ac3_a_deactivated_person_cannot_sign_in_and_history_keeps_the_name(
    admin_client: tuple[Client, StaffUser], make_user: MakeUser
) -> None:
    client, admin = admin_client
    person = make_user(name="Mo Derator")
    open_session = Client()
    post_sign_in(open_session, person.email, PASSWORD, network="10.9.0.2")
    assert open_session.get(PROTECTED_PAGE).status_code == 200

    confirm = client.get(f"/staff/accounts/{person.pk}/deactivate")
    assert confirm.status_code == 200
    assert "Deactivate Mo Derator?" in confirm.content.decode()
    assert client.post(f"/staff/accounts/{person.pk}/deactivate").status_code == 303

    person.refresh_from_db()
    assert not person.is_active
    assert person.name == "Mo Derator"  # past actions stay attributed
    assert open_session.get(PROTECTED_PAGE).status_code == 302  # the open session ended
    response = post_sign_in(Client(), person.email, PASSWORD, network="10.9.0.3")
    assert (response.status_code, message_of(response)) == (400, "invalid")
    assert GENERIC_ERROR in response.content.decode()
    event = StaffAccountEvent.objects.get(subject=person, event_type=AccountEventType.DEACTIVATED)
    assert event.actor == admin


def test_reactivating_lets_the_person_sign_in_again(
    admin_client: tuple[Client, StaffUser], make_user: MakeUser
) -> None:
    client, admin = admin_client
    person = make_user()
    client.post(f"/staff/accounts/{person.pk}/deactivate")
    assert client.post(f"/staff/accounts/{person.pk}/reactivate").status_code == 303
    assert post_sign_in(Client(), person.email, PASSWORD, network="10.9.0.4").status_code == 303
    assert StaffAccountEvent.objects.filter(
        subject=person, event_type=AccountEventType.REACTIVATED, actor=admin
    ).exists()


def test_editing_changes_name_and_role_and_records_events(
    admin_client: tuple[Client, StaffUser], make_user: MakeUser
) -> None:
    client, admin = admin_client
    person = make_user()
    form = client.get(f"/staff/accounts/{person.pk}")
    assert form.status_code == 200
    assert f'value="{person.email}"' in form.content.decode()
    data = {"name": "Renamed", "email": person.email, "role": "ADMIN"}
    assert client.post(f"/staff/accounts/{person.pk}", data).status_code == 303
    person.refresh_from_db()
    assert (person.name, person.role) == ("Renamed", StaffRole.ADMIN)
    kinds = set(
        StaffAccountEvent.objects.filter(subject=person, actor=admin).values_list(
            "event_type", flat=True
        )
    )
    assert kinds == {AccountEventType.UPDATED, AccountEventType.ROLE_CHANGED}


def test_editing_to_an_email_used_by_another_account_is_refused(
    admin_client: tuple[Client, StaffUser], make_user: MakeUser
) -> None:
    client, admin = admin_client
    person = make_user()
    data = {"name": person.name, "email": admin.email.upper(), "role": "MODERATOR"}
    response = client.post(f"/staff/accounts/{person.pk}", data)
    assert response.status_code == 400
    person.refresh_from_db()
    assert person.email != admin.email


def test_sr073_extra_post_fields_are_ignored(
    admin_client: tuple[Client, StaffUser], make_user: MakeUser
) -> None:
    client, _admin = admin_client
    person = make_user()
    data = {
        "name": "Same",
        "email": person.email,
        "role": "MODERATOR",
        "is_active": "",
        "password": "x" * 20,
    }
    client.post(f"/staff/accounts/{person.pk}", data)
    person.refresh_from_db()
    assert person.is_active
    assert person.check_password(PASSWORD)  # an edit cannot set a password


@pytest.mark.parametrize("suffix", ["", "/deactivate", "/reactivate"])
@pytest.mark.parametrize("method", ["get", "post"])
def test_sr072_an_unknown_account_id_gives_404(
    admin_client: tuple[Client, StaffUser], suffix: str, method: str
) -> None:
    client, _admin = admin_client
    response = getattr(client, method)(f"/staff/accounts/99999{suffix}")
    expected = 405 if (method, suffix) == ("get", "/reactivate") else 404  # reactivate: POST only
    assert response.status_code == expected
