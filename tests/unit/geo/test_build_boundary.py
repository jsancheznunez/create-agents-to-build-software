"""The boundary build tool: KML in, simplified GeoJSON out (ADR-010). Stdlib only."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from incident_reporting.geo.tools import build_boundary as tool

KML = """<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2"><Document>
<Placemark><ExtendedData><SchemaData>
  <SimpleData name="GEOID">12011</SimpleData></SchemaData></ExtendedData>
  <Polygon><outerBoundaryIs><LinearRing><coordinates>
  -80.5,26.0 -80.0,26.0 -80.0,26.5 -80.5,26.0</coordinates></LinearRing></outerBoundaryIs></Polygon>
</Placemark>
<Placemark><ExtendedData><SchemaData>
  <SimpleData name="GEOID">12086</SimpleData></SchemaData></ExtendedData>
  <MultiGeometry>
  <Polygon><outerBoundaryIs><LinearRing><coordinates>
  -81.0,25.0 -80.5,25.0 -80.0,25.0 -80.0,25.5 -80.0,26.0 -81.0,26.0 -81.0,25.0
  </coordinates></LinearRing></outerBoundaryIs>
  <innerBoundaryIs><LinearRing><coordinates>
  -80.6,25.4 -80.4,25.4 -80.4,25.6 -80.6,25.6 -80.6,25.4</coordinates></LinearRing>
  </innerBoundaryIs></Polygon>
  <Polygon><outerBoundaryIs><LinearRing><coordinates>
  -79.9,25.0 -79.8,25.0 -79.85,25.0001 -79.9,25.0</coordinates></LinearRing></outerBoundaryIs>
  </Polygon></MultiGeometry>
</Placemark></Document></kml>"""


def test_douglas_peucker_drops_points_within_the_tolerance() -> None:
    line = [(0.0, 0.0), (1.0, 0.0001), (2.0, 0.0), (3.0, 5.0)]
    assert tool.simplify(line, 0.001) == [(0.0, 0.0), (2.0, 0.0), (3.0, 5.0)]
    assert tool.simplify(line, 0.00001) == line
    assert tool.simplify([(0.0, 0.0), (1.0, 1.0)], 1.0) == [(0.0, 0.0), (1.0, 1.0)]


def test_the_county_is_picked_by_geoid_with_its_hole_and_islands() -> None:
    polygons = tool.read_county(KML, "12086")
    assert len(polygons) == 2
    assert len(polygons[0]) == 2  # exterior ring and one hole
    with pytest.raises(ValueError, match="no placemark"):
        tool.read_county(KML, "99999")


def test_the_output_is_simplified_and_a_collapsed_island_is_dropped() -> None:
    result = tool.build_geojson(KML, "12086", tolerance=0.001)
    geometry = result["features"][0]["geometry"]  # type: ignore[index]
    assert geometry["type"] == "MultiPolygon"
    assert len(geometry["coordinates"]) == 1  # the sliver island collapsed below 4 points
    exterior = geometry["coordinates"][0][0]
    assert [-80.5, 25.0] not in exterior  # collinear point removed
    assert len(geometry["coordinates"][0]) == 2  # the hole is kept
    assert "approximate" not in result["features"][0]["properties"]  # type: ignore[index]


def test_main_writes_the_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    source = tmp_path / "counties.kml"
    source.write_text(KML, encoding="utf-8")
    target = tmp_path / "out.geojson"
    assert tool.main([str(source), str(target), "--tolerance", "0.001"]) == 0
    assert json.loads(target.read_text(encoding="utf-8"))["type"] == "FeatureCollection"
    assert "wrote" in capsys.readouterr().out
