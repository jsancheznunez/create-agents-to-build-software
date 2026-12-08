"""Typed photo errors (contract 9.1). The wizard turns them into translated messages."""

from __future__ import annotations


class PhotoError(Exception):
    """Base class of every photo error."""


class PhotoTooLarge(PhotoError):
    """A file is over ``PHOTO_MAX_BYTES`` (also raised for files the upload handler skipped)."""

    def __init__(self, file_name: str) -> None:
        super().__init__(file_name)
        self.file_name = file_name


class PhotoTypeNotAllowed(PhotoError):
    """Wrong format, too many pixels, truncated or undecodable."""

    def __init__(self, file_name: str) -> None:
        super().__init__(file_name)
        self.file_name = file_name


class PhotoLimitReached(PhotoError):
    """More than three photos for one report."""


class StagingFull(PhotoError):
    """The staging area is over ``STAGING_MAX_BYTES``: new photos get 503."""


class PhotoNotFound(PhotoError):
    """The photo does not exist, or does not belong to the report (SR-072). Additive to 9.1."""
