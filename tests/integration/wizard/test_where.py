"""Step 2: what and where (STORY-004, STORY-005, STORY-006)."""

from __future__ import annotations

import re

import pytest
from django.test import Client

from incident_reporting.catalog.models import Category
from incident_reporting.catalog.selectors import active_categories
from tests.integration.wizard.helpers import (
    DOWNTOWN,
    FORT_LAUDERDALE,
    LOCATION_TEXT,
    answer_no,
    draft_of,
    post_where,
    text,
)

pytestmark = pytest.mark.django_db
EMERGENCY_WORDS = ("fire", "crime", "medical", "accident", "injur")


@pytest.fixture
def at_where(client: Client) -> Client:
    assert answer_no(client).status_code == 303
    return client


def test_story_004_ac1_the_active_categories_are_listed_as_one_radio_group(
    at_where: Client,
) -> None:
    page = text(at_where.get("/report/where"))
    radios = re.findall(r'<input type="radio" id="cat-(\w+)" name="category" value="(\w+)"', page)
    expected = [item.code for item in active_categories("en")]
    assert [code for code, _ in radios] == expected
    assert len(expected) == 12
    assert page.count("<fieldset") == 2
    assert "Pothole or road damage" in page
    assert "Step 2 of 4: What and where" in page


def test_story_004_ac2_the_hint_of_the_selected_category_is_in_the_page_next_to_it(
    at_where: Client,
) -> None:
    post_where(at_where, category="", lat="", lng="", location_text="")  # invalid: stays on step 2
    at_where.post("/report/where", {"category": "pothole", "action": "back"})
    page = text(at_where.get("/report/where"))
    checked = re.search(r'<input type="radio" id="cat-pothole"[^>]* checked', page)
    assert checked, "the saved category is selected again"
    hint = re.search(r'id="cat-pothole-hint"[^>]*>.*?<p>([^<]+)</p>', page, re.DOTALL)
    assert hint
    assert hint.group(1) == "If the damage has just caused a crash or someone is hurt, call 911."
    assert 'aria-describedby="cat-pothole-desc cat-pothole-hint"' in page
    assert 'id="cat-sidewalk-hint"' not in page  # a category without a hint has no hint block


def test_story_004_ac3_no_category_is_refused_and_the_step_stays(at_where: Client) -> None:
    response = post_where(at_where, category="")
    page = text(response)
    assert response.status_code == 400
    assert "Choose a category" in page
    assert "<title>Error: Step 2 of 4" in page
    assert 'class="error-summary"' in page
    assert draft_of(at_where)["category"] is None


def test_story_004_ac4_no_category_name_or_description_names_an_emergency(
    at_where: Client,
) -> None:
    for item in active_categories("en"):
        words = f"{item.name} {item.description}".lower()
        assert not [word for word in EMERGENCY_WORDS if word in words], item.code


def test_story_004_ac5_an_inactive_category_is_not_offered_and_is_refused(
    at_where: Client,
) -> None:
    Category.objects.filter(code="mosquitoes").update(is_active=False)
    page = text(at_where.get("/report/where"))
    assert 'value="mosquitoes"' not in page
    assert page.count('name="category"') == 11
    response = post_where(at_where, category="mosquitoes")
    assert response.status_code == 400
    assert "Choose a category" in text(response)


def test_story_004_an_unknown_category_code_is_refused(at_where: Client) -> None:
    assert post_where(at_where, category="not_a_category").status_code == 400


def test_story_005_ac1_a_point_inside_the_county_is_stored_with_its_source(
    at_where: Client,
) -> None:
    response = post_where(at_where, location_source="map")
    assert response.status_code == 303
    assert response["Location"] == "/report/details"
    draft = draft_of(at_where)
    assert (draft["category"], draft["lat"], draft["lng"]) == (
        "pothole",
        DOWNTOWN["lat"],
        DOWNTOWN["lng"],
    )
    assert draft["location_source"] == "map"
    assert draft["location_text"] is None


@pytest.mark.parametrize("source", ["device", "keyboard"])
def test_story_005_ac2_ac4_the_device_and_keyboard_sources_are_kept(
    source: str, at_where: Client
) -> None:
    assert post_where(at_where, location_source=source).status_code == 303
    assert draft_of(at_where)["location_source"] == source


def test_story_005_an_unknown_source_is_dropped(at_where: Client) -> None:
    post_where(at_where, location_source="gps<script>")
    assert draft_of(at_where)["location_source"] is None


def test_story_005_ac5_a_point_outside_the_county_is_refused(at_where: Client) -> None:
    response = post_where(at_where, **FORT_LAUDERDALE, location_text="")
    page = text(response)
    assert response.status_code == 400
    assert (
        "This location is outside Miami-Dade County. This tool only accepts reports inside the "
        "county." in page
    )
    assert draft_of(at_where)["lat"] is None


def test_story_005_ac5_an_outside_point_is_refused_even_with_a_typed_location(
    at_where: Client,
) -> None:
    response = post_where(at_where, **FORT_LAUDERDALE, location_text=LOCATION_TEXT)
    assert response.status_code == 400
    assert "outside Miami-Dade County" in text(response)


