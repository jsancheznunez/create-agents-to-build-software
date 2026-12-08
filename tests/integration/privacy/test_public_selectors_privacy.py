"""The public selectors never return private data (SR-112, REQ-121, contract 7.1, WP-003).

``make_private_report`` seeds every marker of SR-112. The tests also prove the harness itself can
fail: a leak is detected, and each marker is checked on its own.
"""

from __future__ import annotations

import dataclasses
import json
from typing import Any

import pytest

from incident_reporting.reports.domain.enums import ReportStatus
from incident_reporting.reports.selectors import public
from tests.factories import ensure_reference_data
from tests.support.privacy import (
    MASKED_EMAIL,
    PRIVATE_EMAIL,
    PRIVATE_REPORT_ID,
    PrivateData,
    assert_no_private_data,
    find_private_data,
    make_private_report,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def private() -> PrivateData:
    ensure_reference_data()
    return make_private_report()


def as_text(value: Any) -> str:
    """A whole result as text (dataclasses, dates, decimals), so any field can be searched."""

    def convert(item: Any) -> Any:
        if dataclasses.is_dataclass(item) and not isinstance(item, type):
            return {f.name: convert(getattr(item, f.name)) for f in dataclasses.fields(item)}
        if isinstance(item, list | tuple):
            return [convert(i) for i in item]
        if isinstance(item, dict):
            return {str(k): convert(v) for k, v in item.items()}
        return str(item)

    return json.dumps(convert(value), ensure_ascii=False)


def test_the_fixture_contains_every_sr112_marker(private: PrivateData) -> None:
    assert set(private.markers) >= {
        "reference",
        "reference_formatted",
        "staff_name",
        "staff_email",
        "submission_token",
        "hidden_photo_public_id",
        "hidden_photo_storage_hex",
        "integer_report_id",
        "masked_email",
        "submitted_description",
        "rejected_description",
    }
    assert private.published.pk == PRIVATE_REPORT_ID
    assert private.markers["masked_email"] == MASKED_EMAIL
    assert private.published.status == ReportStatus.APPROVED
    assert private.published.reporter_email == PRIVATE_EMAIL


def test_the_harness_detects_a_leak_of_each_marker(private: PrivateData) -> None:
    for name, value in private.markers.items():
        assert find_private_data(f"<p>{value}</p>", private) == [name]
        with pytest.raises(AssertionError, match="leaked"):
            assert_no_private_data(f"<p>{value}</p>", private)
    assert find_private_data(f"<p>{private.published.reference.lower()}</p>", private) == [
        "reference"
    ]
    assert find_private_data({"nested": [private.markers["staff_email"]]}, private) == [
        "staff_email"
    ]
    assert find_private_data(private.markers["staff_name"].encode(), private) == ["staff_name"]


def test_the_harness_allows_a_named_marker(private: PrivateData) -> None:
    text = private.published.reference
    assert_no_private_data(text, private, allow=private.marker_names_of(private.published))
    assert find_private_data(text, private, allow=["staff_name"]) == ["reference"]


def test_the_list_never_returns_private_data(private: PrivateData) -> None:
    result = public.list_published("en", 1)
    assert [card.public_id for card in result.items] == [private.published.public_id]
    assert_no_private_data(as_text(result), private)
    assert_no_private_data(as_text(public.list_published("es", 1)), private)


def test_map_points_never_return_private_data(private: PrivateData) -> None:
    points = public.map_points("en", cap=200)
    assert points.total == 1
    assert_no_private_data(as_text(points), private)
    assert "25.7616" not in as_text(points)  # only the rounded point


def test_the_public_page_never_returns_private_data(private: PrivateData) -> None:
    page = public.get_published(private.published.public_id, "en")
    assert page is not None
    text = as_text(page)
    # report_pk is the internal key for photos.selectors: it is the one allowed integer
    assert_no_private_data(text, private, allow=["integer_report_id"])
    assert page.report_pk == PRIVATE_REPORT_ID
    assert "report_pk" in {f.name for f in dataclasses.fields(page)}


def test_the_public_page_has_exactly_the_whitelisted_fields(private: PrivateData) -> None:
    page = public.get_published(private.published.public_id, "en")
    assert page is not None
    assert {f.name for f in dataclasses.fields(page)} == {
        "report_pk",
        "public_id",
        "category",
        "status",
        "label",
        "shows_disclaimer",
        "description",
        "location_text",
        "public_lat",
        "public_lng",
        "submitted_at",
        "noticed_on",
        "history",
        "duplicate_of",
        "duplicates_count",
        "anonymised",
    }


def test_unpublished_reports_have_no_public_page_and_no_card(private: PrivateData) -> None:
    for report in (private.submitted, private.rejected):
        assert public.get_published(report.public_id, "en") is None
    assert_no_private_data(as_text(public.list_published("en", 1)), private)


def test_lookup_of_a_submitted_report_hides_its_description(private: PrivateData) -> None:
    result = public.lookup(private.submitted.reference, "en")
    assert result is not None
    assert_no_private_data(
        as_text(result), private, allow=private.marker_names_of(private.submitted)
    )
    assert "SUBMITTED-DESCRIPTION" not in as_text(result)


def test_lookup_of_a_rejected_report_hides_its_description(private: PrivateData) -> None:
    result = public.lookup(private.rejected.reference, "en")
    assert result is not None
    assert_no_private_data(as_text(result), private)
    assert "REJECTED-DESCRIPTION" not in as_text(result)


def test_lookup_of_a_published_report_has_no_private_data(private: PrivateData) -> None:
    result = public.lookup(private.published.reference, "es")
    assert result is not None
    assert_no_private_data(as_text(result), private)


def test_history_events_expose_no_actor_or_details(private: PrivateData) -> None:
    page = public.get_published(private.published.public_id, "en")
    assert page is not None
    assert len(page.history) == 1
    entry = page.history[0]
    assert {f.name for f in dataclasses.fields(entry)} == {"occurred_at", "label", "public_note"}
    assert entry.public_note == "Thank you, we have published this report."


def test_hidden_photos_are_not_reachable_through_the_selectors(private: PrivateData) -> None:
    page = public.get_published(private.published.public_id, "en")
    assert page is not None
    assert private.hidden_photo.public_id not in as_text(page)
    assert private.approved_photo.public_id not in as_text(page)  # photos.selectors serves those
