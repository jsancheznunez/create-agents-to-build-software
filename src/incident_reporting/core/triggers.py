"""Append-only triggers (data-model 4.12, SR-142). Used by two migrations.

Each trigger refuses every UPDATE. There is no DELETE trigger: the report cascade at retention
must work. Created only on SQLite. PostgreSQL equivalent (not used here): a ``BEFORE UPDATE`` row
trigger that raises an exception, or ``REVOKE UPDATE`` on the table for the application role.
"""

from __future__ import annotations

from typing import Any

APPEND_ONLY_MESSAGE = "append-only"


def trigger_name(table: str) -> str:
    return f"trg_{table}__append_only"


def create_append_only(schema_editor: Any, table: str) -> None:
    if schema_editor.connection.vendor != "sqlite":
        return
    schema_editor.execute(
        f"CREATE TRIGGER {trigger_name(table)} BEFORE UPDATE ON {table} "
        f"BEGIN SELECT RAISE(ABORT, '{APPEND_ONLY_MESSAGE}'); END"
    )


def drop_append_only(schema_editor: Any, table: str) -> None:
    if schema_editor.connection.vendor != "sqlite":
        return
    schema_editor.execute(f"DROP TRIGGER IF EXISTS {trigger_name(table)}")