@pytest.mark.parametrize(
    "fields",
    [
        {"lat": "25.77", "lng": ""},
        {"lat": "", "lng": "-80.19"},
        {"lat": "abc", "lng": "def"},
        {"lat": "NaN", "lng": "NaN"},
        {"lat": "95.0", "lng": "-80.19"},
        {"lat": "25.77", "lng": "-200"},
    ],
)
def test_story_005_a_partial_or_malformed_point_counts_as_no_point(
    fields: dict[str, str], at_where: Client
) -> None:
    response = post_where(at_where, location_text="", **fields)
    assert response.status_code == 400
    assert "Describe the location (at least 5 characters) or place a point" in text(response)
    assert draft_of(at_where)["lat"] is None


def test_story_005_the_point_is_stored_with_six_decimals(at_where: Client) -> None:
    post_where(at_where, lat="25.7741", lng="-80.1935")
    draft = draft_of(at_where)
    assert (draft["lat"], draft["lng"]) == ("25.774100", "-80.193500")


def test_story_005_ac6_the_page_loads_the_map_with_its_attribution_settings(
    at_where: Client,
) -> None:
    page = text(at_where.get("/report/where"))
    assert "data-location-picker" in page
    assert 'data-attribution="&amp;copy; OpenStreetMap contributors"' in page
    assert "core/js/location-picker.js" in page
    assert "core/vendor/leaflet-1.9.4/leaflet.js" in page
    assert "<script>" not in page  # no inline script (CSP)


def test_story_006_ac1_a_report_can_continue_with_a_typed_location_only(
    at_where: Client,
) -> None:
    response = post_where(at_where, lat="", lng="", location_source="", location_text=LOCATION_TEXT)
    assert response.status_code == 303
    draft = draft_of(at_where)
    assert draft["lat"] is None
    assert draft["location_text"] == LOCATION_TEXT


def test_story_006_ac1_the_typed_location_is_open_without_javascript(at_where: Client) -> None:
    page = text(at_where.get("/report/where"))
    assert re.search(r'<details id="location-text" class="location-text" open>', page)
    assert 'maxlength="300"' in page
    assert "0 of 300 characters" in page


@pytest.mark.parametrize("short", ["", "   ", "abcd", " abcd "])
def test_story_006_ac2_a_short_typed_location_without_a_point_is_refused(
    short: str, at_where: Client
) -> None:
    response = post_where(at_where, lat="", lng="", location_text=short)
    assert response.status_code == 400
    assert "Describe the location (at least 5 characters) or place a point on the map." in text(
        response
    )


def test_story_006_ac2_five_characters_are_enough(at_where: Client) -> None:
    assert post_where(at_where, lat="", lng="", location_text="abcde").status_code == 303


def test_story_006_ac3_over_300_characters_is_refused_on_the_server(at_where: Client) -> None:
    response = post_where(at_where, location_text="x" * 301)
    assert response.status_code == 400
    assert "Use at most 300 characters." in text(response)
    assert post_where(at_where, location_text="x" * 300).status_code == 303


def test_story_006_ac4_both_a_point_and_a_description_are_kept(at_where: Client) -> None:
    assert post_where(at_where, location_text=LOCATION_TEXT).status_code == 303
    draft = draft_of(at_where)
    assert draft["lat"] == DOWNTOWN["lat"]
    assert draft["location_text"] == LOCATION_TEXT


def test_story_006_ac5_the_text_option_works_without_any_map_script(at_where: Client) -> None:
    # The server never needs the map: a form posted with no lat, lng or source is accepted.
    response = at_where.post(
        "/report/where", {"category": "pothole", "location_text": LOCATION_TEXT}
    )
    assert response.status_code == 303


def test_a_validation_error_keeps_everything_that_was_entered(at_where: Client) -> None:
    response = post_where(at_where, category="flooding", lat="", lng="", location_text="abc")
    page = text(response)
    assert response.status_code == 400
    assert re.search(r'id="cat-flooding"[^>]* checked', page)
    assert ">abc</textarea>" in page
    assert "<details" in page
    assert " open>" in page


def test_back_saves_without_validating_and_returns_to_the_check(at_where: Client) -> None:
    response = at_where.post(
        "/report/where",
        {
            "category": "flooding",
            "location_text": "ab",
            "lat": "26.1224",
            "lng": "-80.1373",
            "action": "back",
        },
    )
    assert response.status_code == 303
    assert response["Location"] == "/report/check"
    draft = draft_of(at_where)
    assert draft["category"] == "flooding"
    assert draft["location_text"] == "ab"
    assert draft["lat"] == "26.122400"  # saved as typed, validated only on Continue


def test_the_step_needs_a_started_report(client: Client) -> None:
    response = client.post("/report/where", {"category": "pothole", **DOWNTOWN})
    assert response.status_code == 303
    assert response["Location"] == "/report/check"
    assert client.session.get("draft") is None


def test_the_where_page_is_not_cached(at_where: Client) -> None:
    assert at_where.get("/report/where")["Cache-Control"] == "no-store"
