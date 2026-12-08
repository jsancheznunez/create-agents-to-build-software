"""Database configuration. STUB from WP-001: plain SQLite at ``DATA_DIR/db.sqlite3``.

WP-002 owns this file from here on (PRAGMAs, ``timeout``, ``transaction_mode``). It keeps the
``build_databases(data_dir)`` signature, which ``settings.py`` calls.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any


def build_databases(data_dir: Path) -> dict[str, dict[str, Any]]:
    """Return the ``DATABASES`` setting. Requests are not wrapped in a transaction (ADR-003)."""
    return {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": data_dir / "db.sqlite3",
            "ATOMIC_REQUESTS": False,
        }
    }
