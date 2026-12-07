(function () {
  var config = window.youthMappersLanguages;
  if (!config || config.languages.length < 2) return;

  var menu = document.createElement("nav");
  menu.className = "ym-language-switcher";
  menu.setAttribute("aria-label", "Languages");
  var label = document.createElement("label");
  label.textContent = "Language";
  label.htmlFor = "ym-language-select";
  menu.appendChild(label);

  var select = document.createElement("select");
  select.id = "ym-language-select";
  menu.appendChild(select);

  config.languages.forEach(function (language) {
    var option = document.createElement("option");
    option.textContent = language.label;
    option.lang = language.code;
    option.value = language.code;
    select.appendChild(option);
  });

  function currentPath() {
    var path = location.pathname.replace(/index\.html$/, "");
    return path.endsWith("/") ? path : path + "/";
  }

  function update() {
    var header = document.querySelector(".myst-top-nav-bar");
    if (header && menu.parentNode !== header) header.appendChild(menu);

    var path = currentPath();
    var links = config.routes[path];
    menu.hidden = !links;
    if (!links) return;
    var contentLanguage = config.contentLanguages[path];
    if (document.documentElement.lang !== contentLanguage) {
      document.documentElement.lang = contentLanguage;
    }
    config.languages.forEach(function (language) {
      if (links[language.code] === path && select.value !== language.code) {
        select.value = language.code;
      }
    });
  }

  select.addEventListener("change", function () {
    var links = config.routes[currentPath()];
    if (links && links[select.value]) location.assign(links[select.value]);
  });
  update();
  document.addEventListener("pointerover", update);
  document.addEventListener("focusin", update);
  window.addEventListener("popstate", update);
  new MutationObserver(update).observe(document.documentElement, { childList: true, subtree: true });
  new MutationObserver(update).observe(document.documentElement, {
    attributes: true, attributeFilter: ["lang"]
  });
})();
