(function () {
  var originalLabels = new WeakMap();

  function updateOutline() {
    document.querySelectorAll(".myst-outline a[href^='#']").forEach(function (link) {
      var id;
      try {
        id = decodeURIComponent(link.getAttribute("href").slice(1));
      } catch (error) {
        id = "";
      }
      var heading = document.getElementById(id);
      var text = heading && heading.querySelector(":scope > .heading-text");
      var number = text && text.previousElementSibling;
      var value = number && number.classList.contains("select-none") ? number.textContent.trim() : "";
      if (value) {
        if (!originalLabels.has(link)) originalLabels.set(link, link.getAttribute("aria-label"));
        link.setAttribute("data-ym-section-number", value);
        link.setAttribute("aria-label", value + " " + link.textContent.trim());
      } else {
        link.removeAttribute("data-ym-section-number");
        if (originalLabels.has(link)) {
          var label = originalLabels.get(link);
          if (label === null) link.removeAttribute("aria-label");
          else link.setAttribute("aria-label", label);
          originalLabels.delete(link);
        }
      }
    });
  }

  updateOutline();
  window.addEventListener("load", updateOutline);
  new MutationObserver(updateOutline).observe(document.documentElement, {
    childList: true,
    subtree: true,
    attributes: true,
    attributeFilter: ["href"]
  });
})();
