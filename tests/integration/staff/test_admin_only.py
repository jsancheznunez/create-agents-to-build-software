"""Account management is for administrators only (STORY-031 AC5; REQ-111; SR-070)."""

from __future__ import annotations

from collections.abc import Callable

import pytest
from django.test import Client

from incident_reporting.staff.models import StaffRole, StaffUser
from tests.integration.staff.conftest import PASSWORD, post_sign_in

pytestmark = pytest.mark.django_db
MakeUser = Callable[..., StaffUser]
DENIED = b"You do not have access to this page."


def signed_in(user: StaffUser) -> Client:
    client = Client()
    post_sign_in(client, user.email, PASSWORD, network="10.1.0.1")
    return client


@pytest.mark.parametrize("method", ["get", "post"])
@pytest.mark.parametrize(
    "path",
    [
        "/staff/accounts",
        "/staff/accounts/new",
        "/staff/accounts/{id}",
        "/staff/accounts/{id}/deactivate",
        "/staff/accounts/{id}/reactivate",
    ],
)
def test_story_031_ac5_a_moderator_is_refused_on_every_account_route(
    make_user: MakeUser, path: str, method: str
) -> None:
    moderator, target = make_user(), make_user(name="Target")
    client = signed_in(moderator)
    response = getattr(client, method)(path.format(id=target.pk))
    assert response.status_code == 403
    assert DENIED in response.content


def test_story_031_ac5_direct_actions_by_a_moderator_change_nothing(make_user: MakeUser) -> None:
    moderator, target = make_user(), make_user(name="Target")
    client = signed_in(moderator)
    client.post(
        "/staff/accounts/new",
        {
            "name": "X",
            "email": "x@example.org",
            "role": "ADMIN",
            "password": "a" * 20,
            "password_confirm": "a" * 20,
        },
    )
    client.post(f"/staff/accounts/{target.pk}/deactivate")
    client.post(
        f"/staff/accounts/{target.pk}", {"name": "Hacked", "email": target.email, "role": "ADMIN"}
    )
    target.refresh_from_db()
    assert StaffUser.objects.count() == 2
    assert target.is_active
    assert target.name == "Target"
    assert target.role == StaffRole.MODERATOR


def test_the_staff_menu_shows_accounts_to_admins_only(make_user: MakeUser) -> None:
    admin_page = signed_in(make_user(StaffRole.ADMIN)).get("/staff/password").content.decode()
    moderator_page = signed_in(make_user()).get("/staff/password").content.decode()
    assert 'href="/staff/accounts"' in admin_page
    assert 'href="/staff/accounts"' not in moderator_page
    assert "Change password" in moderator_page


def test_the_403_page_does_not_say_which_account_exists(make_user: MakeUser) -> None:
    client = signed_in(make_user())
    assert DENIED in client.get("/staff/accounts/999999").content  # 403 before any lookup
