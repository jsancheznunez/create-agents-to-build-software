"""Parsing of the map point and the lenient save used by Back and the language switch."""

from __future__ import annotations

from decimal import Decimal

import pytest

from incident_reporting.wizard.forms_where import lenient_values, parse_point


@pytest.mark.parametrize(
    ("lat", "lng", "expected"),
    [
        ("25.774123", "-80.193512", (Decimal("25.774123"), Decimal("-80.193512"))),
        (" 25.7 ", " -80.1 ", (Decimal("25.700000"), Decimal("-80.100000"))),
        ("25.1234567", "-80.1234563", (Decimal("25.123457"), Decimal("-80.123456"))),
        ("", "", None),
        ("25.7", "", None),
        ("abc", "1", None),
        ("NaN", "1", None),
        ("Infinity", "1", None),
        ("90.5", "0", None),
        ("0", "180.5", None),
        (None, None, None),
    ],
)
def test_parse_point(lat: str | None, lng: str | None, expected: object) -> None:
    assert parse_point(lat, lng) == expected


def test_lenient_values_keep_what_is_usable_and_drop_the_rest() -> None:
    values = lenient_values(
        {
            "category": "pothole",
            "lat": "26.1224",
            "lng": "-80.1373",
            "location_source": "map",
            "location_text": "  " + "x" * 400,
        }
    )
    assert values["category"] == "pothole"
    assert (values["lat"], values["lng"]) == ("26.122400", "-80.137300")  # not validated here
    assert values["location_source"] == "map"
    assert values["location_text"] == "x" * 300


def test_lenient_values_drop_a_hostile_category_code_and_a_source_without_a_point() -> None:
    values = lenient_values(
        {"category": "../../etc", "lat": "x", "lng": "y", "location_source": "map"}
    )
    assert values == {
        "category": None,
        "lat": None,
        "lng": None,
        "location_source": None,
        "location_text": None,
    }
