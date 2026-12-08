"""Shared pytest fixtures (ADR-015).

Settings come from ``incident_reporting.config.settings_test``: fixed non-secret keys, a temporary
data directory, ``DEMO_MODE`` on. Later work packages only add fixtures in their own files.
"""

from __future__ import annotations

import io
import logging
import logging.config
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from django.conf import settings
from django.test import Client
from django.utils import timezone

from incident_reporting.core.logging import build_logging_config
from incident_reporting.staff.models import StaffRole, StaffUser

DEFAULT_FROZEN_TIME = datetime(2026, 12, 8, 15, 0, 0, tzinfo=UTC)


@dataclass
class FrozenClock:
    """A controllable replacement for ``django.utils.timezone.now``."""

    current: datetime

    def now(self) -> datetime:
        return self.current

    def advance(self, **kwargs: float) -> datetime:
        self.current += timedelta(**kwargs)
        return self.current


@pytest.fixture
def freeze_now(monkeypatch: pytest.MonkeyPatch) -> Callable[[datetime | None], FrozenClock]:
    """Freeze ``timezone.now()``. Call the fixture with a time (UTC) to start the clock.

    Code under test must call ``timezone.now()`` through the module, never ``from ... import now``.
    """

    def start(at: datetime | None = None) -> FrozenClock:
        clock = FrozenClock(at or DEFAULT_FROZEN_TIME)
        monkeypatch.setattr(timezone, "now", clock.now)
        return clock

    return start


@pytest.fixture
def media_root() -> Path:
    """The temporary media directory configured by the test settings."""
    return Path(settings.MEDIA_ROOT)


@pytest.fixture
def make_staff(db: None) -> Callable[..., StaffUser]:
    """Create a staff account. The account has no usable password: sign in with ``force_login``."""
    counter = 0

    def create(role: str = StaffRole.MODERATOR, email: str | None = None) -> StaffUser:
        nonlocal counter
        counter += 1
        return StaffUser.objects.create_user(
            email=email or f"staff{counter}@example.org", name=f"Staff {counter}", role=role
        )

    return create


@pytest.fixture
def moderator(make_staff: Callable[..., StaffUser]) -> StaffUser:
    return make_staff(StaffRole.MODERATOR)


@pytest.fixture
def administrator(make_staff: Callable[..., StaffUser]) -> StaffUser:
    return make_staff(StaffRole.ADMIN)


@pytest.fixture
def captured_logging() -> Iterator[io.StringIO]:
    """Route the app's JSON logging (handler, filter, formatter) into a buffer."""
    stream = io.StringIO()
    logging.config.dictConfig(build_logging_config("INFO", stream=stream))
    yield stream
    logging.config.dictConfig(settings.LOGGING)


@pytest.fixture
def csrf_client() -> Client:
    """A client that enforces CSRF checks, like a browser."""
    return Client(enforce_csrf_checks=True)
