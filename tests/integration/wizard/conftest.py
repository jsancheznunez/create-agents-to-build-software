"""Fixtures for the report-flow tests: a private media directory and no minimum submit time."""

from __future__ import annotations

from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def media_dir(tmp_path: Path, settings: object) -> Path:
    settings.MEDIA_ROOT = tmp_path  # type: ignore[attr-defined]
    return tmp_path


@pytest.fixture(autouse=True)
def no_minimum_submit_time(settings: object) -> None:
    """Happy-path tests finish a report in milliseconds: switch the too-fast rule off.

    ``test_abuse.py`` turns it back on for its own tests.
    """
    settings.MIN_SUBMIT_SECONDS = 0  # type: ignore[attr-defined]
