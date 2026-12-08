"""Geography helpers: the public-point rounding and the service-area check (ADR-009, ADR-010).

Pure Python, no dependency. The boundary polygon is loaded once, on first use.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Sequence
from decimal import ROUND_HALF_EVEN, Decimal
from functools import lru_cache
from pathlib import Path
from typing import Any

from django.conf import settings

logger = logging.getLogger(__name__)

BOUNDARY_FILE = Path(__file__).resolve().parent / "data" / "miami_dade.geojson"
_THREE_PLACES = Decimal("0.001")

Ring = Sequence[Sequence[float]]  # [[lng, lat], ...]
Polygon = Sequence[Ring]  # the exterior ring first, then holes


def round_public(lat: Decimal, lng: Decimal) -> tuple[Decimal, Decimal]:
    """Round to 3 decimals (about 110 m), half to even. Stable: rounding twice changes nothing."""
    return (
        lat.quantize(_THREE_PLACES, rounding=ROUND_HALF_EVEN),
        lng.quantize(_THREE_PLACES, rounding=ROUND_HALF_EVEN),
    )


def _in_ring(x: float, y: float, ring: Ring) -> bool:
    """Ray casting (even-odd rule) for one ring of ``[lng, lat]`` pairs."""
    inside = False
    previous = ring[-1]
    for current in ring:
        (x1, y1), (x2, y2) = previous[:2], current[:2]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
        previous = current
    return inside


def point_in_polygons(x: float, y: float, polygons: Sequence[Polygon]) -> bool:
    """True when the point is inside any polygon and not inside one of its holes."""
    for rings in polygons:
        if _in_ring(x, y, rings[0]) and not any(_in_ring(x, y, hole) for hole in rings[1:]):
            return True
    return False


@lru_cache(maxsize=1)
def _boundary() -> tuple[tuple[Polygon, ...], tuple[float, float, float, float]]:
    """The polygons and their bounding box ``(min_lng, min_lat, max_lng, max_lat)``."""
    data: dict[str, Any] = json.loads(BOUNDARY_FILE.read_text(encoding="utf-8"))
    polygons: list[Polygon] = []
    approximate = False
    for feature in data["features"]:
        approximate = approximate or bool(feature["properties"].get("approximate"))
        geometry = feature["geometry"]
        if geometry["type"] == "Polygon":
            polygons.append(geometry["coordinates"])
        else:  # MultiPolygon
            polygons.extend(geometry["coordinates"])
    if approximate:
        logger.warning("service area: using an approximate hand-traced boundary (ADR-010 R2)")
    longitudes = [p[0] for rings in polygons for p in rings[0]]
    latitudes = [p[1] for rings in polygons for p in rings[0]]
    box = (min(longitudes), min(latitudes), max(longitudes), max(latitudes))
    return tuple(polygons), box


def is_in_service_area(lat: Decimal, lng: Decimal) -> bool:
    """True when the point is inside Miami-Dade County (bounding box first, then ray casting)."""
    polygons, (min_lng, min_lat, max_lng, max_lat) = _boundary()
    x, y = float(lng), float(lat)
    if not (min_lng <= x <= max_lng and min_lat <= y <= max_lat):
        return False
    return point_in_polygons(x, y, polygons)


def __getattr__(name: str) -> Any:
    """``MAP_DEFAULT_CENTER`` and ``MAP_DEFAULT_ZOOM`` come from settings, read on use."""
    if name in ("MAP_DEFAULT_CENTER", "MAP_DEFAULT_ZOOM"):
        return getattr(settings, name)
    raise AttributeError(name)
