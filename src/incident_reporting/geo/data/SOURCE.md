# Service-area boundary: source record (ADR-010)

| Item | Value |
|---|---|
| File | `miami_dade.geojson` |
| Intended source | US Census Bureau cartographic boundary file, counties, 1:500,000 (public domain), Miami-Dade = state FIPS 12, county 086 |
| **Actual content** | **A hand-traced approximate polygon** (`"approximate": true` in the file). It is the ADR-010 risk R2 fallback |
| Why | The build environment could not download the Census file (network downloads were refused during WP-003). Nothing was fetched, so there is no download date and no SHA-256 to record |
| Accuracy | Roughly 1 to 3 km at the edges (west and south edges in the Everglades and Biscayne Bay are the least accurate). Downtown Miami, Miami Beach, Hialeah, Coral Gables, Homestead and Florida City are well inside. Fort Lauderdale, Key Largo and Naples are outside. Moderators remain the final check (BR-04) |
| Tolerance | Not applicable (hand-traced, 25 vertices) |
| Start-up | `incident_reporting.geo` logs a warning once while the polygon is flagged approximate |

## How to replace it with the real boundary (closes R2)

1. Download `cb_<year>_us_county_500k.kml` (or the zip) from the Census Bureau "Cartographic Boundary Files" page, in a new empty directory.
2. Record the URL, the vintage, today's date and the file's SHA-256 in the table above.
3. Run `python -m incident_reporting.geo.tools.build_boundary <file.kml> src/incident_reporting/geo/data/miami_dade.geojson --tolerance 0.0005`.
4. Check that `"approximate"` is absent from the new file and that `tests/unit/geo` still pass (the fixture points are the same).
