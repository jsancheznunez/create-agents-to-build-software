"""The housekeeping cycle and ``run_worker`` (ADR-013, REQ-122, SR-081, SR-140, SR-141)."""

from __future__ import annotations

import logging
import os
import threading
import time
from datetime import timedelta
from io import StringIO
from pathlib import Path

import pytest
from django.contrib.sessions.models import Session
from django.core.management import call_command
from django.test import RequestFactory

from incident_reporting.config.database import WalCheckpoint
from incident_reporting.core import throttle
from incident_reporting.photos import storage
from incident_reporting.reports.domain.enums import ReportStatus
from incident_reporting.reports.models import Report
from incident_reporting.retention import housekeeping as tasks
from incident_reporting.retention import services
from incident_reporting.retention.management.commands import run_worker
from incident_reporting.retention.management.commands.run_worker import (
    HEARTBEAT_SECONDS,
    heartbeat_path,
)
from tests.factories import NOW, make_report
from tests.integration.retention.conftest import OLD

pytestmark = pytest.mark.django_db


def test_the_cycle_runs_retention_and_every_expiry_task() -> None:
    make_report(status=ReportStatus.SUBMITTED, submitted_at=OLD)
    counts = services.housekeeping(now=NOW)
    assert counts["retention_deleted"] == 1
    assert counts["failed"] == 0
    assert {name for name, _ in tasks.TASKS} <= set(counts)


def test_one_failing_task_does_not_stop_the_others(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    ran: list[str] = []

    def failing(now: object) -> int:
        raise RuntimeError("boom")

    def working(now: object) -> int:
        ran.append("working")
        return 7

    monkeypatch.setattr(tasks, "TASKS", (("first", failing), ("second", working)))
    with caplog.at_level(logging.ERROR):
        counts = services.housekeeping(now=NOW)
    assert ran == ["working"]
    assert counts["second"] == 7
    assert counts["failed"] == 1
    assert "first" not in counts
    assert any(r.getMessage() == "housekeeping_task_failed" for r in caplog.records)


def test_a_failing_retention_run_does_not_stop_the_other_tasks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def boom(**kwargs: object) -> None:
        raise RuntimeError("boom")

    monkeypatch.setattr(services, "run_retention", boom)
    counts = services.housekeeping(now=NOW)
    assert counts["failed"] == 1
    assert "throttle_purged" in counts


def test_a_stop_request_skips_the_remaining_tasks() -> None:
    counts = services.housekeeping(now=NOW, should_stop=lambda: True)
    assert counts == {"failed": 0}


def test_sr081_old_throttle_counters_are_purged_and_recent_ones_kept() -> None:
    request = RequestFactory().get("/", REMOTE_ADDR="10.1.2.3")
    throttle.hit(throttle.ThrottleScope.LOOKUP, request, now=NOW - timedelta(hours=30))
    throttle.hit(throttle.ThrottleScope.LOOKUP, request, now=NOW - timedelta(hours=1))
    assert tasks.purge_throttle_counters(NOW) == 1


def test_expired_sessions_are_cleared() -> None:
    Session.objects.create(session_key="old", session_data="x", expire_date=NOW - timedelta(days=1))
    Session.objects.create(session_key="new", session_data="x", expire_date=NOW + timedelta(days=1))
    assert tasks.clear_expired_sessions(NOW) == 1
    assert list(Session.objects.values_list("session_key", flat=True)) == ["new"]


def test_submission_token_hashes_older_than_24_hours_are_cleared() -> None:
    old = make_report(created_at=NOW - timedelta(hours=25), submission_token_hash="a" * 64)
    recent = make_report(created_at=NOW - timedelta(hours=23), submission_token_hash="b" * 64)
    assert tasks.clear_submission_tokens(NOW) == 1
    old.refresh_from_db()
    recent.refresh_from_db()
    assert old.submission_token_hash is None
    assert recent.submission_token_hash == "b" * 64


def test_staged_photos_older_than_24_hours_are_purged(media_dir: Path) -> None:
    token = storage.new_token()
    storage.write_staged(token, b"full", b"thumb")
    full, thumb = storage.staged_paths(token)
    old = (NOW - timedelta(hours=30)).timestamp()
    os.utime(full, (old, old))
    os.utime(thumb, (old, old))
    assert tasks.purge_staged_photos(NOW) == 1
    assert not full.exists()


def test_orphan_files_without_a_photo_row_are_swept(media_dir: Path) -> None:
    key = "photos/ab/" + "ab" * 16 + ".jpg"
    path = storage.path_for_key(key)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"orphan")
    old = (NOW - timedelta(hours=2)).timestamp()
    os.utime(path, (old, old))
    assert tasks.sweep_orphan_photos(NOW) == 1
    assert not path.exists()


def test_a_busy_checkpoint_is_logged_as_a_warning_and_counted(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setattr(tasks, "checkpoint_wal", lambda: WalCheckpoint(1, 10, 4))
    with caplog.at_level(logging.INFO):
        assert tasks.checkpoint(NOW) == 1
    record = next(r for r in caplog.records if r.getMessage() == "wal_checkpoint")
    assert record.levelno == logging.WARNING
    assert record.busy == 1  # type: ignore[attr-defined]


def test_a_clean_checkpoint_is_logged_as_info(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setattr(tasks, "checkpoint_wal", lambda: WalCheckpoint(0, 0, 0))
    with caplog.at_level(logging.INFO):
        assert tasks.checkpoint(NOW) == 0
    record = next(r for r in caplog.records if r.getMessage() == "wal_checkpoint")
    assert record.levelno == logging.INFO


def test_the_real_checkpoint_runs_on_this_database() -> None:
    assert tasks.checkpoint(NOW) in {0, 1}


def test_run_worker_once_runs_a_cycle_and_touches_the_heartbeat() -> None:
    ancient = NOW - timedelta(days=3650)  # old whatever the clock of the machine says
    make_report(status=ReportStatus.SUBMITTED, submitted_at=ancient)
    path = heartbeat_path()
    path.touch()
    stale = time.time() - 3600
    os.utime(path, (stale, stale))
    call_command("run_worker", "--once", stdout=StringIO())
    assert path.stat().st_mtime > stale + 1800  # the heartbeat advanced
    assert not Report.objects.filter(submitted_at=ancient).exists()  # the cycle ran retention


def test_run_worker_survives_a_failed_cycle(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def boom(**kwargs: object) -> dict[str, int]:
        raise RuntimeError("boom")

    monkeypatch.setattr(run_worker, "housekeeping", boom)
    path = heartbeat_path()
    stale = time.time() - 3600
    path.touch()
    os.utime(path, (stale, stale))
    call_command("run_worker", "--once", stdout=StringIO())
    assert path.stat().st_mtime > stale + 1800


def test_the_heartbeat_interval_is_a_minute() -> None:
    assert HEARTBEAT_SECONDS == 60


def test_sleep_with_heartbeat_touches_the_file_each_step(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(run_worker, "HEARTBEAT_SECONDS", 0.01)
    path = tmp_path / "beat"
    run_worker.sleep_with_heartbeat(threading.Event(), 0.05, path)
    assert path.exists()


def test_a_set_stop_event_ends_the_sleep_at_once(tmp_path: Path) -> None:
    stop = threading.Event()
    stop.set()
    started = time.monotonic()
    run_worker.sleep_with_heartbeat(stop, 3600, tmp_path / "beat")
    assert time.monotonic() - started < 1
