const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

test("language selector has an accessible name without a visible label", () => {
  function element(tagName) {
    return {
      tagName,
      children: [],
      attributes: {},
      setAttribute(name, value) { this.attributes[name] = value; },
      appendChild(child) { this.children.push(child); child.parentNode = this; },
      addEventListener(name, callback) { this[name] = callback; },
      get options() { return this.children; },
    };
  }
  const header = element("header");
  const document = {
    documentElement: { lang: "en" },
    createElement: element,
    querySelector() { return header; },
    addEventListener(name, callback) { this[name] = callback; },
  };
  const location = { pathname: "/", assign(url) { this.destination = url; } };
  const window = {
    youthMappersLanguages: {
      languages: [{ code: "en", label: "English" }, { code: "es", label: "Español" }],
      routes: { "/": { en: "/", es: "/es/" }, "/lesson/": { en: "/lesson/" } },
      contentLanguages: { "/": "en", "/lesson/": "en" },
    },
    addEventListener(name, callback) { this[name] = callback; },
  };
  const source = fs.readFileSync(path.join(__dirname, "../assets/site/language-switcher.js"), "utf8");
  vm.runInNewContext(source, {
    window, document, location, MutationObserver: class { observe() {} },
  });

  const menu = header.children[0];
  assert.deepEqual(menu.children.map((child) => child.tagName), ["select"]);
  const select = menu.children[0];
  assert.equal(select.attributes["aria-label"], "Language");
  assert.equal(select.value, "en");
  select.value = "es";
  select.change();
  assert.equal(location.destination, "/es/");
  location.pathname = "/lesson/";
  window.popstate();
  assert.equal(select.value, "en");
  assert.equal(select.options[1].disabled, true);
  location.pathname = "/";
  window.popstate();
  assert.equal(select.options[1].disabled, false);
});
