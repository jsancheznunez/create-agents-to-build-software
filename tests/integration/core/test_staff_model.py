"""The staff models and migration 0001 (data-model 4.1 and 4.10, SR-060, SR-024)."""

from __future__ import annotations

from collections.abc import Callable

import pytest
from django.db import IntegrityError, transaction

from incident_reporting.config.env import ConfigError
from incident_reporting.staff.guards import assert_no_active_demo_accounts
from incident_reporting.staff.models import (
    AccountEventType,
    StaffAccountEvent,
    StaffRole,
    StaffUser,
)

pytestmark = pytest.mark.django_db


def test_sr060_the_stored_hash_is_argon2id() -> None:
    user = StaffUser.objects.create_user("a@example.org", "A", password="a-long-enough-pass-1")
    assert user.password.startswith("argon2$argon2id$")
    assert user.check_password("a-long-enough-pass-1")


def test_a_user_created_without_a_password_cannot_sign_in() -> None:
    user = StaffUser.objects.create_user("a@example.org", "A")
    assert not user.has_usable_password()


def test_the_email_is_stored_lower_case() -> None:
    user = StaffUser.objects.create_user("  Mixed.Case@Example.ORG ", "A")
    user.refresh_from_db()
    assert user.email == "mixed.case@example.org"


def test_the_database_refuses_an_upper_case_email() -> None:
    user = StaffUser.objects.create_user("a@example.org", "A")
    with pytest.raises(IntegrityError), transaction.atomic():
        StaffUser.objects.filter(pk=user.pk).update(email="A@EXAMPLE.ORG")


def test_the_email_is_unique() -> None:
    StaffUser.objects.create_user("a@example.org", "A")
    with pytest.raises(IntegrityError), transaction.atomic():
        StaffUser.objects.create_user("a@example.org", "Other")


def test_the_database_refuses_an_unknown_role_and_an_empty_name() -> None:
    user = StaffUser.objects.create_user("a@example.org", "A")
    with pytest.raises(IntegrityError), transaction.atomic():
        StaffUser.objects.filter(pk=user.pk).update(role="OWNER")
    with pytest.raises(IntegrityError), transaction.atomic():
        StaffUser.objects.filter(pk=user.pk).update(name="")


def test_the_default_role_is_moderator_and_admin_is_flagged() -> None:
    assert StaffUser.objects.create_user("m@example.org", "M").role == StaffRole.MODERATOR
    admin = StaffUser.objects.create_user("a@example.org", "A", role=StaffRole.ADMIN)
    assert admin.is_admin
    assert not StaffUser.objects.get(email="m@example.org").is_admin


def test_the_model_has_no_lockout_columns_and_no_permission_mixin() -> None:
    columns = {field.name for field in StaffUser._meta.get_fields()}
    assert not columns & {"failed_login_count", "first_failed_login_at", "locked_until"}
    assert not hasattr(StaffUser, "user_permissions")
    assert not hasattr(StaffUser, "is_superuser")


def test_the_table_names_match_the_data_model() -> None:
    assert StaffUser._meta.db_table == "staff_users"
    assert StaffAccountEvent._meta.db_table == "staff_account_events"


def test_account_events_keep_their_details(make_staff: Callable[..., StaffUser]) -> None:
    subject = make_staff()
    event = StaffAccountEvent.objects.create(
        subject=subject, event_type=AccountEventType.CREATED, details={"source": "seed_demo"}
    )
    event.refresh_from_db()
    assert event.actor is None
    assert event.details == {"source": "seed_demo"}


def test_the_database_refuses_an_unknown_event_type(make_staff: Callable[..., StaffUser]) -> None:
    with pytest.raises(IntegrityError), transaction.atomic():
        StaffAccountEvent.objects.create(subject=make_staff(), event_type="HACKED")


def test_sr024_guard_passes_without_demo_accounts(make_staff: Callable[..., StaffUser]) -> None:
    StaffAccountEvent.objects.create(subject=make_staff(), event_type=AccountEventType.CREATED)
    assert_no_active_demo_accounts()


def test_sr024_guard_refuses_an_active_demo_account(make_staff: Callable[..., StaffUser]) -> None:
    subject = make_staff()
    StaffAccountEvent.objects.create(
        subject=subject, event_type=AccountEventType.CREATED, details={"source": "seed_demo"}
    )
    with pytest.raises(ConfigError) as caught:
        assert_no_active_demo_accounts()
    assert "demo accounts" in str(caught.value)


def test_sr024_guard_ignores_a_deactivated_demo_account(
    make_staff: Callable[..., StaffUser],
) -> None:
    subject = make_staff()
    StaffAccountEvent.objects.create(
        subject=subject, event_type=AccountEventType.CREATED, details={"source": "seed_demo"}
    )
    StaffUser.objects.filter(pk=subject.pk).update(is_active=False)
    assert_no_active_demo_accounts()
