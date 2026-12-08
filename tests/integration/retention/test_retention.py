"""Retention: anonymise published reports, delete the rest (STORY-034 AC1-AC6, ADR-013)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import timedelta
from pathlib import Path

import pytest
from django.core.management import call_command

from incident_reporting.catalog.models import AppSettings
from incident_reporting.photos.models import Photo
from incident_reporting.reports.domain.enums import ReportEventType, ReportStatus
from incident_reporting.reports.models import Report, ReportEvent, ReportInternalNote
from incident_reporting.reports.selectors import public
from incident_reporting.reports.services import retention as report_retention
from incident_reporting.retention.models import (
    RetentionRun,
    RetentionRunStatus,
    RetentionTrigger,
)
from incident_reporting.retention.services import preview, run_retention
from tests.factories import NOW, make_event, make_report, make_staff
from tests.integration.retention.conftest import CUTOFF, MONTHS, OLD, YOUNG

pytestmark = pytest.mark.django_db

CaptureCallbacks = Callable[..., object]
StorePhoto = Callable[..., tuple[Photo, list[Path]]]


def run(commit: CaptureCallbacks) -> tuple[int, int, bool]:
    with commit(execute=True):  # photo files are removed on commit
        result = run_retention(now=NOW, trigger=RetentionTrigger.AUTO)
    return result.anonymised, result.deleted, result.skipped


def test_story_034_ac1_a_published_report_is_anonymised_and_keeps_its_public_record(
    django_capture_on_commit_callbacks: CaptureCallbacks, store_photo: StorePhoto
) -> None:
    staff = make_staff()
    report = make_report(
        status=ReportStatus.APPROVED,
        submitted_at=OLD,
        reporter_email="person@example.org",
        location_text="12 Secret Street",
    )
    make_event(report, event_type=ReportEventType.SUBMITTED)
    make_event(
        report,
        event_type=ReportEventType.STATUS_CHANGED,
        to_status=ReportStatus.APPROVED,
        public_note="Published",
    )
    ReportInternalNote.objects.create(report=report, author=staff, body="private context")
    photo, files = store_photo(report)

    anonymised, deleted, skipped = run(django_capture_on_commit_callbacks)

    assert (anonymised, deleted, skipped) == (1, 0, False)
    report.refresh_from_db()
    assert report.reporter_email is None
    assert report.lat is None
    assert report.lng is None
    assert report.location_text is None  # R-1: it can be an exact street address
    assert report.anonymised_at == NOW
    assert (str(report.public_lat), str(report.public_lng)) == ("25.762", "-80.192")
    assert report.status == ReportStatus.APPROVED
    assert report.description.startswith("Factory report")
    assert not Photo.objects.filter(pk=photo.pk).exists()
    assert not any(path.exists() for path in files)
    assert not ReportInternalNote.objects.filter(report=report).exists()
    kinds = list(ReportEvent.objects.filter(report=report).values_list("event_type", flat=True))
    assert kinds.count(ReportEventType.ANONYMISED_BY_RETENTION) == 1
    assert ReportEventType.SUBMITTED in kinds  # the history stays
    assert ReportEventType.STATUS_CHANGED in kinds


def test_story_034_ac1_the_anonymised_report_page_data_has_no_location_text_or_photos(
    django_capture_on_commit_callbacks: CaptureCallbacks, store_photo: StorePhoto
) -> None:
    report = make_report(status=ReportStatus.APPROVED, submitted_at=OLD)
    store_photo(report)
    run(django_capture_on_commit_callbacks)
    page = public.get_published(report.public_id, "en")
    assert page is not None
    assert page.anonymised is True
    assert page.location_text is None


def test_story_034_ac2_old_submitted_and_rejected_reports_are_deleted_with_history_and_files(
    django_capture_on_commit_callbacks: CaptureCallbacks, store_photo: StorePhoto
) -> None:
    submitted = make_report(status=ReportStatus.SUBMITTED, submitted_at=OLD)
    rejected = make_report(status=ReportStatus.REJECTED, submitted_at=OLD)
    make_event(submitted)
    make_event(rejected)
    _, files = store_photo(submitted)

    anonymised, deleted, _ = run(django_capture_on_commit_callbacks)

    assert (anonymised, deleted) == (0, 2)
    assert not Report.objects.filter(pk__in=[submitted.pk, rejected.pk]).exists()
    assert not ReportEvent.objects.filter(report_id__in=[submitted.pk, rejected.pk]).exists()
    assert not Photo.objects.filter(report_id=submitted.pk).exists()
    assert not any(path.exists() for path in files)


def test_story_034_ac3_a_report_one_day_younger_than_the_cutoff_is_untouched(
    django_capture_on_commit_callbacks: CaptureCallbacks,
) -> None:
    young_published = make_report(
        status=ReportStatus.APPROVED, submitted_at=YOUNG, reporter_email="keep@example.org"
    )
    young_submitted = make_report(status=ReportStatus.SUBMITTED, submitted_at=YOUNG)
    exactly_at_cutoff = make_report(status=ReportStatus.SUBMITTED, submitted_at=CUTOFF)

    assert run(django_capture_on_commit_callbacks) == (0, 0, False)

    young_published.refresh_from_db()
    assert young_published.reporter_email == "keep@example.org"
    assert young_published.anonymised_at is None
    assert Report.objects.filter(pk__in=[young_submitted.pk, exactly_at_cutoff.pk]).count() == 2


def test_story_034_ac5_a_second_run_changes_nothing(
    django_capture_on_commit_callbacks: CaptureCallbacks,
) -> None:
    make_report(status=ReportStatus.APPROVED, submitted_at=OLD)
    make_report(status=ReportStatus.SUBMITTED, submitted_at=OLD)
    assert run(django_capture_on_commit_callbacks) == (1, 1, False)
    events_after_first = ReportEvent.objects.count()

    assert run(django_capture_on_commit_callbacks) == (0, 0, False)

    assert ReportEvent.objects.count() == events_after_first  # no second event
    assert Report.objects.count() == 1


def test_story_034_ac6_a_duplicate_of_an_anonymised_original_still_links(
    django_capture_on_commit_callbacks: CaptureCallbacks,
) -> None:
    original = make_report(status=ReportStatus.APPROVED, submitted_at=OLD)
    duplicate = make_report(
        status=ReportStatus.CLOSED,
        closure_reason="DUPLICATE",
        duplicate_of=original,
        submitted_at=YOUNG,
    )
    run(django_capture_on_commit_callbacks)
    page = public.get_published(duplicate.public_id, "en")
    assert page is not None
    assert page.duplicate_of is not None
    assert page.duplicate_of.public_id == original.public_id


def test_a_published_report_is_never_deleted_whatever_its_age(
    django_capture_on_commit_callbacks: CaptureCallbacks,
) -> None:
    for status in (ReportStatus.APPROVED, ReportStatus.IN_PROGRESS, ReportStatus.RESOLVED):
        make_report(status=status, submitted_at=OLD)
    assert run(django_capture_on_commit_callbacks) == (3, 0, False)
    assert Report.objects.count() == 3


def test_batches_repeat_until_nothing_is_left(
    django_capture_on_commit_callbacks: CaptureCallbacks, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(report_retention, "BATCH_LIMIT", 2)
    for _ in range(5):
        make_report(status=ReportStatus.SUBMITTED, submitted_at=OLD)
    for _ in range(3):
        make_report(status=ReportStatus.APPROVED, submitted_at=OLD)
    assert run(django_capture_on_commit_callbacks) == (3, 5, False)


def test_a_batch_only_deletes_unpublished_reports_and_only_anonymises_once() -> None:
    published = make_report(status=ReportStatus.APPROVED, submitted_at=OLD)
    submitted = make_report(status=ReportStatus.SUBMITTED, submitted_at=OLD)
    assert report_retention.process_retention_batch(CUTOFF, now=NOW) == (
        1,
        1,
        [submitted.pk, published.pk],
    )
    # The published report is still there, already anonymised: the predicate skips it now.
    assert report_retention.process_retention_batch(CUTOFF, now=NOW) == (0, 0, [])
    assert Report.objects.filter(pk=published.pk).exists()


def test_the_events_of_an_anonymised_report_hold_no_personal_data(
    django_capture_on_commit_callbacks: CaptureCallbacks,
) -> None:
    report = make_report(
        status=ReportStatus.APPROVED, submitted_at=OLD, reporter_email="person@example.org"
    )
    run(django_capture_on_commit_callbacks)
    event = ReportEvent.objects.get(
        report=report, event_type=ReportEventType.ANONYMISED_BY_RETENTION
    )
    assert event.actor_type == "SYSTEM"
    assert event.actor_id is None
    assert event.details is None
    assert event.public_note is None
    assert event.reason_code is None


def test_a_run_is_recorded_with_its_counts_cutoff_and_period(
    django_capture_on_commit_callbacks: CaptureCallbacks,
) -> None:
    make_report(status=ReportStatus.APPROVED, submitted_at=OLD)
    make_report(status=ReportStatus.REJECTED, submitted_at=OLD)
    with django_capture_on_commit_callbacks(execute=True):
        result = run_retention(now=NOW, trigger=RetentionTrigger.AUTO)
    record = RetentionRun.objects.get(pk=result.run_id)
    assert record.status == RetentionRunStatus.OK
    assert (record.anonymised_count, record.deleted_count) == (1, 1)
    assert record.retention_months == MONTHS
    assert record.cutoff == CUTOFF
    assert record.finished_at is not None
    assert record.trigger_kind == RetentionTrigger.AUTO


def test_the_saved_retention_period_changes_the_cutoff() -> None:
    admin = make_staff(role="ADMIN")
    AppSettings.objects.update_or_create(
        id=1, defaults={"retention_months": 6, "updated_by": admin}
    )
    sixth_month_old = make_report(
        status=ReportStatus.SUBMITTED, submitted_at=NOW - timedelta(days=200)
    )
    result = run_retention(now=NOW, trigger=RetentionTrigger.AUTO)
    assert result.deleted == 1
    assert not Report.objects.filter(pk=sixth_month_old.pk).exists()
    assert RetentionRun.objects.get(pk=result.run_id).retention_months == 6


def test_story_034_ac4_preview_counts_what_a_run_would_do_without_changing_anything() -> None:
    make_report(status=ReportStatus.APPROVED, submitted_at=OLD)
    make_report(status=ReportStatus.IN_PROGRESS, submitted_at=OLD)
    make_report(status=ReportStatus.REJECTED, submitted_at=OLD)
    make_report(status=ReportStatus.SUBMITTED, submitted_at=YOUNG)
    assert preview(MONTHS, now=NOW) == (2, 1)
    assert preview(1, now=NOW) == (2, 2)  # a shorter period would catch the younger one too
    assert Report.objects.filter(anonymised_at__isnull=False).count() == 0
    assert report_retention.count_candidates(CUTOFF) == (2, 1)


def test_an_overlapping_run_is_skipped(
    django_capture_on_commit_callbacks: CaptureCallbacks,
) -> None:
    report = make_report(status=ReportStatus.SUBMITTED, submitted_at=OLD)
    RetentionRun.objects.create(
        trigger_kind=RetentionTrigger.MANUAL,
        started_at=NOW - timedelta(minutes=5),
        status=RetentionRunStatus.RUNNING,
        retention_months=MONTHS,
        cutoff=CUTOFF,
    )
    anonymised, deleted, skipped = run(django_capture_on_commit_callbacks)
    assert (anonymised, deleted, skipped) == (0, 0, True)
    assert Report.objects.filter(pk=report.pk).exists()
    assert RetentionRun.objects.filter(status=RetentionRunStatus.RUNNING).count() == 1


def test_a_stale_running_row_older_than_one_hour_does_not_block(
    django_capture_on_commit_callbacks: CaptureCallbacks,
) -> None:
    make_report(status=ReportStatus.SUBMITTED, submitted_at=OLD)
    stale = RetentionRun.objects.create(
        trigger_kind=RetentionTrigger.MANUAL,
        started_at=NOW - timedelta(hours=1, minutes=1),
        status=RetentionRunStatus.RUNNING,
        retention_months=MONTHS,
        cutoff=CUTOFF,
    )
    assert run(django_capture_on_commit_callbacks) == (0, 1, False)
    stale.refresh_from_db()
    assert stale.status == RetentionRunStatus.FAILED
    assert stale.finished_at is not None


def test_a_failing_batch_marks_the_run_failed_and_raises(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def boom(*args: object, **kwargs: object) -> tuple[int, int, list[int]]:
        raise RuntimeError("disk full")

    monkeypatch.setattr(report_retention, "process_retention_batch", boom)
    with pytest.raises(RuntimeError):
        run_retention(now=NOW, trigger=RetentionTrigger.AUTO)
    record = RetentionRun.objects.get()
    assert record.status == RetentionRunStatus.FAILED
    # A failed run does not block the next one.
    monkeypatch.undo()
    assert run_retention(now=NOW, trigger=RetentionTrigger.AUTO).skipped is False


def test_the_run_retention_command_prints_a_one_line_json_summary(
    capsys: pytest.CaptureFixture[str],
) -> None:
    make_report(status=ReportStatus.SUBMITTED, submitted_at=OLD)
    call_command("run_retention", now=NOW.isoformat())
    out = capsys.readouterr().out.strip()
    assert out.count("\n") == 0
    assert '"deleted": 1' in out
    assert '"skipped": false' in out
    record = RetentionRun.objects.get()
    assert record.trigger_kind == RetentionTrigger.AUTO
