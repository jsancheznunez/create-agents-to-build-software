"""Start-up guard: demo accounts must not exist when demo mode is off (SR-024, SEC-013)."""

from __future__ import annotations

from django.db import OperationalError, ProgrammingError

from incident_reporting.config.env import ConfigError
from incident_reporting.staff.models import AccountEventType, StaffAccountEvent

DEMO_SOURCE = "seed_demo"


def assert_no_active_demo_accounts() -> None:
    """Raise ``ConfigError`` while an active account created by ``seed_demo`` exists.

    Call it when ``DEMO_MODE`` is false. A database that is not migrated yet has no accounts, so
    that case passes.
    """
    try:
        found = StaffAccountEvent.objects.filter(
            event_type=AccountEventType.CREATED,
            details__source=DEMO_SOURCE,
            subject__is_active=True,
        ).exists()
    except (OperationalError, ProgrammingError):
        return
    if found:
        raise ConfigError(
            ["DEMO_MODE=false is refused while active demo accounts exist. Reset the data first"]
        )
