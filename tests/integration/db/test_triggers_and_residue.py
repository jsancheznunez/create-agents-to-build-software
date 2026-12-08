"""Append-only triggers (SR-142) and redaction residue in the database bytes (SR-140, WP-002)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from django.db import IntegrityError, connection, transaction

from incident_reporting.reports.domain.enums import ReportStatus
from incident_reporting.reports.domain.rules import REDACTED_PLACEHOLDER
from incident_reporting.reports.models import Report, ReportEvent, ReportInternalNote
from incident_reporting.staff.models import AccountEventType, StaffAccountEvent
from tests.factories import make_event, make_report, make_staff


@pytest.mark.django_db
def test_report_events_cannot_be_updated_but_can_be_deleted_with_the_report() -> None:
    report = make_report()
    event = make_event(report, public_note="first")
    with pytest.raises(IntegrityError, match="append-only"), transaction.atomic():
        ReportEvent.objects.filter(pk=event.pk).update(public_note="rewritten")
    event.public_note = "again"
    with pytest.raises(IntegrityError, match="append-only"), transaction.atomic():
        event.save()
    assert ReportEvent.objects.get(pk=event.pk).public_note == "first"
    report.delete()  # the cascade is a DELETE, which has no trigger
    assert not ReportEvent.objects.exists()


@pytest.mark.django_db
def test_internal_notes_cannot_be_updated_but_cascade_on_delete() -> None:
    report = make_report()
    note = ReportInternalNote.objects.create(report=report, author=make_staff(), body="a")
    with pytest.raises(IntegrityError, match="append-only"), transaction.atomic():
        ReportInternalNote.objects.filter(pk=note.pk).update(body="b")
    report.delete()
    assert not ReportInternalNote.objects.exists()


@pytest.mark.django_db
def test_staff_account_events_cannot_be_updated() -> None:
    staff = make_staff()
    event = StaffAccountEvent.objects.create(subject=staff, event_type=AccountEventType.CREATED)
    with pytest.raises(IntegrityError, match="append-only"), transaction.atomic():
        StaffAccountEvent.objects.filter(pk=event.pk).update(event_type=AccountEventType.UPDATED)
    StaffAccountEvent.objects.filter(pk=event.pk).delete()  # not blocked: no DELETE trigger
    assert not StaffAccountEvent.objects.exists()


# ---- SR-140: redacted text is not recoverable from the file bytes ---------------------------

MARKER = "ZXQ-PRIVATE-DESCRIPTION-MARKER-4471"
EMAIL_MARKER = "zxq.private.reporter.4471@example.org"


def file_bytes(path: Path) -> bytes:
    wal = Path(str(path) + "-wal")
    return path.read_bytes() + (wal.read_bytes() if wal.exists() else b"")


def test_control_without_secure_delete_the_marker_survives(tmp_path: Path) -> None:
    """The byte search can fail: with secure_delete off, the old text stays in the file."""
    path = tmp_path / "control.sqlite3"
    conn = sqlite3.connect(path, isolation_level=None)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA secure_delete=OFF")
    conn.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, body TEXT)")
    conn.execute("INSERT INTO t (body) VALUES (?)", (MARKER * 3,))
    conn.execute("UPDATE t SET body = 'x'")
    conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    conn.close()
    assert MARKER.encode() in file_bytes(path)


@pytest.mark.django_db(transaction=True)
def test_redacted_description_and_removed_email_are_gone_from_the_database_file() -> None:
    report = make_report(description=MARKER * 3, reporter_email=EMAIL_MARKER)
    make_event(report, public_note=None)
    path = Path(connection.settings_dict["NAME"])
    assert MARKER.encode() in file_bytes(path)  # the marker really was written

    Report.objects.filter(pk=report.pk).update(
        description=REDACTED_PLACEHOLDER, reporter_email=None, status=ReportStatus.SUBMITTED
    )
    # A second reader with an open connection (no open transaction), like a web worker.
    reader = sqlite3.connect(path)
    reader.execute("SELECT count(*) FROM reports").fetchone()
    try:
        with connection.cursor() as cursor:
            cursor.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            busy, _log, _checkpointed = cursor.fetchone()
        assert busy == 0, "the worker logs a busy checkpoint and retries next cycle"
        data = file_bytes(path)
        assert MARKER.encode() not in data
        assert EMAIL_MARKER.encode() not in data
    finally:
        reader.close()
