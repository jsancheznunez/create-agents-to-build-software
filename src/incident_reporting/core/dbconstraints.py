"""Small builders for CHECK conditions, shared by every app's models (data-model section 0).

SQLite does not enforce ``max_length``, so every length limit is a CHECK built here. Lookup
expressions are used because the ``length`` transform is not registered on text fields.
"""

from __future__ import annotations

from collections.abc import Iterable

from django.db.models import Q
from django.db.models.functions import Length
from django.db.models.lookups import Exact, GreaterThanOrEqual, LessThanOrEqual


def length_between(column: str, low: int, high: int) -> Q:
    """``low <= length(column) <= high``."""
    return Q(GreaterThanOrEqual(Length(column), low), LessThanOrEqual(Length(column), high))


def length_is(column: str, size: int) -> Q:
    """``length(column) = size``."""
    return Q(Exact(Length(column), size))


def null_or_length_between(column: str, low: int, high: int) -> Q:
    """Optional text: NULL, or a length in range. Empty strings are never stored."""
    return Q(**{column + "__isnull": True}) | length_between(column, low, high)


def one_of(column: str, values: Iterable[str]) -> Q:
    """``column IN (...)`` for an enumeration."""
    return Q(**{column + "__in": list(values)})


def null_or_one_of(column: str, values: Iterable[str]) -> Q:
    return Q(**{column + "__isnull": True}) | one_of(column, values)


def both_null_or_both_set(first: str, second: str) -> Q:
    """``(first IS NULL) = (second IS NULL)``."""
    return Q(**{first + "__isnull": True, second + "__isnull": True}) | Q(
        **{first + "__isnull": False, second + "__isnull": False}
    )


def between(column: str, low: int, high: int) -> Q:
    return Q(**{column + "__gte": low, column + "__lte": high})
