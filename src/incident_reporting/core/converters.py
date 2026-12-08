"""URL path converters that accept only the exact id formats (SR-097, contract section 1)."""

from __future__ import annotations

from django.urls import register_converter


class _RegexConverter:
    regex = ""

    def to_python(self, value: str) -> str:
        return value

    def to_url(self, value: str) -> str:
        return str(value)


class TokenConverter(_RegexConverter):
    """A staged-photo token: 32 lower-case hex characters."""

    regex = "[0-9a-f]{32}"


class PhotoPublicIdConverter(_RegexConverter):
    """A public photo id: 22 URL-safe characters."""

    regex = "[A-Za-z0-9_-]{22}"


class PublicIdConverter(_RegexConverter):
    """A public report id: 10 symbols from the reference alphabet."""

    regex = "[2-9A-HJ-NP-Z]{10}"


CONVERTERS: dict[str, type[_RegexConverter]] = {
    "token": TokenConverter,
    "photo_public_id": PhotoPublicIdConverter,
    "public_id": PublicIdConverter,
}


def register_all() -> None:
    """Register the converters. Called once from ``CoreConfig.ready`` before the URLconf loads."""
    for name, converter in CONVERTERS.items():
        register_converter(converter, name)
