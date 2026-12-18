const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

test("sidebar groups open and reopen after navigation", () => {
  function button(open) {
    return {
      open,
      getAttribute() { return this.open ? "true" : "false"; },
      click() { this.open = true; },
    };
  }
  let buttons = [button(true), button(false), button(false)];
  let fixed = false;
  let onMutation;
  const document = {
    documentElement: { classList: { toggle(name, value) { fixed = value; } } },
    querySelectorAll() { return buttons; },
  };
  const source = fs.readFileSync(path.join(__dirname, "../assets/site/sidebar.js"), "utf8");
  vm.runInNewContext(source, {
    document,
    window: { addEventListener() {}, setInterval() {} },
    MutationObserver: class {
      constructor(callback) { onMutation = callback; }
      observe() {}
    },
  });
  assert.ok(buttons.every((item) => item.open));
  assert.equal(fixed, true);
  buttons = [button(false), button(false), button(false)];
  onMutation();
  assert.ok(buttons.every((item) => item.open));
  assert.equal(fixed, true);
});

test("retries after hydration and does not double-toggle pending updates", () => {
  let time = 0;
  let hydrated = false;
  let pending = false;
  let clicks = 0;
  let poll;
  let onMutation;
  const control = {
    open: false,
    getAttribute() { return this.open ? "true" : "false"; },
    click() {
      clicks++;
      if (hydrated) pending = !pending;
    },
  };
  const document = {
    documentElement: { classList: { toggle() {} } },
    querySelectorAll() { return [control]; },
  };
  const source = fs.readFileSync(path.join(__dirname, "../assets/site/sidebar.js"), "utf8");
  vm.runInNewContext(source, {
    document,
    window: { addEventListener() {}, setInterval(callback) { poll = callback; } },
    Date: { now() { return time; } },
    MutationObserver: class {
      constructor(callback) { onMutation = callback; }
      observe() {}
    },
  });
  assert.equal(clicks, 1);
  hydrated = true;
  time = 500;
  poll();
  onMutation();
  assert.equal(clicks, 2);
  assert.equal(pending, true);
  control.open = pending;
  onMutation();
  control.open = false;
  pending = false;
  onMutation();
  assert.equal(clicks, 3);
  assert.equal(pending, true);
});
