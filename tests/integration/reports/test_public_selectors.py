"""Public selectors: lists, map points, the report page and the lookup states (WP-003).

Covers STORY-014/016 (browse and report page), STORY-012 AC2-AC6 (lookup states), STORY-016
AC3/AC7 (labels, official-channel closure) and REQ-121 (the selectors are the privacy firewall).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from incident_reporting.catalog.models import Category
from incident_reporting.reports.domain.enums import (
    ActorType,
    ClosureReason,
    RejectionReason,
    ReportEventType,
    ReportStatus,
)
from incident_reporting.reports.selectors import public
from incident_reporting.reports.selectors.public import excerpt
from tests.factories import (
    NOW,
    ensure_reference_data,
    make_category,
    make_event,
    make_report,
    make_staff,
)

pytestmark = pytest.mark.django_db
S = ReportStatus


@pytest.fixture(autouse=True)
def reference_data() -> None:
    ensure_reference_data()


def at(days: int) -> datetime:
    return NOW + timedelta(days=days)


# ---- excerpt --------------------------------------------------------------------------------


def test_excerpt_keeps_short_text_and_cuts_long_text_on_a_word_boundary() -> None:
    assert excerpt("A short text") == "A short text"
    text = "word " * 60
    cut = excerpt(text)
    assert len(cut) <= 141
    assert cut.endswith("…")
    assert cut.removesuffix("…").endswith("word")
    assert excerpt("x" * 300) == "x" * 140 + "…"  # no space to cut at: hard cut


def test_excerpt_does_not_cut_a_word_that_ends_exactly_at_the_limit() -> None:
    text = "a" * 139 + " " + "b" * 50
    assert excerpt(text) == "a" * 139 + "…"
    exact = "a" * 130 + " " + "b" * 9 + " tail text here"
    assert excerpt(exact).startswith("a" * 130 + " " + "b" * 9)


# ---- list_published -------------------------------------------------------------------------


def test_only_published_reports_are_listed_newest_first() -> None:
    old = make_report(status=S.APPROVED, submitted_at=at(0))
    new = make_report(status=S.RESOLVED, submitted_at=at(2))
    make_report(status=S.SUBMITTED, submitted_at=at(3))
    make_report(status=S.REJECTED, submitted_at=at(4))
    page = public.list_published("en", 1)
    assert [card.public_id for card in page.items] == [new.public_id, old.public_id]
    assert (page.total, page.page, page.pages) == (2, 1, 1)


def test_a_card_has_the_whitelisted_fields_only() -> None:
    report = make_report(status=S.APPROVED, description="Big pothole " + "very deep " * 30)
    (card,) = public.list_published("en", 1).items
    assert card.public_id == report.public_id
    assert card.category == "Other non-emergency issue"
    assert (card.status, card.label) == (S.APPROVED, "Open")
    assert len(card.excerpt) <= 141
    assert card.submitted_at == report.submitted_at
    assert set(card.__slots__) == {  # type: ignore[attr-defined]
        "public_id",
        "category",
        "status",
        "label",
        "excerpt",
        "submitted_at",
    }


def test_the_list_is_paginated_by_twenty() -> None:
    for number in range(45):
        make_report(status=S.APPROVED, submitted_at=at(number))
    first, second, third, beyond = (public.list_published("en", n) for n in (1, 2, 3, 4))
    assert [len(p.items) for p in (first, second, third, beyond)] == [20, 20, 5, 0]
    assert first.pages == 3
    assert first.total == 45
    assert first.items[0].submitted_at > first.items[-1].submitted_at > second.items[0].submitted_at
    assert public.list_published("en", 0).page == 1


def test_status_groups_and_category_filters() -> None:
    pothole = Category.objects.get(code="pothole")
    make_report(status=S.APPROVED, category=pothole)
    make_report(status=S.IN_PROGRESS)
    make_report(status=S.RESOLVED, category=pothole)
    make_report(status=S.CLOSED)

    def count(**kwargs: object) -> int:
        return public.list_published("en", 1, **kwargs).total  # type: ignore[arg-type]

    assert count(status_group="all") == 4
    assert count(status_group="open") == 2
    assert count(status_group="done") == 2
    assert count(categories=["pothole"]) == 2
    assert count(categories=["pothole", "other"]) == 4
    assert count(categories=["nope"]) == 4  # unknown codes are ignored
    assert count(categories=["pothole"], status_group="done") == 1


def test_the_disclaimer_flag_follows_the_labels_on_the_page() -> None:
    assert public.list_published("en", 1).any_disclaimer  # empty page: shown once anyway
    make_report(status=S.RESOLVED)
    assert not public.list_published("en", 1).any_disclaimer
    make_report(status=S.APPROVED)
    assert public.list_published("en", 1).any_disclaimer


def test_labels_and_category_names_follow_the_language() -> None:
    make_report(status=S.APPROVED, category=Category.objects.get(code="pothole"))
    (card,) = public.list_published("es", 1).items
    assert (card.category, card.label) == ("Bache o daño en la calzada", "Abierto")


def test_a_closed_card_shows_the_closure_reason() -> None:
    make_report(status=S.CLOSED, closure_reason=ClosureReason.USE_OFFICIAL_CHANNEL)
    (card,) = public.list_published("en", 1).items
    assert card.label == "Closed: please use the official County channel (311)"


# ---- map_points -----------------------------------------------------------------------------


def test_map_points_have_the_contract_shape_and_the_rounded_point() -> None:
    report = make_report(status=S.APPROVED, submitted_at=datetime(2026, 12, 8, 3, 0, tzinfo=UTC))
    result = public.map_points("en", cap=200)
    assert (result.total, result.shown, result.capped) == (1, 1, False)
    (point,) = result.points
    assert set(point) == {
        "id",
        "lat",
        "lng",
        "category",
        "status",
        "statusLabel",
        "submitted",
        "url",
    }
    assert point["id"] == report.public_id
    assert (point["lat"], point["lng"]) == (25.762, -80.192)  # never the exact 25.761681
    assert point["status"] == "APPROVED"
    assert point["statusLabel"] == "Open"
    assert point["submitted"] == "2026-12-07"  # 03:00 UTC is the evening before in New York
    assert point["url"] == f"/reports/{report.public_id}"


def test_map_points_are_capped_and_newest_first() -> None:
    for number in range(7):
        make_report(status=S.APPROVED, submitted_at=at(number))
    result = public.map_points("en", cap=5)
    assert (result.total, result.shown, result.capped) == (7, 5, True)
    assert len(result.points) == 5
    newest = public.list_published("en", 1).items[0].public_id
    assert result.points[0]["id"] == newest


def test_map_points_apply_the_same_filters_and_skip_unpublished_reports() -> None:
    make_report(status=S.APPROVED)
    make_report(status=S.RESOLVED)
    make_report(status=S.SUBMITTED)
    assert public.map_points("en", status_group="open", cap=10).total == 1
    assert public.map_points("en", status_group="done", cap=10).total == 1
    assert public.map_points("en", cap=10).total == 2


# ---- get_published --------------------------------------------------------------------------


def test_an_unpublished_or_unknown_report_has_no_page() -> None:
    submitted = make_report(status=S.SUBMITTED)
    rejected = make_report(status=S.REJECTED)
    assert public.get_published(submitted.public_id, "en") is None
    assert public.get_published(rejected.public_id, "en") is None
    assert public.get_published("ZZZZZZZZZZ", "en") is None
    # the reference is not a public id
    approved = make_report(status=S.APPROVED)
    assert public.get_published(approved.reference[:10], "en") is None


def test_the_public_page_data() -> None:
    report = make_report(
        status=S.APPROVED,
        noticed_on=datetime(2026, 12, 1, tzinfo=UTC).date(),
        location_text="5th and Main",
    )
    page = public.get_published(report.public_id, "en")
    assert page is not None
    assert page.report_pk == report.pk
    assert (page.status, page.label, page.shows_disclaimer) == (S.APPROVED, "Open", True)
    assert page.description == report.description
    assert page.location_text == "5th and Main"
    assert (str(page.public_lat), str(page.public_lng)) == ("25.762", "-80.192")
    assert page.noticed_on is not None
    assert not page.anonymised
    assert page.duplicate_of is None
    assert page.duplicates_count == 0


def test_the_history_lists_published_status_changes_with_public_notes_only() -> None:
    report = make_report(status=S.IN_PROGRESS)
    staff = make_staff()
    make_event(report, event_type=ReportEventType.SUBMITTED, occurred_at=at(0))
    make_event(
        report,
        event_type=ReportEventType.STATUS_CHANGED,
        actor_type=ActorType.STAFF,
        actor=staff,
        from_status=S.SUBMITTED,
        to_status=S.APPROVED,
        public_note="Published, thank you.",
        occurred_at=at(1),
    )
    make_event(
        report,
        event_type=ReportEventType.STATUS_CHANGED,
        actor_type=ActorType.STAFF,
        actor=staff,
        from_status=S.APPROVED,
        to_status=S.IN_PROGRESS,
        occurred_at=at(2),
    )
    make_event(report, event_type=ReportEventType.CATEGORY_CHANGED, occurred_at=at(3))
    page = public.get_published(report.public_id, "en")
    assert page is not None
    assert [(h.label, h.public_note) for h in page.history] == [
        ("Open", "Published, thank you."),
        ("Being followed up", None),
    ]
    assert page.history[0].occurred_at < page.history[1].occurred_at


def test_the_history_shows_the_closure_label() -> None:
    report = make_report(status=S.CLOSED, closure_reason=ClosureReason.USE_OFFICIAL_CHANNEL)
    make_event(
        report,
        event_type=ReportEventType.STATUS_CHANGED,
        from_status=S.APPROVED,
        to_status=S.CLOSED,
        reason_code=ClosureReason.USE_OFFICIAL_CHANNEL,
    )
    page = public.get_published(report.public_id, "en")
    assert page is not None
    assert page.history[0].label == "Closed: please use the official County channel (311)"
    assert page.label == page.history[0].label
    assert not page.shows_disclaimer


def test_an_anonymised_report_shows_no_location_text() -> None:
    report = make_report(
        status=S.APPROVED,
        anonymised_at=NOW,
        lat=None,
        lng=None,
        reporter_email=None,
        location_text=None,
    )
    page = public.get_published(report.public_id, "en")
    assert page is not None
    assert page.anonymised
    assert page.location_text is None


def test_duplicates_link_to_a_published_original_and_count_the_linked_reports() -> None:
    original = make_report(status=S.APPROVED)
    duplicate = make_report(
        status=S.CLOSED, closure_reason=ClosureReason.DUPLICATE, duplicate_of=original
    )
    make_report(
        status=S.REJECTED, rejection_reason=RejectionReason.DUPLICATE, duplicate_of=original
    )
    page = public.get_published(duplicate.public_id, "en")
    assert page is not None
    assert page.duplicate_of is not None
    assert page.duplicate_of.public_id == original.public_id
    assert page.duplicate_of.label == "Open"
    assert page.label == "Closed: duplicate"
    original_page = public.get_published(original.public_id, "en")
    assert original_page is not None
    assert original_page.duplicates_count == 1  # the rejected duplicate is not public (CR-01)


def test_a_link_to_an_unpublished_original_is_not_shown() -> None:
    original = make_report(status=S.REJECTED)
    duplicate = make_report(
        status=S.CLOSED, closure_reason=ClosureReason.DUPLICATE, duplicate_of=original
    )
    page = public.get_published(duplicate.public_id, "en")
    assert page is not None
    assert page.duplicate_of is None


# ---- lookup ---------------------------------------------------------------------------------


def test_lookup_of_a_report_awaiting_review_shows_no_content() -> None:
    report = make_report(status=S.SUBMITTED, category=make_category("zz_cat"))
    result = public.lookup(report.reference, "en")
    assert result is not None
    assert result.state == "awaiting"
    assert result.label == "Awaiting review"
    assert result.category.startswith("Category")
    assert result.submitted_at == report.submitted_at
    assert (result.history, result.public_id, result.duplicate_of) == ([], None, None)
    assert (result.rejection_reason_label, result.is_emergency_rejection) == (None, False)
    assert not result.shows_disclaimer
    assert not hasattr(result, "description")
    assert not hasattr(result, "location_text")


def test_lookup_of_a_rejected_report_shows_the_reason_label() -> None:
    report = make_report(status=S.REJECTED, rejection_reason=RejectionReason.OUT_OF_AREA)
    result = public.lookup(report.reference, "en")
    assert result is not None
    assert (result.state, result.label) == ("rejected", "Not published")
    assert result.rejection_reason_label == "Outside the service area"
    assert not result.is_emergency_rejection
    assert result.public_id is None
    spanish = public.lookup(report.reference, "es")
    assert spanish is not None
    assert spanish.rejection_reason_label == "Fuera del área de servicio"


def test_an_emergency_rejection_is_flagged_for_the_911_line() -> None:
    report = make_report(status=S.REJECTED, rejection_reason=RejectionReason.EMERGENCY)
    result = public.lookup(report.reference, "en")
    assert result is not None
    assert result.is_emergency_rejection
    assert result.rejection_reason_label == "Emergency (call 911)"


def test_a_rejected_duplicate_links_only_to_a_published_original() -> None:
    published = make_report(status=S.APPROVED)
    hidden = make_report(status=S.SUBMITTED)
    to_published = make_report(
        status=S.REJECTED, rejection_reason=RejectionReason.DUPLICATE, duplicate_of=published
    )
    to_hidden = make_report(
        status=S.REJECTED, rejection_reason=RejectionReason.DUPLICATE, duplicate_of=hidden
    )
    result = public.lookup(to_published.reference, "en")
    assert result is not None
    assert result.duplicate_of is not None
    assert result.duplicate_of.public_id == published.public_id
    result = public.lookup(to_hidden.reference, "en")
    assert result is not None
    assert result.duplicate_of is None


def test_lookup_of_a_published_report_has_history_and_the_public_link() -> None:
    report = make_report(status=S.APPROVED)
    make_event(
        report,
        event_type=ReportEventType.STATUS_CHANGED,
        from_status=S.SUBMITTED,
        to_status=S.APPROVED,
        public_note="Visible.",
    )
    result = public.lookup(report.reference, "en")
    assert result is not None
    assert result.state == "published"
    assert (result.label, result.shows_disclaimer) == ("Open", True)
    assert result.public_id == report.public_id
    assert [(h.label, h.public_note) for h in result.history] == [("Open", "Visible.")]


def test_lookup_of_a_resolved_report_has_no_disclaimer() -> None:
    report = make_report(status=S.RESOLVED)
    result = public.lookup(report.reference, "en")
    assert result is not None
    assert not result.shows_disclaimer


@pytest.mark.parametrize("bad", ["", "SHORT", "ABCDEFGHJKLM", "0123456789AB", "ABCD-EFGH-JKLM"])
def test_lookup_of_an_unknown_or_malformed_reference_is_none(bad: str) -> None:
    make_report(status=S.APPROVED)
    assert public.lookup(bad, "en") is None


def test_a_deleted_report_is_not_found() -> None:
    report = make_report(status=S.APPROVED)
    reference = report.reference
    report.delete()
    assert public.lookup(reference, "en") is None


def test_the_public_id_is_not_a_reference() -> None:
    report = make_report(status=S.APPROVED)
    assert public.lookup(report.public_id + "AB", "en") is None
