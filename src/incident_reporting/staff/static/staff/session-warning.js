/* Staff session warning (REQ-105, SR-041, SR-053). Shows a warning shortly before the idle limit
   and lets the person extend the session with one button. The CSRF token comes from a hidden input
   in the page, never from the cookie jar. Text goes into the page through textContent only. */
(function () {
  "use strict";

  var box = document.getElementById("session-warning");
  var button = document.getElementById("session-extend");
  if (!box || !button) {
    return;
  }
  var idleMs = Number(box.getAttribute("data-idle-seconds")) * 1000;
  var warnMs = Number(box.getAttribute("data-warn-seconds")) * 1000;
  var extendUrl = box.getAttribute("data-extend-url");
  var signInUrl = box.getAttribute("data-sign-in-url");
  var token = box.querySelector("input[name=csrfmiddlewaretoken]").value;
  var warnTimer = null;
  var endTimer = null;

  function schedule() {
    window.clearTimeout(warnTimer);
    window.clearTimeout(endTimer);
    warnTimer = window.setTimeout(function () {
      box.hidden = false;
      button.focus();
    }, Math.max(idleMs - warnMs, 0));
    endTimer = window.setTimeout(function () {
      var text = box.querySelector("p");
      text.textContent = "Your session has ended. Reload the page to sign in again.";
      button.hidden = true;
    }, idleMs);
  }

  button.addEventListener("click", function () {
    button.setAttribute("aria-disabled", "true");
    window.fetch(extendUrl, {
      method: "POST",
      credentials: "same-origin",
      headers: { "X-CSRFToken": token },
    }).then(function (response) {
      button.removeAttribute("aria-disabled");
      if (response.status === 204) {
        box.hidden = true;
        schedule();
      } else {
        window.location.assign(signInUrl);
      }
    }).catch(function () {
      button.removeAttribute("aria-disabled");
    });
  });

  schedule();
})();
