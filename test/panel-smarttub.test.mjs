// Marking a SmartTub reminder done in the panel: asked first, then reset in SmartTub with the days typed (30 to 365),
// or recorded alone with a reminder to confirm it in the SmartTub app.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import vm from "node:vm";

const sink = () =>
  new Proxy(() => {}, {
    get: (_t, k) => (k === Symbol.toPrimitive ? () => "" : k === "then" ? undefined : sink()),
    apply: () => sink(),
    construct: () => sink(),
    set: () => true,
  });

const panelOf = () => {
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
  const panel = Object.create(registry.get("maintenance-panel").prototype);
  const sent = [];
  panel._render = () => {};
  panel._ws = (message, done) => {
    sent.push({ message, done });
    return Promise.resolve();
  };
  panel._hass = { locale: { language: "en" }, language: "en" };
  const click = (act, item) => panel._click({ composedPath: () => [{ dataset: { act, item } }] });
  return { panel, sent, click };
};

const spa = (service, days) => ({ id: "binary_sensor.spa_water", name: "Refresh Water", kind: "consumable", status: "overdue", reset_service: service, reset_days: days });

test("Done on a SmartTub reminder asks first, with the days it last started from", () => {
  const { panel, sent, click } = panelOf();
  panel._data = { items: [spa(true, 180)] };
  click("done", "binary_sensor.spa_water");
  assert.equal(sent.length, 0);
  assert.equal(panel._reset.days, 180);
  assert.match(panel._resetBox(panel._t()), /data-act="reset-here"[^>]*>Done here only<[\s\S]*btn primary"[^>]*data-act="reset-done"[^>]*>Done, and reset SmartTub</);
  click("reset-done");
  assert.deepEqual({ ...sent[0].message }, { type: "maintenance/done", item: "binary_sensor.spa_water", days: 180 });
  const t = panel._t();
  assert.equal(sent[0].done({ reset: "confirmed", reset_days: 180 }), "Done — SmartTub reset to 180 days");
  assert.equal(sent[0].done({ reset: "unconfirmed", reset_days: 180 }), t.st_wait);
});

test("days out of SmartTub's range are not sent; « here only » records it alone (#71)", () => {
  const { panel, sent, click } = panelOf();
  panel._data = { items: [spa(true, null)] };
  click("done", "binary_sensor.spa_water");
  panel._reset.days = "12";
  click("reset-done");
  assert.equal(sent.length, 0);
  assert.ok(panel._reset.invalid);
  assert.match(panel._resetBox(panel._t()), /SmartTub app/);
  click("reset-here");
  assert.equal(sent[0].message.days, undefined);
});

test("without SmartTub's action: no reset offered, a note to confirm it in the app", () => {
  const { panel, sent, click } = panelOf();
  panel._data = { items: [spa(false, null)] };
  click("done", "binary_sensor.spa_water");
  const box = panel._resetBox(panel._t());
  assert.doesNotMatch(box, /data-act="reset-done"|Done here only/);
  assert.match(box, /stays due until it is confirmed in the SmartTub app/);
  click("reset-here");
  assert.equal(sent[0].message.days, undefined);
  assert.equal(sent[0].done({ reset: "app" }), panel._t().st_app);
});

test("Done on any other item goes straight through", () => {
  const { panel, sent, click } = panelOf();
  panel._data = { items: [{ id: "sensor.robot_filter", kind: "consumable", status: "overdue" }] };
  click("done", "sensor.robot_filter");
  assert.ok(!panel._reset);
  assert.equal(sent[0].message.item, "sensor.robot_filter");
});

test("a SmartTub reminder can be snoozed instead (10 to 120 days), not done", () => {
  const { panel, sent, click } = panelOf();
  panel._data = { items: [{ ...spa(true, 180), snooze_service: true }] };
  click("done", "binary_sensor.spa_water");
  assert.match(panel._resetBox(panel._t()), /data-act="reset-snooze"/);
  panel._reset.snooze = "5";
  click("reset-snooze");
  assert.equal(sent.length, 0);
  assert.ok(panel._reset.snoozeInvalid);
  panel._reset.snooze = "20";
  click("reset-snooze");
  assert.deepEqual({ ...sent[0].message }, { type: "maintenance/snooze", item: "binary_sensor.spa_water", days: 20 });
  assert.equal(sent[0].done({ confirmed: true, days: 20 }), "Snoozed — due again in SmartTub in 20 days");
});

test("the history says what became of a SmartTub reminder", () => {
  const { panel } = panelOf();
  const t = panel._t();
  assert.equal(panel._resetLine({ reset: "confirmed", reset_days: 180 }, t), "SmartTub reset to 180 d");
  assert.equal(panel._resetLine({ reset: "app" }, t), t.h_app);
  assert.equal(panel._resetLine({}, t), "");
});

test("a reset never confirmed is told, and the main button then sends nothing; the history keeps both dates (#41)", () => {
  const { panel, sent, click } = panelOf();
  panel._data = { items: [{ ...spa(true, 45), asked: { days: 45, time: "2026-12-24T10:00:00+01:00" } }] };
  click("done", "binary_sensor.spa_water");
  const box = panel._resetBox(panel._t());
  assert.match(box, /Already sent on Dec 24 \(45 days\), not confirmed/);
  assert.match(box, /btn primary"[^>]*data-act="reset-here"/);
  assert.doesNotMatch(box, /btn primary"[^>]*data-act="reset-done"/);
  click("reset-here");
  assert.equal(sent[0].message.days, undefined);
  click("done", "binary_sensor.spa_water");
  click("reset-done");
  assert.equal(sent[1].message.days, 45);
  const line = (h) => panel._resetLine({ reset: "unconfirmed", reset_days: 45, ...h }, panel._t());
  assert.equal(line({}), "sent to SmartTub (45 d), not confirmed");
  assert.equal(line({ seen: { days: 43, time: "2026-12-26T10:00:00+01:00" } }), "sent to SmartTub (45 d), not confirmed · new cycle seen on Dec 26 (43 d)");
});

test("SmartTub: main button: « Done here only » once chosen in Settings, shown with a reminder alone (#71)", () => {
  const { panel, click } = panelOf();
  panel._data = { items: [{ ...spa(true, 180), reset_main: "here" }] };
  click("done", "binary_sensor.spa_water");
  assert.match(panel._resetBox(panel._t()), /btn primary"[^>]*data-act="reset-here"[\s\S]*class="btn"[^>]*data-act="reset-done"/);
  const settings = (items, options = {}) => {
    panel._draft = {};
    panel._data = { items, options, found: [] };
    return panel._settings(panel._data, panel._t());
  };
  assert.match(settings([spa(true, 180)]), /SmartTub: main button<[\s\S]*<option value="reset" selected>/);
  assert.match(settings([spa(true, 180)], { smarttub_main: "here" }), /<option value="here" selected>Done here only</);
  assert.doesNotMatch(settings([{ id: "a", name: "A", reset_service: null }]), /smarttub_main/);
});
