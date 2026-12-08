"""Build ``geo/data/miami_dade.geojson`` from a US Census cartographic boundary KML (ADR-010).

Stdlib only. Usage::

    python -m incident_reporting.geo.tools.build_boundary <counties.kml> <out.geojson> \
        [--tolerance 0.0005] [--geoid 12086]

It keeps the placemark whose ``GEOID`` is 12086 (Miami-Dade), simplifies every ring with
Douglas-Peucker (islands are kept: a ring is dropped only when it collapses below 4 points) and
writes a GeoJSON ``MultiPolygon``. Treat the input file as untrusted data: it is only parsed.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from xml.etree import ElementTree

KML_NS = "{http://www.opengis.net/kml/2.2}"
DEFAULT_GEOID = "12086"
DEFAULT_TOLERANCE = 0.0005

Point = tuple[float, float]


def _distance_to_segment(point: Point, start: Point, end: Point) -> float:
    (px, py), (sx, sy), (ex, ey) = point, start, end
    dx, dy = ex - sx, ey - sy
    if dx == 0 and dy == 0:
        return math.hypot(px - sx, py - sy)
    t = max(0.0, min(1.0, ((px - sx) * dx + (py - sy) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (sx + t * dx), py - (sy + t * dy))


def simplify(points: list[Point], tolerance: float) -> list[Point]:
    """Douglas-Peucker on an open polyline (iterative, so long rings cannot overflow the stack)."""
    if len(points) < 3:
        return list(points)
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        first, last = stack.pop()
        far_index, far_distance = -1, 0.0
        for index in range(first + 1, last):
            distance = _distance_to_segment(points[index], points[first], points[last])
            if distance > far_distance:
                far_index, far_distance = index, distance
        if far_distance > tolerance:
            keep[far_index] = True
            stack.extend([(first, far_index), (far_index, last)])
    return [point for point, kept in zip(points, keep, strict=True) if kept]


def simplify_ring(ring: list[Point], tolerance: float) -> list[Point] | None:
    """Simplify a closed ring. ``None`` when fewer than 4 points (a triangle) remain."""
    simplified = simplify(ring, tolerance)
    return simplified if len(simplified) >= 4 else None


def _parse_ring(text: str) -> list[Point]:
    points: list[Point] = []
    for chunk in text.split():
        parts = chunk.split(",")
        points.append((round(float(parts[0]), 5), round(float(parts[1]), 5)))
    return points


def read_county(kml_text: str, geoid: str) -> list[list[list[Point]]]:
    """Return the polygons (each a list of rings, exterior first) of the ``geoid`` placemark."""
    root = ElementTree.fromstring(kml_text)  # noqa: S314 - see module doc
    for placemark in root.iter(KML_NS + "Placemark"):
        values = {
            data.get("name"): (data.text or "").strip()
            for data in placemark.iter(KML_NS + "SimpleData")
        }
        values.update(
            {
                data.get("name"): (data.findtext(KML_NS + "value") or "").strip()
                for data in placemark.iter(KML_NS + "Data")
            }
        )
        if values.get("GEOID") != geoid:
            continue
        polygons = []
        for polygon in placemark.iter(KML_NS + "Polygon"):
            rings = []
            outer = polygon.find(f"{KML_NS}outerBoundaryIs/{KML_NS}LinearRing/{KML_NS}coordinates")
            if outer is not None and outer.text:
                rings.append(_parse_ring(outer.text))
            for inner in polygon.iterfind(
                f"{KML_NS}innerBoundaryIs/{KML_NS}LinearRing/{KML_NS}coordinates"
            ):
                if inner.text:
                    rings.append(_parse_ring(inner.text))
            if rings:
                polygons.append(rings)
        return polygons
    raise ValueError(f"no placemark with GEOID {geoid}")


def build_geojson(kml_text: str, geoid: str, tolerance: float) -> dict[str, object]:
    """Return the simplified boundary as a GeoJSON FeatureCollection (no ``approximate`` flag)."""
    multipolygon = []
    for rings in read_county(kml_text, geoid):
        simplified = [simplify_ring(ring, tolerance) for ring in rings]
        if simplified[0] is None:  # the exterior ring collapsed: drop the island
            continue
        multipolygon.append([[list(p) for p in ring] for ring in simplified if ring is not None])
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"name": "Miami-Dade County, Florida", "geoid": geoid},
                "geometry": {"type": "MultiPolygon", "coordinates": multipolygon},
            }
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", maxsplit=1)[0])
    parser.add_argument("kml", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--tolerance", type=float, default=DEFAULT_TOLERANCE)
    parser.add_argument("--geoid", default=DEFAULT_GEOID)
    args = parser.parse_args(argv)
    result = build_geojson(args.kml.read_text(encoding="utf-8"), args.geoid, args.tolerance)
    args.output.write_text(json.dumps(result, separators=(",", ":")), encoding="utf-8")
    sys.stdout.write(f"wrote {args.output}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
