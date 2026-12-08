# Vendored Leaflet 1.9.4 (STUB)

The files `leaflet.js`, `leaflet.css`, `images/` and `LICENSE` (BSD-2-Clause) are NOT present yet.
The sandbox that built WP-001 refused the download (`curl` to registry.npmjs.org needed approval).

To finish (SR-153), from a machine with network access:

1. Download `https://registry.npmjs.org/leaflet/-/leaflet-1.9.4.tgz` and unpack it.
2. Copy `dist/leaflet.js`, `dist/leaflet.css`, `dist/images/*` and `LICENSE` into this directory.
3. Record `sha256sum` of `leaflet.js` and `leaflet.css` in `SHA256SUMS` here.

Pages that need a map load `leaflet.js` only when it exists; without it they show the typed
location alternative (the map is a progressive enhancement, ui-spec section 4).
