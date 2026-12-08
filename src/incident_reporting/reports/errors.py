"""Domain errors of the reports app (contract 9.1). Views map them to HTTP in one place."""

from __future__ import annotations

from datetime import datetime
from typing import Literal


class DomainError(Exception):
    """Base class of every expected, user-visible domain failure."""


class ReportNotFound(DomainError):
    """No report matches (also used to hide reports the caller may not see)."""


class TransitionNotAllowed(DomainError):
    """The status change is not in the transition table (409)."""


class ConcurrentChange(DomainError):
    """Someone else changed the report first (409). Carries who and when (STORY-020 AC4)."""

    def __init__(self, decided_by: str, decided_at: datetime) -> None:
        super().__init__("The report was changed by someone else.")
        self.decided_by = decided_by  # staff name, "System" or "Reporter"
        self.decided_at = decided_at  # UTC


class PublishPreconditionFailed(DomainError):
    """Approval needs a map point and every photo decided (400)."""

    def __init__(self, code: Literal["no_map_point", "photos_undecided"]) -> None:
        super().__init__(code)
        self.code = code


class InvalidInput(DomainError):
    """A value failed validation. ``code`` is e.g. too_short, outside_area, duplicate_ref."""

    def __init__(self, field: str, code: str) -> None:
        super().__init__(f"{field}: {code}")
        self.field = field
        self.code = code


class ReportLocked(DomainError):
    """The edit is refused: a REJECTED report, or personal data of an anonymised report (409)."""
