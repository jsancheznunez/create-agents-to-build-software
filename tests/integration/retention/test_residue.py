"""Retention leaves no personal data in the database file bytes (SR-140, ADR-013, R-3)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from django.db import connection

from incident_reporting.config.database import checkpoint_wal
from incident_reporting.reports.domain.enums import ReportStatus
from incident_reporting.retention.models import RetentionTrigger
from incident_reporting.retention.services import run_retention
from tests.factories import NOW, make_report
from tests.integration.retention.conftest import OLD

EMAIL_MARKER = "zxq.retention.reporter.9913@example.org"
LOCATION_MARKER = "ZXQ-RETENTION-LOCATION-MARKER-9913"
DELETED_MARKER = "ZXQ-RETENTION-DELETED-DESCRIPTION-9913"


def file_bytes(path: Path) -> bytes:
    wal = Path(str(path) + "-wal")
    return path.read_bytes() + (wal.read_bytes() if wal.exists() else b"")


@pytest.mark.django_db(transaction=True)
def test_sr140_anonymised_and_deleted_data_is_gone_from_the_file_after_the_checkpoint() -> None:
    make_report(
        status=ReportStatus.APPROVED,
        submitted_at=OLD,
        reporter_email=EMAIL_MARKER,
        location_text=LOCATION_MARKER,
    )
    make_report(
        status=ReportStatus.SUBMITTED,
        submitted_at=OLD,
        description=DELETED_MARKER + " " + DELETED_MARKER,
    )
    path = Path(connection.settings_dict["NAME"])
    written = file_bytes(path)
    assert EMAIL_MARKER.encode() in written  # the markers really were written
    assert DELETED_MARKER.encode() in written

    result = run_retention(now=NOW, trigger=RetentionTrigger.AUTO)
    assert (result.anonymised, result.deleted) == (1, 1)

    # A second, idle reader, like a web worker: it must not block the TRUNCATE checkpoint.
    reader = sqlite3.connect(path)
    reader.execute("SELECT count(*) FROM reports").fetchone()
    try:
        checkpoint = checkpoint_wal()
        assert checkpoint is not None
        assert checkpoint.busy == 0
        data = file_bytes(path)
        assert EMAIL_MARKER.encode() not in data
        assert LOCATION_MARKER.encode() not in data
        assert DELETED_MARKER.encode() not in data
    finally:
        reader.close()
