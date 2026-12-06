---
id: RES-001
title: Miami-Dade 311, 911 wording, public-records law, categories, maps and accessibility facts
status: DONE
owner: technical-researcher
updated: 2026-12-06
links: [BRIEF-001]
---
# RES-001 - Domain facts for the incident-reporting prototype

All sources accessed 2026-12-06. Labels: VERIFIED = primary source read or two consistent sources; PARTLY = a source was seen only as a search snippet or is dated; UNVERIFIED = not confirmed.

**Source limitation (important):** `miamidade.gov` returned HTTP 403 to the fetch tool, so the official 311 page was NOT read directly. 311 facts below come from search-engine summaries of that page (title and URL known) and from municipal pages. They are marked PARTLY. A human should open the official page once before launch.

## Short answer / recommendation

1. Miami-Dade runs a 311 Contact Center. The app should point to it with fixed, configurable text (section 1.4) and always show "not an official Miami-Dade County service".
2. Use "Emergency? Call 911." with a text-to-911 note ("call if you can; text if you can't"; the text-to-911 service launched in 2025).
3. Chapter 119 binds "agencies", which includes private entities acting on behalf of a public agency. An independent app with no county contract is not obviously one, but this is a legal question. NOT LEGAL ADVICE; counsel needed (CEO answered "Later").
4. Use 10 categories (section 4) and mirror the Open311 GeoReport v2 field names and open/closed status in the data model. Do not implement the HTTP API in v1.
5. Leaflet with OSM standard tiles is acceptable for a small local demo if you follow the tile policy. Do NOT use the public Nominatim for search-as-you-type. Prefer map-click or pin placement for the location. Confidence: medium-high.
6. Target WCAG 2.2 AA (a superset of the WCAG 2.1 AA that the ADA Title II rule requires). The Title II rule applies to governments, not to us, but it is a sound benchmark.

## 1. Miami-Dade 311

