"""Calendar-month arithmetic of the retention cutoff (STORY-034 AC3, ADR-013 step 2)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from incident_reporting.reports.services.retention import cutoff_for, subtract_months


def at(year: int, month: int, day: int) -> datetime:
    return datetime(year, month, day, 15, 0, 0, tzinfo=UTC)


@pytest.mark.parametrize(
    ("start", "months", "expected"),
    [
        (at(2026, 12, 8), 12, at(2025, 12, 8)),
        (at(2026, 12, 8), 1, at(2026, 11, 8)),
        (at(2026, 3, 31), 1, at(2026, 2, 28)),  # the 31st clamps to the month's length
        (at(2026, 5, 31), 1, at(2026, 4, 30)),
        (at(2028, 3, 31), 1, at(2028, 2, 29)),  # leap year
        (at(2028, 2, 29), 12, at(2027, 2, 28)),  # leap day, one year back
        (at(2028, 2, 29), 48, at(2024, 2, 29)),  # leap day to leap day
        (at(2026, 1, 15), 2, at(2025, 11, 15)),  # crosses a year
    ],
)
def test_subtract_months_clamps_the_day_to_the_month(
    start: datetime, months: int, expected: datetime
) -> None:
    assert subtract_months(start, months) == expected


def test_the_time_of_day_and_zone_are_kept() -> None:
    result = cutoff_for(datetime(2026, 12, 8, 15, 30, 45, 123456, tzinfo=UTC), 12)
    assert result == datetime(2025, 12, 8, 15, 30, 45, 123456, tzinfo=UTC)
