const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

function openPage(pathname) {
  class Element {
    constructor(tag) {
      this.tagName = tag;
      this.children = [];
      this.listeners = {};
    }
    appendChild(child) {
      this.children.push(child);
      child.parentNode = this;
    }
    setAttribute(name, value) { this[name] = value; }
    addEventListener(name, callback) { this.listeners[name] = callback; }
  }

  const header = new Element("header");
  const location = { pathname, assign(url) { this.destination = url; } };
  const links = { en: "/book/lesson/", es: "/book/es/lesson/" };
  const config = {
    languages: [{ code: "en", label: "English" }, { code: "es", label: "Español" }],
    routes: { [links.en]: links, [links.es]: links },
    contentLanguages: { [links.en]: "en", [links.es]: "en" },
  };
  const window = {
    youthMappersLanguages: config,
    listeners: {},
    addEventListener(name, callback) { this.listeners[name] = callback; },
  };
  const document = {
    documentElement: { lang: "en" },
    createElement(tag) { return new Element(tag); },
    querySelector() { return header; },
    addEventListener() {},
  };
  const script = fs.readFileSync(path.join(__dirname, "../_static/language-switcher.js"), "utf8");
  vm.runInNewContext(script, {
    window, document, location,
    MutationObserver: class { observe() {} },
  });
  return { header, location, window, document };
}

test("dropdown switches the current page to the selected language", () => {
  const page = openPage("/book/lesson/");
  const menu = page.header.children[0];
  const [label, select] = menu.children;
  assert.equal(label.htmlFor, select.id);
  assert.equal(select.value, "en");
  assert.deepEqual(select.children.map(option => option.value), ["en", "es"]);
  select.value = "es";
  select.listeners.change();
  assert.equal(page.location.destination, "/book/es/lesson/");
});

test("dropdown tracks navigation and keeps fallback content language", () => {
  const page = openPage("/book/lesson/");
  const menu = page.header.children[0];
  const select = menu.children[1];
  page.location.pathname = "/book/es/lesson/index.html";
  page.window.listeners.popstate();
  assert.equal(select.value, "es");
  assert.equal(page.document.documentElement.lang, "en");
  select.value = "en";
  select.listeners.change();
  assert.equal(page.location.destination, "/book/lesson/");
  page.location.pathname = "/book/unknown/";
  page.window.listeners.popstate();
  assert.equal(menu.hidden, true);
});
