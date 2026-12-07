const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

test("outline numbers follow rendered headings across navigation", () => {
  function link(href, text, label) {
    const attributes = { href };
    if (label) attributes["aria-label"] = label;
    return {
      textContent: text,
      getAttribute(name) { return attributes[name] ?? null; },
      setAttribute(name, value) { attributes[name] = value; },
      removeAttribute(name) { delete attributes[name]; },
      attributes,
    };
  }
  function heading(number) {
    return {
      querySelector() {
        return { previousElementSibling: number && {
          textContent: number,
          classList: { contains(name) { return name === "select-none"; } },
        } };
      },
    };
  }
  const first = link("#overview", "Overview");
  const second = link("#detall%C3%A9", "Detail", "Original label");
  const malformed = link("#%xx", "Invalid");
  const links = [first, second, malformed];
  let headings = { overview: heading("12.1"), "detallé": heading("12.2.1.1") };
  let onMutation;
  const document = {
    documentElement: {},
    querySelectorAll() { return links; },
    getElementById(id) { return headings[id]; },
  };
  const source = fs.readFileSync(path.join(__dirname, "../assets/site/outline.js"), "utf8");
  vm.runInNewContext(source, {
    document,
    window: { addEventListener() {} },
    MutationObserver: class {
      constructor(callback) { onMutation = callback; }
      observe() {}
    },
  });
  assert.equal(first.attributes["data-ym-section-number"], "12.1");
  assert.equal(first.attributes["aria-label"], "12.1 Overview");
  assert.equal(second.attributes["data-ym-section-number"], "12.2.1.1");
  assert.equal(malformed.attributes["data-ym-section-number"], undefined);

  headings = { overview: heading("1.1"), "detallé": heading(null) };
  onMutation();
  assert.equal(first.attributes["data-ym-section-number"], "1.1");
  assert.equal(second.attributes["data-ym-section-number"], undefined);
  assert.equal(second.attributes["aria-label"], "Original label");

  headings = {};
  onMutation();
  assert.equal(first.attributes["data-ym-section-number"], undefined);
  assert.equal(first.attributes["aria-label"], undefined);
});
