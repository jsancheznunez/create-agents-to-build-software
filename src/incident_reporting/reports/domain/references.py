"""Report references and public ids (ADR-006, REQ-116).

A reference is a bearer secret: 12 symbols (60 bits) from a 32-symbol alphabet without look-alike
characters. A public id (10 symbols) is a separate, non-secret id for public URLs. Both always come
from ``secrets``, also in ``seed_demo``.
"""

from __future__ import annotations

import re
import secrets

ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
REFERENCE_LENGTH = 12
PUBLIC_ID_LENGTH = 10
GROUP_SIZE = 4
_SEPARATORS = re.compile(r"[\s\-]+")


def _random_id(length: int) -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(length))


def new_reference() -> str:
    """Return a new 12-symbol reference, stored without dashes."""
    return _random_id(REFERENCE_LENGTH)


def new_public_id() -> str:
    """Return a new 10-symbol public id."""
    return _random_id(PUBLIC_ID_LENGTH)


def normalise_reference(raw: str) -> str | None:
    """Upper-case the text and drop spaces and dashes. ``None`` unless 12 valid symbols remain."""
    cleaned = _SEPARATORS.sub("", raw).upper()
    if len(cleaned) != REFERENCE_LENGTH or any(char not in ALPHABET for char in cleaned):
        return None
    return cleaned


def format_reference(ref: str) -> str:
    """Show a stored reference as ``XXXX-XXXX-XXXX``."""
    return "-".join(ref[i : i + GROUP_SIZE] for i in range(0, len(ref), GROUP_SIZE))
