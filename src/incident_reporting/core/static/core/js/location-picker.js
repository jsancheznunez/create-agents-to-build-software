/* Location picker for report step 2 (WP-006, ADR-009, STORY-005, STORY-006).
   Progressive enhancement: without this file (or without Leaflet or tiles) the typed location
   field stays open and the report can still be sent. Text goes into the page through textContent
   only, and every message arrives translated in data-* attributes (SR-132). */
(function () {
  "use strict";

  var root = document.querySelector("[data-location-picker]");
  if (!root) {
    return;
  }
  var form = root.closest("form");
  var field = function (name) {
    return form.querySelector('input[name="' + name + '"]');
  };
  var latInput = field("lat");
  var lngInput = field("lng");
  var sourceInput = field("location_source");
  var statusLine = document.getElementById("point-status");
  var removeButton = root.querySelector('[data-action="remove"]');
  var placeButton = root.querySelector('[data-action="place"]');
  var locateButton = root.querySelector('[data-action="locate"]');
  var mapElement = root.querySelector(".map");
  var mapMessage = form.querySelector('[data-role="map-message"]');
  var details = document.getElementById("location-text");
  var textArea = document.getElementById("id_location_text");
  var text = function (name) {
    return root.getAttribute("data-msg-" + name) || "";
  };

  function showMessage(message) {
    mapMessage.textContent = message;
    mapMessage.hidden = !message;
  }

  function mapUnavailable() {
    // Leaflet or the tiles are missing: keep the typed field open (STORY-006 AC5).
    showMessage(text("map-fail"));
    root.hidden = true;
    if (details) {
      details.open = true;
    }
  }

  if (!window.IncidentMap || !window.L) {
    mapUnavailable();
    return;
  }
  root.hidden = false; // Leaflet needs a visible container to measure its size
  var map = window.IncidentMap.create(mapElement);
  if (!map) {
    mapUnavailable();
    return;
  }

  var marker = null;
  var tilesFailed = false;
  map.eachLayer(function (layer) {
    if (layer instanceof window.L.TileLayer) {
      layer.on("tileerror", function () {
        if (!tilesFailed) {
          tilesFailed = true;
          mapUnavailable();
        }
      });
    }
  });

  function setStatus(message) {
    statusLine.textContent = message;
  }

  function setPoint(lat, lng, source) {
    latInput.value = lat.toFixed(6);
    lngInput.value = lng.toFixed(6);
    sourceInput.value = source;
    if (marker) {
      marker.setLatLng([lat, lng]);
    } else {
      marker = window.L.marker([lat, lng], { alt: "", keyboard: false, interactive: false }).addTo(map);
    }
    setStatus(source === "device" ? text("device") : text("set"));
    removeButton.hidden = false;
  }

  function clearPoint() {
    latInput.value = "";
    lngInput.value = "";
    sourceInput.value = "";
    if (marker) {
      marker.remove();
      marker = null;
    }
    setStatus(text("none"));
    removeButton.hidden = true;
  }

  map.on("click", function (event) {
    setPoint(event.latlng.lat, event.latlng.lng, "map");
  });

  placeButton.addEventListener("click", function () {
    var centre = map.getCenter();
    setPoint(centre.lat, centre.lng, "keyboard");
  });

  removeButton.addEventListener("click", clearPoint);

  locateButton.addEventListener("click", function () {
    if (!navigator.geolocation) {
      setStatus(text("geo-error"));
      return;
    }
    setStatus(text("busy"));
    navigator.geolocation.getCurrentPosition(
      function (position) {
        setPoint(position.coords.latitude, position.coords.longitude, "device");
        map.setView([position.coords.latitude, position.coords.longitude], 16);
      },
      function () {
        setStatus(text("geo-error"));
      },
      { timeout: 10000 }
    );
  });

  // A point entered before (Back, language switch, a validation error) is shown again.
  var lat = parseFloat(latInput.value);
  var lng = parseFloat(lngInput.value);
  if (!isNaN(lat) && !isNaN(lng)) {
    setPoint(lat, lng, sourceInput.value === "device" ? "device" : "map");
    map.setView([lat, lng], 15);
  }

  // The map works: fold the typed field away unless it has text or an error to show.
  if (details && textArea && textArea.value === "" && !details.querySelector(".field--error")) {
    details.open = false;
  }
})();
