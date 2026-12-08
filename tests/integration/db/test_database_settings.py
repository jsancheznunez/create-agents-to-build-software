"""ADR-003: the PRAGMAs on every connection, the SQLite version, migrations both ways (WP-002).

"Web, worker and management command" differ only in the process, not in the settings: a request
thread, a plain new connection and a fresh interpreter (as ``manage.py`` starts) are all checked.
"""

from __future__ import annotations

import os
import subprocess
import sys
import threading
from pathlib import Path

import pytest
from django.core.management import call_command
from django.db import connection, connections

from incident_reporting.config.database import MIN_SQLITE_VERSION
from incident_reporting.config.settings_test import TEST_ENVIRON
from tests.factories import ensure_reference_data

ROOT = Path(__file__).resolve().parents[3]
PRAGMAS = {
    "journal_mode": "wal",
    "synchronous": 1,  # NORMAL
    "secure_delete": 1,
    "temp_store": 2,  # MEMORY
    "foreign_keys": 1,
}


def read_pragmas(conn: object) -> dict[str, object]:
    with conn.cursor() as cursor:  # type: ignore[attr-defined]
        values = {}
        for name in PRAGMAS:
            cursor.execute(f"PRAGMA {name}")
            values[name] = cursor.fetchone()[0]
        return values


@pytest.mark.django_db
def test_the_sqlite_version_supports_partial_indexes_and_returning() -> None:
    assert connection.Database.sqlite_version_info >= MIN_SQLITE_VERSION


@pytest.mark.django_db
def test_transaction_mode_and_timeout_are_configured() -> None:
    options = connection.settings_dict["OPTIONS"]
    assert options["transaction_mode"] == "IMMEDIATE"
    assert options["timeout"] == 20
    assert connection.settings_dict["ATOMIC_REQUESTS"] is False


@pytest.mark.django_db
def test_pragmas_on_the_current_connection() -> None:
    assert read_pragmas(connection) == PRAGMAS


@pytest.mark.django_db(transaction=True)
def test_pragmas_on_a_fresh_worker_connection() -> None:
    fresh = connections.create_connection("default")
    try:
        assert read_pragmas(fresh) == PRAGMAS
    finally:
        fresh.close()


@pytest.mark.django_db(transaction=True)
def test_pragmas_on_a_fresh_web_thread_connection() -> None:
    seen: list[dict[str, object]] = []

    def serve() -> None:
        try:
            seen.append(read_pragmas(connections["default"]))
        finally:
            connections.close_all()

    thread = threading.Thread(target=serve)
    thread.start()
    thread.join()
    assert seen == [PRAGMAS]


def test_pragmas_in_a_fresh_management_command_process(tmp_path: Path) -> None:
    code = (
        "import django; django.setup()\n"
        "from django.db import connection\n"
        "c = connection.cursor()\n"
        "for n in ('journal_mode', 'secure_delete', 'temp_store'):\n"
        "    c.execute('PRAGMA ' + n); print(n, c.fetchone()[0])\n"
    )
    env = {
        **os.environ,
        **TEST_ENVIRON,
        "DATA_DIR": str(tmp_path),
        "PYTHONPATH": str(ROOT / "src"),
        "DJANGO_SETTINGS_MODULE": "incident_reporting.config.settings",
    }
    result = subprocess.run(
        [sys.executable, "-c", code], env=env, capture_output=True, text=True, check=True
    )
    assert result.stdout.split() == ["journal_mode", "wal", "secure_delete", "1", "temp_store", "2"]


OWN_APPS = ("staff", "core", "catalog", "reports", "photos", "retention")


@pytest.mark.django_db(transaction=True)
def test_migrate_to_zero_and_back() -> None:
    call_command("migrate", "staff", "zero", verbosity=0)  # also unapplies the apps that need it
    call_command("migrate", "core", "zero", verbosity=0)
    tables = set(connection.introspection.table_names())
    assert not tables & {"reports", "report_events", "categories", "photos", "staff_users"}
    with connection.cursor() as cursor:
        cursor.execute("SELECT name FROM sqlite_master WHERE type = 'trigger'")
        assert cursor.fetchall() == []
    call_command("migrate", verbosity=0)
    tables = set(connection.introspection.table_names())
    assert {"reports", "report_events", "categories", "photos", "throttle_counters"} <= tables
    ensure_reference_data()  # the transactional teardown flushes the migrated rows


@pytest.mark.django_db
def test_makemigrations_check_reports_no_drift() -> None:
    call_command("makemigrations", "--check", "--dry-run", verbosity=0)
