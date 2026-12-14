// The panel's task editor: a task counted by a sensor is not saved without its sensor — the editor stays open with
// the field outlined, and nothing is sent — and the line of a counted task writes its numbers in Home Assistant's
// language.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import vm from "node:vm";

// Anything the panel touches at load or render that this test does not look at: a callable, constructible sink.
const sink = () =>
  new Proxy(function () {}, {
    get: (_t, k) => (k === Symbol.toPrimitive ? () => "" : k === "then" ? undefined : sink()),
    apply: () => sink(),
    construct: () => sink(),
    set: () => true,
  });

const load = () => {
  const registry = new Map();
  const context = {
    HTMLElement: class {
      attachShadow() {
        this.shadowRoot = sink();
        return this.shadowRoot;
      }
    },
    customElements: { get: (n) => registry.get(n), define: (n, c) => registry.set(n, c), whenDefined: async () => {} },
    document: sink(),
    window: sink(),
    CSSStyleSheet: class { replaceSync() {} },
    setTimeout: () => 0,
    clearTimeout: () => {},
    console,
  };
  vm.createContext(context);
  vm.runInContext(readFileSync(new URL("../custom_components/maintenance/frontend/maintenance-panel.js", import.meta.url), "utf8"), context);
  return { registry, context };
};

const editor = () => {
  const { registry } = load();
  const Panel = registry.get("maintenance-panel");
  assert.ok(Panel, "the panel is defined");
  const panel = Object.create(Panel.prototype);
  const sent = [];
  panel._render = () => {};
  panel._ws = (message) => sent.push(message);
  panel._hass = { locale: { language: "en" }, language: "en" };
  panel._data = { tasks: [], counters: [] };
  return { panel, sent, click: (act) => panel._click({ composedPath: () => [{ dataset: { act } }] }) };
};

test("a counted task without its sensor stays in the editor, the sensor field outlined, nothing sent", () => {
  const { panel, sent, click } = editor();
  panel._form = { name: "Oil change", every: 15000, unit: "usage", category: "vehicle", source: "" };
  click("save-task");
  assert.equal(sent.length, 0);
  assert.ok(panel._form, "the editor stays open");
  assert.equal(panel._invalid, "source");
  panel._form.source = "sensor.car_mileage";
  click("save-task");
  assert.equal(panel._form, null);
  assert.equal(sent.length, 1);
  assert.equal(sent[0].task.source, "sensor.car_mileage");
  assert.equal(sent[0].task.unit, "usage");
});

test("a task with no name is not sent either, and keeps the editor open", () => {
  const { panel, sent, click } = editor();
  panel._form = { name: "  ", every: 1, unit: "months", category: "home" };
  click("save-task");
  assert.equal(sent.length, 0);
  assert.equal(panel._invalid, "name");
  assert.ok(panel._form);
});

test("a counted task's line: what is left in Home Assistant's language, then how often", () => {
  const { panel } = editor();
  const t = panel._t();
  const item = { kind: "task", unit: "usage", every: 15000, remaining: 4200, counter_unit: "km", days_left: 61, status: "ok" };
  assert.equal(panel._line(item, t), "4,200 km left · ≈ 61 days · every 15,000 km");
  assert.equal(panel._line({ ...item, never: true }, t), "Never done · every 15,000 km");
  panel._hass = { locale: { language: "fr" }, language: "fr" };
  assert.match(panel._line({ ...item, remaining: -500 }, panel._t()), /^500 km de dépassement · tous les 15 000 km$/);
});
