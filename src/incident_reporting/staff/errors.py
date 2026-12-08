"""Staff account errors (contract 9.1)."""

from __future__ import annotations


class StaffError(Exception):
    """Base class for the staff account errors."""


class LastAdministratorError(StaffError):
    """The change would leave no active administrator (STORY-031 AC4)."""


class DuplicateEmailError(StaffError):
    """Another account already uses this email (compared in lower case)."""


class AccountNotFoundError(StaffError):
    """No staff account has this id (SR-072)."""


class WrongCurrentPasswordError(StaffError):
    """The current password given for a password change is not correct."""
