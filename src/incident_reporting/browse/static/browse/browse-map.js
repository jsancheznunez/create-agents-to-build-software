/* The browse map (WP-009, STORY-014, REQ-133).
   Loads the capped marker list from the map-points API and shows one popup per marker.
   Popups are DOM nodes filled with textContent, never markup strings (SR-132).
   The list under the map has every report, so markers are not in the tab order (ui-spec DEC-03). */
(function () {
  "use strict";

  var element = document.getElementById("browse-map");
  if (!element || !window.IncidentMap) {
    return;
  }
  var message = document.querySelector("[data-role='map-message']");
  var REPORT_PATH = /^\/reports\/[2-9A-HJ-NP-Z]{10}$/;

  function say(text) {
    if (message) {
      message.textContent = text;
      message.hidden = !text;
    }
  }

  function fail() {
    say(element.getAttribute("data-text-fail") || "");
  }

  function popupFor(point) {
    var box = document.createElement("div");
    var title = document.createElement("p");
    title.textContent = point.category;
    var status = document.createElement("p");
    status.textContent = point.statusLabel;
    box.appendChild(title);
    box.appendChild(status);
    if (REPORT_PATH.test(point.url)) {
      var line = document.createElement("p");
      var link = document.createElement("a");
      link.setAttribute("href", point.url);
      link.textContent = element.getAttribute("data-text-view") || "";
      line.appendChild(link);
      box.appendChild(line);
    }
    return box;
  }

  function addPoints(map, points) {
    var bounds = [];
    points.forEach(function (point) {
      if (typeof point.lat !== "number" || typeof point.lng !== "number") {
        return;
      }
      var marker = window.L.marker([point.lat, point.lng], { keyboard: false });
      marker.bindPopup(popupFor(point));
      marker.addTo(map);
      bounds.push([point.lat, point.lng]);
    });
    if (bounds.length) {
      map.fitBounds(bounds, { padding: [24, 24], maxZoom: 15 });
    }
  }

  var map = window.IncidentMap.create(element);
  if (!map) {
    fail();
    return;
  }
  var query = element.getAttribute("data-api-query");
  var url = element.getAttribute("data-api-url") + (query ? "?" + query : "");
  fetch(url, { credentials: "same-origin", headers: { Accept: "application/json" } })
    .then(function (response) {
      if (!response.ok) {
        throw new Error("map-points " + response.status);
      }
      return response.json();
    })
    .then(function (data) {
      addPoints(map, data.points || []);
      say("");
    })
    .catch(fail);
})();
