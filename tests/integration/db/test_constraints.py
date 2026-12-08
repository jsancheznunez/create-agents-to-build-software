"""Every CHECK, UNIQUE and FK rule of the data model, proven against the real database (WP-002).

The database enforces the rules, so a service bug cannot store an impossible row (data-model 0).
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import pytest
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError

from incident_reporting.catalog.models import (
    AppSettings,
    Category,
    CategoryTranslation,
    SiteTextEntry,
)
from incident_reporting.core.models import ThrottleCounter
from incident_reporting.photos.models import Photo
from incident_reporting.reports.domain.enums import (
    ActorType,
    ClosureReason,
    RejectionReason,
    ReportEventType,
    ReportStatus,
)
from incident_reporting.reports.models import Report, ReportEvent, ReportInternalNote
from incident_reporting.retention.models import RetentionRun
from tests.factories import (
    NOW,
    make_category,
    make_event,
    make_photo,
    make_report,
    make_staff,
)

pytestmark = pytest.mark.django_db

HASH = "a" * 64


def refused(create: Any, **fields: Any) -> None:
    """The database refuses the row (inside a savepoint so the test can go on)."""
    with pytest.raises(IntegrityError), transaction.atomic():
        create(**fields)


# ---- reports: lengths -----------------------------------------------------------------------


@pytest.mark.parametrize("field", ["reference", "public_id"])
@pytest.mark.parametrize("delta", [-1, 1])
def test_reference_and_public_id_have_an_exact_length(field: str, delta: int) -> None:
    good = make_report()
    size = len(getattr(good, field)) + delta
    refused(make_report, **{field: "A" * size})


@pytest.mark.parametrize(
    ("description", "ok"),
    [("x" * 9, False), ("x" * 10, True), ("x" * 2000, True), ("x" * 2001, False), ("", False)],
)
def test_description_length_is_10_to_2000(description: str, ok: bool) -> None:
    if ok:
        assert make_report(description=description).pk
    else:
        refused(make_report, description=description)


@pytest.mark.parametrize(
    ("text", "ok"),
    [("x" * 4, False), ("x" * 5, True), ("x" * 300, True), ("x" * 301, False), ("", False)],
)
def test_location_text_is_null_or_5_to_300(text: str, ok: bool) -> None:
    if ok:
        assert make_report(location_text=text).pk
    else:
        refused(make_report, location_text=text)


def test_email_and_language_lengths() -> None:
    refused(make_report, reporter_email="")
    refused(make_report, reporter_email="a@")
    refused(make_report, language="e")
    refused(make_report, language="x" * 9)
    assert make_report(reporter_email="a@b").pk


def test_token_hash_must_be_exactly_64_characters_and_unique() -> None:
    refused(make_report, submission_token_hash="a" * 63)
    make_report(submission_token_hash=HASH)
    refused(make_report, submission_token_hash=HASH)
    make_report(submission_token_hash=None)
    make_report(submission_token_hash=None)  # NULLs do not collide


def test_reference_is_unique() -> None:
    first = make_report()
    refused(make_report, reference=first.reference)
    refused(make_report, public_id=first.public_id)


def test_unknown_status_code_is_refused() -> None:
    refused(make_report, status="BOGUS")


# ---- reports: coordinates (C1, C9) -----------------------------------------------------------


def test_coordinates_come_in_pairs() -> None:
    refused(make_report, lat=None)  # lng stays set
    refused(make_report, lng=None)
    refused(make_report, public_lat=None)
    refused(make_report, public_lng=None)


@pytest.mark.parametrize(
    "fields",
    [
        {"lat": 90.5},
        {"lat": -90.5},
        {"lng": 180.5},
        {"lng": -180.5},
        {"public_lat": 91},
        {"public_lng": -181},
    ],
)
def test_coordinates_are_in_global_ranges(fields: dict[str, Any]) -> None:
    refused(make_report, **fields)


def test_a_report_needs_a_location_until_it_is_anonymised() -> None:
    nothing = {"lat": None, "lng": None, "public_lat": None, "public_lng": None}
    refused(make_report, location_text=None, **nothing)
    anonymised = make_report(location_text=None, anonymised_at=NOW, **nothing)
    assert anonymised.pk


def test_a_published_report_needs_a_public_point_and_a_published_date() -> None:
    refused(
        make_report,
        status=ReportStatus.APPROVED,
        public_lat=None,
        public_lng=None,
        lat=None,
        lng=None,
    )
    refused(make_report, status=ReportStatus.APPROVED, published_at=None)
    assert make_report(status=ReportStatus.APPROVED).pk
    # a SUBMITTED report needs neither
    assert make_report(status=ReportStatus.SUBMITTED, public_lat=None, public_lng=None).pk


# ---- reports: status-dependent reasons (C4 to C7) --------------------------------------------


def test_rejected_if_and_only_if_a_rejection_reason() -> None:
    refused(make_report, status=ReportStatus.REJECTED, rejection_reason=None)
    refused(make_report, status=ReportStatus.SUBMITTED, rejection_reason=RejectionReason.SPAM)
    refused(make_report, status=ReportStatus.REJECTED, rejection_reason="BOGUS")


def test_closed_if_and_only_if_a_closure_reason() -> None:
    refused(make_report, status=ReportStatus.CLOSED, closure_reason=None)
    refused(make_report, status=ReportStatus.RESOLVED, closure_reason=ClosureReason.NOT_VERIFIED)


def test_a_duplicate_link_needs_a_duplicate_reason() -> None:
    original = make_report(status=ReportStatus.APPROVED)
    refused(make_report, duplicate_of=original)  # SUBMITTED, no reason
    refused(
        make_report,
        status=ReportStatus.REJECTED,
        rejection_reason=RejectionReason.SPAM,
        duplicate_of=original,
    )
    rejected = make_report(
        status=ReportStatus.REJECTED,
        rejection_reason=RejectionReason.DUPLICATE,
        duplicate_of=original,
    )
    closed = make_report(
        status=ReportStatus.CLOSED,
        closure_reason=ClosureReason.DUPLICATE,
        duplicate_of=original,
    )
    assert rejected.duplicate_of_id == closed.duplicate_of_id == original.pk


def test_a_duplicate_reason_without_a_link_is_allowed() -> None:
    # Retention may null the link through SET NULL, so there is no "DUPLICATE implies link" CHECK.
    assert make_report(status=ReportStatus.REJECTED, rejection_reason=RejectionReason.DUPLICATE).pk


def test_a_report_is_never_a_duplicate_of_itself() -> None:
    report = make_report(status=ReportStatus.REJECTED, rejection_reason=RejectionReason.DUPLICATE)
    with pytest.raises(IntegrityError), transaction.atomic():
        Report.objects.filter(pk=report.pk).update(duplicate_of=report.pk)


# ---- reports: anonymised means no personal data (C8) ----------------------------------------


@pytest.mark.parametrize(
    "residue",
    [
        {"reporter_email": "a@b.org"},
        {"location_text": "Still here"},
        {"lat": 25.7, "lng": -80.2},
    ],
)
def test_an_anonymised_report_has_no_personal_data(residue: dict[str, Any]) -> None:
    base: dict[str, Any] = {
        "anonymised_at": NOW,
        "lat": None,
        "lng": None,
        "reporter_email": None,
        "location_text": None,
    }
    base.update(residue)
    refused(make_report, **base)


def test_a_clean_anonymised_report_is_accepted() -> None:
    report = make_report(
        status=ReportStatus.APPROVED,
        anonymised_at=NOW,
        lat=None,
        lng=None,
        reporter_email=None,
        location_text=None,
    )
    assert report.anonymised_at is not None


# ---- report events and notes ----------------------------------------------------------------


def test_event_actor_rules_and_status_target() -> None:
    report = make_report()
    refused(make_event, report=report, actor_type=ActorType.STAFF, actor=None)
    refused(make_event, report=report, actor_type=ActorType.SYSTEM, actor=make_staff())
    refused(make_event, report=report, event_type=ReportEventType.STATUS_CHANGED, to_status=None)
    refused(make_event, report=report, public_note="")
    refused(make_event, report=report, public_note="x" * 501)
    refused(make_event, report=report, event_type="BOGUS")
    assert make_event(report, public_note="x" * 500).pk


def test_internal_note_length() -> None:
    report = make_report()
    staff = make_staff()
    refused(ReportInternalNote.objects.create, report=report, author=staff, body="")
    refused(ReportInternalNote.objects.create, report=report, author=staff, body="x" * 2001)
    assert ReportInternalNote.objects.create(report=report, author=staff, body="ok").pk


# ---- photos ---------------------------------------------------------------------------------


def test_photo_rules() -> None:
    report = make_report()
    make_photo(report, 1)
    refused(make_photo, report=report, position=1)  # one photo per position
    refused(make_photo, report=report, position=0)
    refused(make_photo, report=report, position=4)
    refused(make_photo, report=report, position=2, width=0)
    refused(make_photo, report=report, position=2, byte_size=0)
    refused(make_photo, report=report, position=2, public_id="short")
    refused(make_photo, report=report, position=2, storage_key="k" * 65)
    refused(make_photo, report=report, position=2, decision="BOGUS")
    assert make_photo(report, 3).pk


# ---- catalog --------------------------------------------------------------------------------


def test_only_one_fallback_category() -> None:
    assert Category.objects.filter(is_fallback=True).count() == 1
    refused(Category.objects.create, code="other_two", is_fallback=True)
    assert Category.objects.create(code="plain_one", is_fallback=False).pk
    assert Category.objects.create(code="plain_two", is_fallback=False).pk


def test_category_code_and_translation_rules() -> None:
    refused(Category.objects.create, code="x")
    refused(Category.objects.create, code="x" * 41)
    category = make_category()
    refused(CategoryTranslation.objects.create, category=category, lang="en", name="Again")
    refused(CategoryTranslation.objects.create, category=category, lang="fr", name="")
    refused(CategoryTranslation.objects.create, category=category, lang="fr", name="x" * 81)
    refused(
        CategoryTranslation.objects.create, category=category, lang="fr", name="Ok", description=""
    )
    refused(
        CategoryTranslation.objects.create,
        category=category,
        lang="fr",
        name="Ok",
        emergency_hint="x" * 251,
    )
    assert CategoryTranslation.objects.create(category=category, lang="fr", name="Ok").pk


def test_site_text_rules() -> None:
    refused(SiteTextEntry.objects.create, key="not_a_key", lang="en", value="x")
    refused(SiteTextEntry.objects.create, key="hours_311", lang="en", value="again")  # unique
    refused(SiteTextEntry.objects.create, key="hours_311", lang="ht", value="")
    refused(SiteTextEntry.objects.create, key="hours_311", lang="ht", value="x" * 1001)
    assert SiteTextEntry.objects.create(key="hours_311", lang="ht", value="ok").pk


def test_app_settings_is_a_singleton_with_1_to_12_months() -> None:
    refused(AppSettings.objects.create, id=2, retention_months=6)
    settings_row = AppSettings.objects.get(id=1)
    for months in (0, 13):
        with pytest.raises(IntegrityError), transaction.atomic():
            AppSettings.objects.filter(pk=1).update(retention_months=months)
    AppSettings.objects.filter(pk=1).update(retention_months=1)
    settings_row.refresh_from_db()
    assert settings_row.retention_months == 1


# ---- throttle and retention -----------------------------------------------------------------


def test_throttle_counter_rules() -> None:
    create = ThrottleCounter.objects.create
    refused(create, scope="SUBMIT", key_hash="a" * 63, window_start=NOW, count=1)
    refused(create, scope="BOGUS", key_hash=HASH, window_start=NOW, count=1)
    assert create(scope="SUBMIT", key_hash=HASH, window_start=NOW, count=1).pk
    refused(create, scope="SUBMIT", key_hash=HASH, window_start=NOW, count=2)
    assert create(scope="LOOKUP", key_hash=HASH, window_start=NOW, count=1).pk


def _run(**fields: Any) -> RetentionRun:
    values: dict[str, Any] = {
        "trigger_kind": "AUTO",
        "status": "OK",
        "retention_months": 12,
        "cutoff": NOW,
        "started_at": NOW,
        "finished_at": NOW + timedelta(seconds=1),
    }
    values.update(fields)
    return RetentionRun.objects.create(**values)


def test_only_one_retention_run_can_be_running() -> None:
    assert _run(status="RUNNING", finished_at=None).pk
    refused(_run, status="RUNNING", finished_at=None)
    assert _run().pk  # finished runs are not limited
    assert _run().pk


def test_a_retention_run_is_running_if_and_only_if_unfinished() -> None:
    refused(_run, status="RUNNING", finished_at=NOW)
    refused(_run, status="OK", finished_at=None)
    refused(_run, retention_months=13)
    refused(_run, trigger_kind="BOGUS")


# ---- foreign keys: ON DELETE ----------------------------------------------------------------


def test_deleting_a_category_with_reports_is_protected() -> None:
    category = make_category()
    make_report(category=category)
    with pytest.raises(ProtectedError):
        category.delete()


def test_deleting_a_report_removes_its_events_photos_and_notes() -> None:
    report = make_report()
    make_event(report)
    make_photo(report, 1)
    ReportInternalNote.objects.create(report=report, author=make_staff(), body="note")
    report.delete()
    assert not ReportEvent.objects.exists()
    assert not Photo.objects.exists()
    assert not ReportInternalNote.objects.exists()


def test_deleting_the_original_keeps_the_duplicate_and_clears_the_link() -> None:
    original = make_report(status=ReportStatus.APPROVED)
    duplicate = make_report(
        status=ReportStatus.REJECTED,
        rejection_reason=RejectionReason.DUPLICATE,
        duplicate_of=original,
    )
    original.delete()
    duplicate.refresh_from_db()
    assert duplicate.duplicate_of_id is None


def test_staff_who_acted_cannot_be_deleted() -> None:
    staff = make_staff()
    report = make_report()
    make_event(report, actor_type=ActorType.STAFF, actor=staff)
    with pytest.raises(ProtectedError):
        staff.delete()
