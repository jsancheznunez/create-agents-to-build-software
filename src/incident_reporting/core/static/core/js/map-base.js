/* Shared Leaflet setup for the location picker (WP-006) and the browse map (WP-009).
   Configuration arrives through data-* attributes on the map element (SR-132). Popups are DOM
   nodes built with textContent, never markup strings (SR-132). */
(function () {
  "use strict";

  function reducedMotion() {
    return window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  }

  function createMap(element) {
    if (!window.L) {
      return null;
    }
    var animate = !reducedMotion();
    var map = window.L.map(element, {
      center: JSON.parse(element.getAttribute("data-center") || "[25.76, -80.19]"),
      zoom: parseInt(element.getAttribute("data-zoom") || "11", 10),
      zoomAnimation: animate,
      markerZoomAnimation: animate,
      fadeAnimation: animate,
    });
    window.L.tileLayer(element.getAttribute("data-tile-url"), {
      attribution: element.getAttribute("data-attribution") || "",
      maxZoom: 19,
    }).addTo(map);
    return map;
  }

  function popupNode(text) {
    var node = document.createElement("p");
    node.textContent = text;
    return node;
  }

  window.IncidentMap = { create: createMap, popupNode: popupNode };
})();
