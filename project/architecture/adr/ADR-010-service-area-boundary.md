---
id: ADR-010
title: Service-area check with a vendored US Census county boundary and pure-Python point-in-polygon
status: PROPOSED
owner: software-architect
updated: 2026-12-08
links: [ARCH-001, ADR-009, STORY-005, STORY-023, AS-02, OQ-02, RES-001, BR-04]
---
# ADR-010: Service-area check with a vendored US Census county boundary and pure-Python point-in-polygon

Approval type: **M3** (external data source, vendored; public domain). PROPOSED until the CEO approves the design.

## Context

- Map points must be inside Miami-Dade County (STORY-005 AC5, STORY-023 AC4). The message is fixed ("This location is outside Miami-Dade County...").
- RES-001's bounding box is UNVERIFIED and must not be used as the boundary (AS-02). The architect picks the source (OQ-02).
- No external service at runtime, $0.
- Moderators can still reject out-of-area reports (BR-04), so the check need not be survey-grade.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| A US Census Bureau cartographic boundary file (county, 1:500,000, latest vintage), Miami-Dade (state FIPS 12, county 086), simplified and vendored as GeoJSON; ray-casting point-in-polygon in Python | Public domain (US Government work). Shoreline-clipped (cartographic). Offline. No dependency | Needs a one-off download and simplification. Generalised edges (tens of metres) |
| B RES-001 bounding box | Trivial | Unverified. Includes parts of Monroe and Broward and a lot of sea |
| C Shapely/GEOS for the geometry | Robust geometry | A compiled dependency (M3) for one point-in-polygon test |
| D County GIS web service at runtime | Authoritative | External service (M3), network at runtime, county ownership questions (ISS-001) |

## Decision

We will use **option A** (WP-003).

- A small stdlib-only script `src/incident_reporting/geo/tools/build_boundary.py` reads the Census KML (cartographic boundary files are published as shapefile and KML; KML parses with `xml.etree`), keeps the Miami-Dade multipolygon, simplifies it with Douglas-Peucker (tolerance about 0.0005 degree, keeping islands), and writes `geo/data/miami_dade.geojson` (target under 100 KB).
- `geo/data/SOURCE.md` records the source URL, vintage, download date, SHA-256 of the downloaded file and the tolerance.
- `geo.is_in_service_area(lat, lng)` first checks a bounding box computed from the polygon, then ray casting over every ring (even-odd rule, holes respected). The polygon is loaded once at import.
- **Fallback:** if the file cannot be obtained from the build environment (risk R2), the developer hand-traces an approximate polygon from public maps, sets `"approximate": true` in the GeoJSON properties and logs a warning at start-up. Moderators remain the final check (BR-04).
- Rounded public points are not re-checked: a point near the edge may round just outside the polygon, which is harmless.

## Consequences

- Positive: an accurate, offline, dependency-free check that is easy to unit test with known points (Downtown Miami inside, Fort Lauderdale outside, Key Largo outside, a point in Biscayne Bay inside the county waters or not, as the file says).
- Negative: about 50 m of generalisation at the shoreline. Acceptable for a prototype.
- Follow-up: the security-engineer and the database-engineer need no action. QA uses the fixture points listed in WP-003.
