/* Review step: disable the submit button after the first press (STORY-010 AC5).
   The server also accepts a repeat of the same submission only once. */
(function () {
  "use strict";
  var form = document.querySelector("form[data-submit-guard]");
  if (!form) { return; }
  form.addEventListener("submit", function (event) {
    var button = form.querySelector("button[type=submit]");
    if (form.getAttribute("data-submitting") === "1") {
      event.preventDefault();
      return;
    }
    form.setAttribute("data-submitting", "1");
    if (button) {
      var label = button.getAttribute("data-busy-label");
      if (label) { button.textContent = label; }
      button.setAttribute("aria-disabled", "true");
    }
  });
})();
