"""Database configuration (ADR-003): SQLite in WAL mode, owned by WP-002.

``build_databases(data_dir)`` is called by ``settings.py``. The PRAGMAs run on **every** new
connection (web threads, the worker and management commands), so ``secure_delete`` is always on.
Requests are not wrapped in a transaction: every service opens its own short ``atomic()``.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

# The only SQL text outside migrations: constant PRAGMAs (data-model section 0).
INIT_PRAGMAS = (
    "PRAGMA journal_mode=WAL; "
    "PRAGMA synchronous=NORMAL; "
    "PRAGMA secure_delete=ON; "
    "PRAGMA temp_store=MEMORY;"
)
BUSY_TIMEOUT_SECONDS = 20
MIN_SQLITE_VERSION = (3, 35, 0)


@dataclass(frozen=True, slots=True)
class WalCheckpoint:
    """The row returned by ``PRAGMA wal_checkpoint``. ``busy = 1`` means a reader blocked it."""

    busy: int
    log_frames: int
    checkpointed_frames: int


def checkpoint_wal() -> WalCheckpoint | None:
    """Run ``wal_checkpoint(TRUNCATE)`` (ADR-013) so redacted or deleted text leaves the WAL.

    Returns ``None`` on a database that has no WAL. A busy result is not an error: the caller logs
    it and the next housekeeping cycle tries again.
    """
    # Imported late: ``settings.py`` imports this module before Django is configured.
    from django.db import OperationalError, connection

    if connection.vendor != "sqlite":
        return None
    try:
        with connection.cursor() as cursor:
            cursor.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            row = cursor.fetchone()
    except OperationalError:  # "database table is locked": a reader or writer is in the way
        return WalCheckpoint(busy=1, log_frames=-1, checkpointed_frames=-1)
    if row is None:
        return None
    return WalCheckpoint(busy=int(row[0]), log_frames=int(row[1]), checkpointed_frames=int(row[2]))


def build_databases(data_dir: Path) -> dict[str, dict[str, Any]]:
    """Return the ``DATABASES`` setting."""
    return {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": data_dir / "db.sqlite3",
            "ATOMIC_REQUESTS": False,
            "OPTIONS": {
                "timeout": BUSY_TIMEOUT_SECONDS,
                # IMMEDIATE takes the write lock at BEGIN, which avoids lock-upgrade deadlocks.
                "transaction_mode": "IMMEDIATE",
                "init_command": INIT_PRAGMAS,
            },
            # A file database, not memory, so WAL and the residue test behave like production.
            "TEST": {"NAME": str(data_dir / "test.sqlite3")},
        }
    }
