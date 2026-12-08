"""Rounding to about 100 m and the service-area check (REQ-123, STORY-005 AC5, ADR-009, ADR-010)."""

from __future__ import annotations

import json
import logging
import math
from decimal import Decimal

import pytest

import incident_reporting.geo as geo
from incident_reporting.geo import is_in_service_area, point_in_polygons, round_public

# (name, lat, lng)
INSIDE = [
    ("Downtown Miami", "25.7617", "-80.1918"),
    ("Homestead", "25.4687", "-80.4776"),
    ("Miami Beach", "25.7907", "-80.1300"),
    ("Hialeah", "25.8576", "-80.2781"),
    ("Coral Gables", "25.7215", "-80.2684"),
    ("Miami Gardens", "25.9420", "-80.2456"),
    ("Florida City", "25.4479", "-80.4793"),
]
OUTSIDE = [
    ("Fort Lauderdale", "26.1224", "-80.1373"),
    ("Key Largo", "25.0865", "-80.4473"),
    ("Naples", "26.1420", "-81.7948"),
    ("Atlantic Ocean", "25.7600", "-79.9000"),
    ("Gulf of Mexico", "25.7600", "-82.5000"),
    ("Null Island", "0", "0"),
    ("Orlando", "28.5384", "-81.3789"),
]


@pytest.mark.parametrize(("name", "lat", "lng"), INSIDE)
def test_places_in_the_county_are_inside(name: str, lat: str, lng: str) -> None:
    assert is_in_service_area(Decimal(lat), Decimal(lng)), name


@pytest.mark.parametrize(("name", "lat", "lng"), OUTSIDE)
def test_places_outside_the_county_are_outside(name: str, lat: str, lng: str) -> None:
    assert not is_in_service_area(Decimal(lat), Decimal(lng)), name


def test_the_boundary_file_says_it_is_approximate_and_the_start_up_logs_it(
    caplog: pytest.LogCaptureFixture,
) -> None:
    data = json.loads(geo.BOUNDARY_FILE.read_text(encoding="utf-8"))
    assert data["features"][0]["properties"]["approximate"] is True
    geo._boundary.cache_clear()
    with caplog.at_level(logging.WARNING, logger="incident_reporting.geo"):
        is_in_service_area(Decimal("25.76"), Decimal("-80.19"))
    assert "approximate" in caplog.text
    geo._boundary.cache_clear()


def test_ray_casting_respects_holes_and_several_polygons() -> None:
    square = [[0.0, 0.0], [10.0, 0.0], [10.0, 10.0], [0.0, 10.0], [0.0, 0.0]]
    hole = [[4.0, 4.0], [6.0, 4.0], [6.0, 6.0], [4.0, 6.0], [4.0, 4.0]]
    island = [[20.0, 0.0], [30.0, 0.0], [30.0, 10.0], [20.0, 10.0], [20.0, 0.0]]
    polygons = [[square, hole], [island]]
    assert point_in_polygons(1, 1, polygons)
    assert not point_in_polygons(5, 5, polygons)  # in the hole
    assert point_in_polygons(25, 5, polygons)  # the second polygon
    assert not point_in_polygons(15, 5, polygons)  # between them


def distance_metres(a: tuple[Decimal, Decimal], b: tuple[Decimal, Decimal]) -> float:
    """Haversine distance."""
    lat1, lng1, lat2, lng2 = (math.radians(float(v)) for v in (*a, *b))
    h = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lng2 - lng1) / 2) ** 2
    )
    return 2 * 6_371_000 * math.asin(math.sqrt(h))


@pytest.mark.parametrize(("name", "lat", "lng"), [*INSIDE, *OUTSIDE[:3]])
def test_rounding_moves_a_point_by_at_most_75_metres(name: str, lat: str, lng: str) -> None:
    exact = (Decimal(lat), Decimal(lng))
    rounded = round_public(*exact)
    assert distance_metres(exact, rounded) <= 75.0, name


def test_rounding_gives_three_decimals_and_is_stable() -> None:
    lat, lng = round_public(Decimal("25.761681"), Decimal("-80.191788"))
    assert (lat, lng) == (Decimal("25.762"), Decimal("-80.192"))
    assert str(lat) == "25.762"
    assert round_public(lat, lng) == (lat, lng)
    assert round_public(Decimal("25.7"), Decimal("-80.1")) == (
        Decimal("25.700"),
        Decimal("-80.100"),
    )


def test_rounding_is_half_even() -> None:
    assert round_public(Decimal("25.7625"), Decimal("-80.1925")) == (
        Decimal("25.762"),
        Decimal("-80.192"),
    )
    assert round_public(Decimal("25.7635"), Decimal("-80.1935")) == (
        Decimal("25.764"),
        Decimal("-80.194"),
    )


def test_map_defaults_come_from_the_settings() -> None:
    assert tuple(geo.MAP_DEFAULT_CENTER) == (25.76, -80.19)  # type: ignore[attr-defined]
    assert geo.MAP_DEFAULT_ZOOM == 10  # type: ignore[attr-defined]
    with pytest.raises(AttributeError):
        geo.NOT_A_SETTING  # type: ignore[attr-defined]  # noqa: B018
