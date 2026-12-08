---
id: ADR-009
title: Maps with vendored Leaflet and OSM tiles, capped markers, no geocoder, ~100 m rounding
status: PROPOSED
owner: software-architect
updated: 2026-12-08
links: [ARCH-001, ADR-002, ADR-010, STORY-005, STORY-006, STORY-014, STORY-016, STORY-036, REQ-102, REQ-123, REQ-133, REQ-153, UQ-05, ISS-004, RES-001]
---
# ADR-009: Maps with vendored Leaflet and OSM tiles, capped markers, no geocoder, ~100 m rounding

Approval type: **M3** (Leaflet library; OSM tiles are already covered by CEO decision D7). PROPOSED until the CEO approves the design.

## Context

- D7: free and open source, OpenStreetMap. The OSM tile policy applies: visible attribution, no bulk download or pre-seeding, a configurable tile source (REQ-153, RES-001 VERIFIED).
- Keyboard map use: move with the arrow keys, then "Place point here" (REQ-102, STORY-005 AC4). The map is always optional (REQ-103, REQ-155).
- Browse map with up to 1,000 published reports stays usable (REQ-133).
- **PM decisions:** no marker-cluster plugin; cap the markers (suggested 200); the list stays complete (UQ-05, ui-spec DEC-13, `browse.map.capped`). No geocoder: the reporter places a pin or uses geolocation; STORY-036 is not built (ISS-004).
- Public location rounded to about 100 m, within 150 m of the exact point, the same every time (REQ-123, BR-03).

## Options considered

Map library:

| Option | Pros | Cons |
|---|---|---|
| A Leaflet 1.9.4, vendored | Small (about 40 KB gzipped JS), raster OSM tiles, keyboard pan and zoom built in, BSD-2 | Development of 2.x is ongoing; 1.9.4 is the stable line |
| B MapLibre GL JS | Vector maps, smooth | WebGL, about 5x larger, needs a vector tile source (none free without a key or self-hosting) |
| C OpenLayers | Very complete | Larger, steeper API, more for agents to get wrong |

Many markers:

| Option | Pros | Cons |
|---|---|---|
| A Plain circle markers on Leaflet's canvas renderer, capped at the N newest matching reports, with a notice; the list is complete | No new dependency. Simple. Honest notice | Overlapping markers at busy points |
| B `Leaflet.markercluster` plugin | Nice grouping | New dependency. **Rejected by the PM** (UQ-05) |
| C Server-side grid aggregation | Scales | More code and a second representation to test |

Location search: **A none (PM decision)**; B public Nominatim (M3, 1 request/s policy); C self-hosted geocoder (heavy). Not built.

Rounding:

| Option | Pros | Cons |
|---|---|---|
| A Round lat and lng to 3 decimals (0.001 degree grid, `ROUND_HALF_EVEN` on `Decimal`) | Deterministic, stable, simple to test. Worst case at 25.8 N: 55.6 m north-south and 50.1 m east-west, 74.8 m diagonal, under 150 m | A regular grid can stack nearby reports on one point |
| B Random jitter | Hides grid | Not stable: breaks REQ-123 |
| C Geohash cell centre | Standard | Cell sizes are not about 100 m at useful precisions |

## Decision

We will use **Leaflet 1.9.4 vendored, capped markers (option A), no geocoder, and 3-decimal rounding**.

- Leaflet files are copied into `core/static/vendor/leaflet-1.9.4/` with `LICENSE` and a recorded SHA-256 (WP-001). No CDN at runtime.
- `core/static/core/js/map-base.js` (WP-001) creates every map: tile URL and attribution from `data-*` attributes (from `MAP_TILE_URL` and `MAP_TILE_ATTRIBUTION`); the attribution control is always on; animations are off under `prefers-reduced-motion`; no tile prefetching or caching code.
- **Marker cap:** `MAP_MARKER_CAP`, default **200**, allowed range 50 to 1,000. `GET /api/v1/public/map-points` returns at most that many of the newest matching published reports, plus `total` and `capped`. When capped, the page shows `browse.map.capped`. Markers are `L.circleMarker` on `L.canvas()`, one per report, not in the tab order (DEC-03). Popups are built with `textContent`. The paginated list (20 per page) is the complete equivalent (STORY-014 AC4).
- Why 200: it keeps the JSON payload around 30 KB and the map readable on a 320 px phone, and covers all open demo reports (about 40). The full 1,000-report performance dataset still renders fine if the cap is raised.
- **Location picker** (`core/static/core/js/location-picker.js`, WP-006): tap or click places or moves a single point; "Place point here" places it at the centre (keyboard); "Use my location" uses `navigator.geolocation` with a 10 s timeout; values go into hidden `lat` and `lng` inputs. It is reused on the staff "Set location" form (WP-013).
- **Rounding:** `geo.round_public(lat, lng)` (WP-003). It is computed whenever the exact point is set or changed and stored in `public_lat` and `public_lng` (data-model 4.4). Public responses read only these columns.
- CSP `img-src` includes the tile host taken from `MAP_TILE_URL`. Map pages use `Referrer-Policy: strict-origin-when-cross-origin`, because the OSM policy expects a Referer.

## Consequences

- Positive: no new dependency beyond Leaflet; the map stays fast; nothing personal reaches the map.
- Negative: the map does not show every report when more than 200 match. The notice and the complete list cover this, and the value is configurable.
- Negative: reports near each other can share one rounded point and overlap. Acceptable: the list is complete.
- Negative: no address search. Reporters without a usable map type the location (STORY-006). STORY-036 stays unbuilt and is listed in the final report.
- Negative: the OSM tile server may throttle demo traffic (risk R3). `MAP_TILE_URL` can point elsewhere; a new tile service would need an M3 approval.
- Follow-up: CHANGE REQUEST for the business-analyst, already logged in status.md: REQ-133 and STORY-014 AC1 still say "clustered/groups of markers"; align them to "capped markers, list is complete".