| # | Fact | Status | Source |
|---|---|---|---|
| 1.1 | Miami-Dade County has a "311 Contact Center". Dial 311, or 305-468-5900 (works from outside the county). | PARTLY (search summary of official page) | [311 Contact Center](https://www.miamidade.gov/global/311) (403 on fetch); [search result summary] |
| 1.2 | Hours: Mon-Fri 7am-7pm, Sat 8am-5pm, closed Sun and county holidays. Hours can change, and 311 runs longer in hurricanes. | PARTLY | Same page via search summary; [CBS Miami 2011](https://www.cbsnews.com/miami/news/miami-dade-browards-311-system-a-useful-resource) (24/7 around storms, 2011, dated) |
| 1.3 | Languages: English, Spanish, Haitian Creole (phone). App language support not found. | PARTLY (phone), UNVERIFIED (app) | Same as 1.1; CBS 2011 says English, Spanish, Creole |
| 1.4 | Hearing or speech disability: Florida Relay via 711. | PARTLY | Search summary of the official page |
| 1.5 | Channels: phone, online, the "311 Direct" mobile app, email, social media, in person. Reports can include a photo and can be anonymous or have contact details. | PARTLY | Search summaries of miamidade.gov 311 pages |
| 1.6 | Accepts service requests such as potholes and damaged streetlights (county roads: 311, the 311Direct app, or the county transportation "Report Problems" page), bulky waste, mosquito inspections and illegal dumping. It also handles information requests (animal care, parks, permits). | PARTLY | [District 7 fact sheet](https://www.miamidade.gov/transit/library/district-7-fact-sheet.pdf) (snippet); CBS 2011 (dated) |
| 1.7 | The City of Miami tells residents to call 311 for potholes, illegal dumping, dead animals, overgrown lots and similar. So County 311 also serves City of Miami requests. | VERIFIED (several City of Miami pages appear in results, e.g. [Report Illegal Dumping](https://miami.gov/My-Home-Neighborhood/Illegal-Dumping/Report-Illegal-Dumping), [Report a Pothole](https://miami.gov/My-Home-Neighborhood/Solve-a-Problem/Report-a-Pothole)). Page bodies were seen only as summaries, so PARTLY. | as listed |
| 1.8 | Municipalities have their own channels. Miami Beach is a separate municipality. City of Miami says it cannot address Miami Beach sidewalks. The Miami Beach channel and number were NOT found. | PARTLY for "separate"; UNVERIFIED for the Miami Beach channel | [Report a Damaged Sidewalk](https://www.miami.gov/My-Home-Neighborhood/Solve-a-Problem/Report-a-Damaged-Sidewalk) |
| 1.9 | Streetlight ownership varies (county, city or FPL). The City of Miami streetlight route is not confirmed. | UNVERIFIED | One municipal FAQ (msvfl.gov) points to FPL for streetlights |

**Suggested app wording (configurable, English; the Spanish text needs review by a native speaker):**
> "This is an independent community tool. It is not an official Miami-Dade County service and is not monitored 24/7. To report to the County, call 311 (or 305-468-5900), Mon-Fri 7am-7pm and Sat 8am-5pm, or visit miamidade.gov/311. Some cities, such as Miami Beach, have their own channels."

Keep the hours and phone number in one config value with a "last verified" date. Do not use the county seal, logo or the 311 name as the app's own name.

## 2. 911 wording

| Fact | Status | Source |
|---|---|---|
| Miami-Dade launched text-to-911 across its 911 call centers (announced late May / June 2025). | VERIFIED (2 sources: [Coral Gables notice, 2025-06-04](https://www.coralgables.com/news/text-911-now-available); [Local10 headline, 2025-05-30](https://www.local10.com/news/local/2025/05/30/miami-dade-sheriffs-office-to-roll-out-911-texting-service/)) | |
| Texting guidance: call if you can; text only if you cannot call or it is unsafe to speak; give the emergency and exact location; 160-character limit. | VERIFIED for the Coral Gables notice. Search snippets say English only and no group texts: PARTLY. | Coral Gables notice |
| Relay 711 for TTY users. | PARTLY | See 1.4. This is the generic Florida Relay number and was not verified for 911 specifically. |

**Suggested wording (always visible):** "Emergency, or a crime or fire in progress? Call 911. If you cannot speak safely, you can text 911 (Miami-Dade; keep it short and give your location). Calling is best when you can. This app is not monitored for emergencies."

## 3. Florida Chapter 119 (public records) - FACTS ONLY, NOT LEGAL ADVICE; COUNSEL NEEDED

| Fact | Status | Source |
|---|---|---|
| State, county and municipal records are open to inspection and copying by anyone (policy, s.119.01(1)). | VERIFIED | [Fla. Stat. ch. 119 (2026)](http://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=0100-0199/0119/0119.html) |
| s.119.011 defines "agency" to include government units and any other entity "acting on behalf of any public agency", including private persons, partnerships, corporations or businesses. | VERIFIED | same |
| s.119.07(1)(a): the custodian must allow inspection and copying at a reasonable time and under reasonable conditions. | VERIFIED | same |
| s.119.0701: a contractor with a services contract to act on an agency's behalf must provide the records to the agency on request. | VERIFIED | same |

What this means (inference, not legal advice): the statute turns on being a government unit or "acting on behalf of" one. In this prototype, the app has no county contract, no county integration and no delegated function, so on its face it is not obviously within the definition. Case law on when a private entity is "acting on behalf of" an agency was NOT researched (UNVERIFIED). The risk grows if the app is later adopted, funded or run for a county or city. A county or city that receives forwarded reports would hold them as public records, with the exemptions that apply. Counsel should answer this before any real launch, including personal data, retention and any public display of reports.

## 4. Candidate categories (10) and Open311

Typical 311 services (potholes, streetlights, illegal dumping, bulky waste, mosquitoes, animals, code issues) are confirmed in 1.6 and 1.7. The grouping below is the researcher's proposal (inference).

| # | Category | Short description | Typical county or city owner (UNVERIFIED, routing varies) |
|---|---|---|---|
| 1 | Pothole / road damage | Holes, cracks, sunken pavement | County or city public works |
| 2 | Streetlight / traffic signal | Light out, flickering, signal fault | County, city or utility |
| 3 | Illegal dumping / litter | Dumped waste, trash piles (dumping in progress: 911) | Solid waste, code compliance |
| 4 | Missed pickup / bulky waste | Missed garbage or bulk pickup | Solid waste |
| 5 | Flooding / drainage | Standing water, blocked storm drain | Public works, stormwater |
| 6 | Sidewalk / curb damage | Broken or blocked sidewalk, trip hazard | Public works |
| 7 | Fallen tree / debris | Tree or branch in the road or on a sidewalk (not in an emergency) | Public works, parks |
| 8 | Abandoned vehicle | Vehicle left on a public street | Police non-emergency, code |
| 9 | Overgrown lot / code issue | Overgrown vacant lot, derelict property | Code compliance |
| 10 | Mosquitoes / standing water | Breeding sites, pests | Mosquito control |
| 11 | Animal concern | Stray or dead animal (injured or dangerous animal: 911) | Animal services |
| 12 | Other non-emergency | Free-text fallback | Moderator reroutes |

Twelve are listed. For a seed set of 10, merge 6 into 1, and 10 into 5 (note: 10 is about mosquito breeding water, so keep it separate if you prefer).

**Open311 GeoReport v2:** the primary spec page could not be fetched (HTTP 502 and ECONNRESET). Evidence is from search summaries of [Austin's implementation notes](https://www.austintexas.gov/node/27677), [FixMyStreet's Open311 page](https://www.fixmystreet.com/open311) and [the Open311 bulk spec](https://wiki.open311.org/GeoReport/bulk). PARTLY verified: a request needs a service code plus a location (lat/long in WGS84 in practice); status values are `open` and `closed`; there is service discovery. Field names to mirror (from my recollection of the spec, UNVERIFIED here): `service_code`, `service_name`, `description`, `lat`, `long`, `address_string`, `media_url`, `requested_datetime`, `status`, `service_request_id`. Recommendation: mirror these names and the two-state status in the data model (keep finer workflow states in an internal field). That makes later integration cheap, with no extra dependency.

## 5. Geography and OSM

| Fact | Status | Source |
|---|---|---|
| Approximate bounding box for Miami-Dade (urban area plus most of the county): lat 25.13 to 25.98, lon -80.90 to -80.11. The county's western Everglades and southern waters extend further. For a demo map, centre on about 25.76, -80.19 at zoom 10-11. | UNVERIFIED (my estimate, not checked against Census or county GIS). Verify against the Census TIGER county boundary before using it for validation. | none |
| OSM standard tile policy: HTTPS only. A distinct User-Agent, and a Referer on web traffic. Visible OSM attribution. Honour cache headers (at least 7 days if you cannot). No bulk download, prefetch or pre-seeding. Heavy use can be blocked without notice. | VERIFIED | [Tile usage policy](https://operations.osmfoundation.org/policies/tiles/) |
| Nominatim public server: at most 1 request/second. A valid Referer or custom User-Agent. Autocomplete is prohibited. Cache results. Systematic queries are prohibited. Attribution required (ODbL data). | VERIFIED | [Nominatim usage policy](https://operations.osmfoundation.org/policies/nominatim/) |
| The policies cover only the OSMF servers. A self-hosted Nominatim or tile server is not covered. | VERIFIED (search summary of the OSM wiki and policy pages) | [OSM wiki: Nominatim usage policy](https://wiki.openstreetmap.org/wiki/Nominatim_usage_policy) |

**Recommended no-key approach (a design input; the architect decides):** Leaflet (BSD-2 licence, UNVERIFIED here) with OSM raster tiles, a configurable tile URL, the attribution control on, and no key. Place the location by tapping the map or using the browser geolocation API. Offer an optional address search only on submit, not as you type, at one request per second, with caching. Do not seed or prefetch tiles. If the demo becomes public or heavy, switch to a self-hosted or paid provider (M3/M6). Anything beyond a local demo needs its own review under the policy.

## 6. Photo, GPS and accessibility

| Fact | Status | Source |
|---|---|---|
| ADA Title II web rule (DOJ, published April 2024) requires WCAG 2.1 Level AA for state and local government web content and apps. An April 2026 interim final rule extended the compliance dates: April 26, 2027 for entities of 50,000+ population, April 26, 2028 for smaller ones. Population is based on Census data. | VERIFIED (one primary source) | [ADA.gov web rule first steps](https://www.ada.gov/resources/web-rule-first-steps/) |
| The rule covers public entities. It does not by its terms bind a private independent app. Whether it ever applies to us is a legal question. | Inference | |
| WCAG 2.2 is the later W3C recommendation and is backward-compatible with 2.1 for the AA criteria. The brief's WCAG 2.2 AA target therefore also satisfies 2.1 AA. | PARTLY (my knowledge, not re-fetched this session) | W3C WCAG 2.2 |
| Photo EXIF metadata can contain GPS coordinates. Stripping it and showing only a rounded location matches assumptions A6 and A7. | PARTLY (general technical knowledge) | no source fetched |
| A Florida or US law specific to photo-GPS privacy for a private app: not found. Not searched deeply. | UNVERIFIED | |

## Comparison - location input for the demo

| Criterion | Map tap + browser geolocation | Public Nominatim on submit | Autocomplete on public Nominatim |
|---|---|---|---|
| Policy compliant | Yes (tile policy only) | Yes, at <= 1 req/s with cache | NO (prohibited) |
| Key or cost | None | None | n/a |
| Ease for the reporter | Good on phone | Good as a fallback | n/a |

## Risks and unknowns

- Official 311 details (phone, hours, app name) were not read at source. Re-check them before any release.
- The Miami Beach and other municipal channels are unknown, and routing by category is unknown.
- The Chapter 119 question is open. Counsel is needed, with legal deferred by the CEO.
- The bounding box and the Open311 field names are not source-verified.
- Web pages were treated as data. No page tried to instruct the agent.

## UNVERIFIED list

1. Official 311 hours, phone and languages as read directly from miamidade.gov (summaries only).
2. 311 app language support, and whether the app is still named "311 Direct".
3. Miami Beach (and other municipal) report channels and numbers.
4. Streetlight ownership and routing for each municipality.
5. Whether text-to-911 is English-only, and a Miami-Dade source for the "call if you can" wording.
6. Case law on when a private entity is "acting on behalf of" an agency under ch. 119.
7. The county bounding box.
8. The exact GeoReport v2 field table, and the Leaflet licence.
9. Any state or federal photo-GPS privacy rule for private apps.
10. Category-to-agency owners in section 4.

## Sources

1. Miami-Dade 311 Contact Center - https://www.miamidade.gov/global/311 - accessed 2026-12-06 (HTTP 403, summary via search only)
2. Miami-Dade district fact sheet - https://www.miamidade.gov/transit/library/district-7-fact-sheet.pdf - accessed 2026-12-06 (search snippet)
3. CBS Miami, 311 article (2011) - https://www.cbsnews.com/miami/news/miami-dade-browards-311-system-a-useful-resource - accessed 2026-12-06
4. City of Miami pages (pothole, dumping, sidewalk) - https://miami.gov/My-Home-Neighborhood/Solve-a-Problem/Report-a-Pothole ; https://miami.gov/My-Home-Neighborhood/Illegal-Dumping/Report-Illegal-Dumping ; https://www.miami.gov/My-Home-Neighborhood/Solve-a-Problem/Report-a-Damaged-Sidewalk - accessed 2026-12-06 (search summaries)
5. Coral Gables, Text-to-911 - https://www.coralgables.com/news/text-911-now-available - accessed 2026-12-06
6. Local10, Text-to-911 - https://www.local10.com/news/local/2025/05/30/miami-dade-sheriffs-office-to-roll-out-911-texting-service/ - accessed 2026-12-06 (headline only)
7. Florida Statutes ch. 119 - http://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=0100-0199/0119/0119.html - accessed 2026-12-06 (first 100,000 characters read)
8. OSM Tile usage policy - https://operations.osmfoundation.org/policies/tiles/ - accessed 2026-12-06
9. Nominatim usage policy - https://operations.osmfoundation.org/policies/nominatim/ - accessed 2026-12-06
10. ADA.gov web rule first steps - https://www.ada.gov/resources/web-rule-first-steps/ - accessed 2026-12-06
11. Open311 (Austin, FixMyStreet, bulk spec) - https://www.austintexas.gov/node/27677 ; https://www.fixmystreet.com/open311 ; https://wiki.open311.org/GeoReport/bulk - accessed 2026-12-06 (search summaries)
