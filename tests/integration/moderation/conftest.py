"""Fixtures for the moderation page tests (WP-012)."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest
from django.test import Client

from incident_reporting.staff.models import StaffUser
from tests.integration.moderation.support import signed_in


@pytest.fixture(autouse=True)
def media_dir(tmp_path: Path, settings: object) -> Path:
    """Every moderation test gets its own empty media directory."""
    settings.MEDIA_ROOT = tmp_path  # type: ignore[attr-defined]
    return tmp_path


@pytest.fixture
def client_for() -> Callable[[StaffUser], Client]:
    """A CSRF-enforcing client signed in as the given account."""
    return signed_in


@pytest.fixture
def staff_client(moderator: StaffUser) -> Client:
    return signed_in(moderator)
