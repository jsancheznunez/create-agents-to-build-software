"""The last active administrator cannot be deactivated or demoted (STORY-031 AC4)."""

from __future__ import annotations

from collections.abc import Callable

import pytest
from django.test import Client

from incident_reporting.staff.errors import LastAdministratorError
from incident_reporting.staff.models import (
    AccountEventType,
    StaffAccountEvent,
    StaffRole,
    StaffUser,
)
from incident_reporting.staff.services import accounts
from tests.integration.staff.conftest import PASSWORD, post_sign_in

pytestmark = pytest.mark.django_db
MakeUser = Callable[..., StaffUser]
MESSAGE = "There must be at least one active administrator."


def sign_in(user: StaffUser, network: str = "10.8.0.1") -> Client:
    client = Client()
    post_sign_in(client, user.email, PASSWORD, network=network)
    return client


def test_story_031_ac4_the_only_admin_cannot_deactivate_themselves(make_user: MakeUser) -> None:
    admin = make_user(StaffRole.ADMIN)
    client = sign_in(admin)
    response = client.post(f"/staff/accounts/{admin.pk}/deactivate")
    assert response.status_code == 409
    assert MESSAGE in response.content.decode()
    admin.refresh_from_db()
    assert admin.is_active
    assert client.get("/staff/accounts").status_code == 200  # still signed in
    assert not StaffAccountEvent.objects.filter(event_type=AccountEventType.DEACTIVATED).exists()


def test_story_031_ac4_the_only_admin_cannot_become_a_moderator(make_user: MakeUser) -> None:
    admin = make_user(StaffRole.ADMIN)
    client = sign_in(admin)
    data = {"name": admin.name, "email": admin.email, "role": "MODERATOR"}
    response = client.post(f"/staff/accounts/{admin.pk}", data)
    assert response.status_code == 409
    assert MESSAGE in response.content.decode()
    admin.refresh_from_db()
    assert admin.role == StaffRole.ADMIN


def test_with_a_second_active_admin_one_can_be_deactivated_or_demoted(
    make_user: MakeUser,
) -> None:
    first, second = make_user(StaffRole.ADMIN), make_user(StaffRole.ADMIN)
    client = sign_in(first)
    data = {"name": second.name, "email": second.email, "role": "MODERATOR"}
    assert client.post(f"/staff/accounts/{second.pk}", data).status_code == 303
    assert client.post(f"/staff/accounts/{first.pk}/deactivate").status_code == 409


def test_a_deactivated_admin_does_not_count_as_an_active_one(make_user: MakeUser) -> None:
    active, other = make_user(StaffRole.ADMIN), make_user(StaffRole.ADMIN)
    StaffUser.objects.filter(pk=other.pk).update(is_active=False)
    with pytest.raises(LastAdministratorError):
        accounts.deactivate(active.pk, active.pk)


def test_the_service_refuses_to_demote_or_deactivate_the_last_admin(make_user: MakeUser) -> None:
    admin = make_user(StaffRole.ADMIN)
    with pytest.raises(LastAdministratorError):
        accounts.update_account(admin.pk, admin.name, admin.email, StaffRole.MODERATOR, admin.pk)
    with pytest.raises(LastAdministratorError):
        accounts.deactivate(admin.pk, admin.pk)
    admin.refresh_from_db()
    assert admin.is_active
    assert admin.role == StaffRole.ADMIN


def test_deactivating_a_moderator_never_trips_the_rule(make_user: MakeUser) -> None:
    admin, moderator = make_user(StaffRole.ADMIN), make_user()
    accounts.deactivate(moderator.pk, admin.pk)
    moderator.refresh_from_db()
    assert not moderator.is_active
