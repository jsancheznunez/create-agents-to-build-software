/* The small map on the public report page (WP-009, STORY-016): one marker at the rounded point.
   The text position under the map is the always-available equivalent. */
(function () {
  "use strict";

  var element = document.getElementById("report-map");
  if (!element || !window.IncidentMap) {
    return;
  }
  var message = document.querySelector("[data-role='map-message']");
  var lat = parseFloat(element.getAttribute("data-lat"));
  var lng = parseFloat(element.getAttribute("data-lng"));
  var map = Number.isFinite(lat) && Number.isFinite(lng) ? window.IncidentMap.create(element) : null;
  if (!map) {
    return;
  }
  map.setView([lat, lng], 16);
  window.L.marker([lat, lng], { keyboard: false, interactive: false }).addTo(map);
  if (message) {
    message.hidden = true;
  }
})();
