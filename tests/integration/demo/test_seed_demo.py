"""seed_demo (WP-015, STORY-035): coverage, safety, idempotency and retention survival."""

from __future__ import annotations

import io
import re
from datetime import timedelta
from pathlib import Path

import pytest
from django.conf import settings
from django.core.management import CommandError, call_command
from django.utils import timezone

from incident_reporting import bootstrap
from incident_reporting.catalog.models import Category
from incident_reporting.photos.models import Photo
from incident_reporting.reports.domain.enums import ReportStatus
from incident_reporting.reports.models import Report
from incident_reporting.reports.services.retention import cutoff_for, process_retention_batch
from incident_reporting.staff.models import StaffUser

pytestmark = pytest.mark.django_db

MIN_REPORTS = 40


@pytest.fixture(autouse=True)
def private_dirs(tmp_path: Path, settings: object) -> None:
    """Own media and data directories, with freshly generated demo credentials."""
    data = tmp_path / "data"
    data.mkdir()
    settings.MEDIA_ROOT = tmp_path / "media"  # type: ignore[attr-defined]
    settings.DATA_DIR = data  # type: ignore[attr-defined]
    bootstrap.ensure_demo_credentials(data, {})


def run_seed(*args: str) -> str:
    out = io.StringIO()
    call_command("seed_demo", *args, stdout=out)
    return out.getvalue()


def test_story_035_ac1_coverage_of_categories_and_statuses() -> None:
    run_seed()
    assert Report.objects.count() >= MIN_REPORTS
    used = set(Report.objects.values_list("category__code", flat=True))
    assert used == set(Category.objects.values_list("code", flat=True))
    assert len(used) == 12
    counts = {s: Report.objects.filter(status=s).count() for s in ReportStatus}
    assert counts[ReportStatus.SUBMITTED] >= 5
    assert counts[ReportStatus.REJECTED] >= 2
    for status in (ReportStatus.APPROVED, ReportStatus.IN_PROGRESS, ReportStatus.RESOLVED):
        assert counts[status] >= 1
    assert counts[ReportStatus.CLOSED] >= 1
    assert Photo.objects.exists()


def test_story_035_ac2_staff_accounts_use_generated_passwords_and_are_never_printed() -> None:
    output = run_seed()
    credentials = bootstrap.read_demo_credentials(Path(settings.DATA_DIR))
    assert {c.role for c in credentials} == {"ADMIN", "MODERATOR"}
    assert StaffUser.objects.count() == len(credentials) == 3
    for credential in credentials:
        user = StaffUser.objects.get(email__iexact=credential.email)
        assert user.check_password(credential.password)
        assert credential.email.endswith("@example.org")
        assert credential.password not in output


def test_story_035_ac3_no_real_looking_contact_details() -> None:
    run_seed()
    text = " ".join(Report.objects.values_list("description", flat=True))
    assert not re.search(r"\d{3}[-. ]\d{3,4}[-. ]?\d{4}", text)
    assert "@" not in text
    emails = Report.objects.exclude(reporter_email__isnull=True)
    for email in emails.values_list("reporter_email", flat=True):
        assert email.endswith("@example.org")


def test_seed_is_idempotent_and_if_empty_is_a_noop() -> None:
    run_seed()
    first = Report.objects.count()
    accounts = StaffUser.objects.count()
    run_seed()
    run_seed("--if-empty")
    assert Report.objects.count() == first
    assert StaffUser.objects.count() == accounts


def test_old_reports_survive_the_startup_retention_run() -> None:
    now = timezone.now()
    run_seed()
    cutoff = cutoff_for(now, 12)
    old = Report.objects.filter(
        submitted_at__gte=cutoff, submitted_at__lt=cutoff + timedelta(days=11)
    )
    assert old.count() >= 2
    before = Report.objects.count()
    assert process_retention_batch(cutoff, now=now)[:2] == (0, 0)
    assert Report.objects.count() == before


def test_include_expired_adds_reports_that_retention_then_handles() -> None:
    now = timezone.now()
    run_seed("--include-expired")
    cutoff = cutoff_for(now, 12)
    assert Report.objects.filter(submitted_at__lt=cutoff).exists()
    anonymised, deleted, _ = process_retention_batch(cutoff, now=now)
    assert anonymised + deleted >= 1


def test_perf_adds_published_reports() -> None:
    run_seed()
    base = Report.objects.count()
    run_seed("--perf", "25")
    assert Report.objects.count() == base + 25


def test_refuses_without_demo_mode(settings: object) -> None:
    settings.DEMO_MODE = False  # type: ignore[attr-defined]
    with pytest.raises(CommandError, match="DEMO_MODE"):
        run_seed()
    assert not Report.objects.exists()


def test_missing_credentials_gives_a_clear_error() -> None:
    (Path(settings.DATA_DIR) / bootstrap.CREDENTIALS_FILE_NAME).unlink()
    with pytest.raises(CommandError, match="bootstrap"):
        run_seed()
