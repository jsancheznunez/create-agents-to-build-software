/* Progressive enhancement (ui-spec section 4). Every page works without this file.
   Text goes into the page through textContent only (SR-132). */
(function () {
  "use strict";

  // Focus the error summary so screen readers announce it.
  var summary = document.querySelector("[data-focus-on-load]");
  if (summary) {
    summary.focus();
  }

  // Live character counters: <textarea data-counter="id"> and <p id="id" data-template="{n} of {max}">.
  document.querySelectorAll("textarea[data-counter]").forEach(function (area) {
    var target = document.getElementById(area.getAttribute("data-counter"));
    if (!target) {
      return;
    }
    var template = target.getAttribute("data-template") || "{n} of {max}";
    var max = area.getAttribute("maxlength") || "";
    var update = function () {
      target.textContent = template.replace("{n}", String(area.value.length)).replace("{max}", max);
    };
    area.addEventListener("input", update);
    update();
  });

  // Copy button: <button data-copy-from="id" data-copied-label="Copied">.
  document.querySelectorAll("button[data-copy-from]").forEach(function (button) {
    button.addEventListener("click", function () {
      var source = document.getElementById(button.getAttribute("data-copy-from"));
      if (!source || !navigator.clipboard) {
        return;
      }
      var original = button.textContent;
      navigator.clipboard.writeText(source.textContent.trim()).then(function () {
        button.textContent = button.getAttribute("data-copied-label") || original;
        window.setTimeout(function () {
          button.textContent = original;
        }, 3000);
      });
    });
  });

  // Disable on submit: a second press is ignored, the button stays in the tab order.
  document.querySelectorAll("form").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      if (form.getAttribute("data-submitting") === "true") {
        event.preventDefault();
        return;
      }
      form.setAttribute("data-submitting", "true");
      form.querySelectorAll("button[data-busy-label]").forEach(function (button) {
        button.textContent = button.getAttribute("data-busy-label");
        button.setAttribute("aria-disabled", "true");
      });
    });
  });
})();
