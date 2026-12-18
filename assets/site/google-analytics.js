// Google Analytics 4 (G-J1EHVT3TZF) with Consent Mode v2.
// Loaded by the multilingual static-site build rather than the theme's
// analytics setting, so the existing consent behavior is preserved.
//
// Behaviour:
// - EU/EEA, UK and Switzerland: analytics is OFF until the visitor accepts
//   (Google applies this by IP location via the `region` list below).
// - Everywhere else: analytics is ON by default.
// - Ad storage is always denied (the site does not use ads).
// - A banner asks for consent if the browser timezone is in Europe. Choices are
//   stored in localStorage; a "Cookie settings" link reopens it.
(function () {
  var GA_ID = "G-J1EHVT3TZF";
  var STORAGE_KEY = "ym-analytics-consent"; // "granted" | "denied"

  // EU 27 + EEA (IS, LI, NO) + UK + CH
  var CONSENT_REGIONS = [
    "AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR",
    "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL", "PT", "RO", "SK",
    "SI", "ES", "SE", "IS", "LI", "NO", "GB", "CH"
  ];

  window.dataLayer = window.dataLayer || [];
  window.gtag = function () { window.dataLayer.push(arguments); };
  var gtag = window.gtag;

  var adsDenied = { ad_storage: "denied", ad_user_data: "denied", ad_personalization: "denied" };
  gtag("consent", "default", Object.assign({ analytics_storage: "granted" }, adsDenied));
  gtag("consent", "default", Object.assign({ analytics_storage: "denied", region: CONSENT_REGIONS }, adsDenied));

  function getChoice() {
    try { return localStorage.getItem(STORAGE_KEY); } catch (e) { return null; }
  }
  function setChoice(value) {
    try { localStorage.setItem(STORAGE_KEY, value); } catch (e) { /* private mode */ }
    gtag("consent", "update", { analytics_storage: value });
  }

  var stored = getChoice();
  if (stored === "granted" || stored === "denied") {
    gtag("consent", "update", { analytics_storage: stored });
  }

  gtag("js", new Date());
  gtag("config", GA_ID);

  var s = document.createElement("script");
  s.async = true;
  s.src = "https://www.googletagmanager.com/gtag/js?id=" + GA_ID;
  document.head.appendChild(s);

  // ---- Consent banner -------------------------------------------------------
  function inEuropeTimezone() {
    try {
      var tz = Intl.DateTimeFormat().resolvedOptions().timeZone || "";
      return tz.indexOf("Europe/") === 0 ||
        ["Atlantic/Reykjavik", "Atlantic/Canary", "Atlantic/Madeira",
         "Atlantic/Azores", "Atlantic/Faroe"].indexOf(tz) !== -1;
    } catch (e) {
      return true; // can't tell: ask
    }
  }

  function showBanner() {
    if (document.getElementById("ym-consent")) return;
    var box = document.createElement("div");
    box.id = "ym-consent";
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-live", "polite");
    box.setAttribute("aria-label", "Cookie consent");
    box.innerHTML =
      '<p>We use Google Analytics cookies to understand how learners use ' +
      'YouthMappers Academy. No ads, and you can change your choice any time ' +
      'via "Cookie settings".</p>' +
      '<div class="ym-consent-buttons">' +
      '<button type="button" data-choice="denied">Decline</button>' +
      '<button type="button" data-choice="granted" class="ym-primary">Accept</button>' +
      '</div>';
    box.addEventListener("click", function (ev) {
      var choice = ev.target && ev.target.getAttribute("data-choice");
      if (!choice) return;
      setChoice(choice);
      box.remove();
    });
    document.body.appendChild(box);
  }

  function addSettingsLink() {
    var container = document.querySelector("footer.bd-footer-content") ||
                    document.querySelector("footer") ||
                    document.querySelector(".myst-top-nav-bar");
    if (!container || document.getElementById("ym-consent-link")) return;
    var p = document.createElement("p");
    p.className = "ym-consent-link-wrap";
    var a = document.createElement("a");
    a.id = "ym-consent-link";
    a.href = "#";
    a.textContent = "Cookie settings";
    a.addEventListener("click", function (ev) { ev.preventDefault(); showBanner(); });
    p.appendChild(a);
    container.appendChild(p);
  }

  function init() {
    addSettingsLink();
    if (!getChoice() && inEuropeTimezone()) showBanner();
    new MutationObserver(addSettingsLink).observe(document.body, { childList: true, subtree: true });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
