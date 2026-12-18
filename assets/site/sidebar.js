(function () {
  var lastAttempt = new WeakMap();

  function expandSidebar() {
    var buttons = document.querySelectorAll(".myst-toc > div > .myst-toc-item > button[aria-controls]");
    if (!buttons.length) return;

    buttons.forEach(function (button) {
      if (button.getAttribute("aria-expanded") === "true") {
        lastAttempt.delete(button);
      } else if (button.getAttribute("aria-expanded") === "false" &&
                 (!lastAttempt.has(button) || Date.now() - lastAttempt.get(button) >= 500)) {
        lastAttempt.set(button, Date.now());
        button.click();
      }
    });
    var allOpen = Array.prototype.every.call(buttons, function (button) {
      return button.getAttribute("aria-expanded") === "true";
    });
    document.documentElement.classList.toggle("ym-fixed-toc", allOpen);
  }

  expandSidebar();
  window.addEventListener("load", expandSidebar);
  window.setInterval(expandSidebar, 500);
  new MutationObserver(expandSidebar).observe(document.documentElement, {
    childList: true,
    subtree: true,
    attributes: true,
    attributeFilter: ["aria-expanded"]
  });
})();
