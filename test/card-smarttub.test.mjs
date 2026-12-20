// The card's Done on a SmartTub reminder: asked first at the top of the card, then reset in SmartTub with the days
// typed (30 to 365) or snoozed (10 to 120), what came of it said for a few seconds; any other item goes straight
// through. The card leaving the page closes the box, also while it waits for the spa.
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

const SPA = "binary_sensor.spa_water";
const BUNDLE = readFileSync(new URL("../custom_components/maintenance/frontend/maintenance-card.js", import.meta.url), "utf8");

const cardOf = ({ service = true, snooze = true, days = 180, response = {}, fail } = {}) => {
  const registry = new Map();
  const timers = [];
  const context = {
    HTMLElement: class {},
    customElements: { get: (n) => registry.get(n), define: (n, c) => registry.set(n, c), whenDefined: async () => {} },
    document: sink(),
    window: { customCards: [] },
    setTimeout: (fn) => timers.push(fn),
    clearTimeout: () => {},
    console,
  };
  vm.createContext(context);
  vm.runInContext(BUNDLE, context);
  const card = Object.create(registry.get("maintenance-card").prototype);
  const calls = [];
  const items = [
    { id: SPA, name: "Refresh Water", kind: "consumable", status: "overdue", reset_service: service, snooze_service: snooze, reset_days: days },
    { id: "sensor.robot_filter", name: "Filter", kind: "consumable", status: "overdue", reset_service: null },
  ];
  card._config = { rows: 5 };
  card._render = () => {};
  card._hass = {
    locale: { language: "en" },
    language: "en",
    states: { "sensor.maintenance_overdue": { attributes: { maintenance: true, items } } },
    callService: async (...args) => {
      calls.push(args);
      if (fail) throw new Error(fail);
      return { response };
    },
  };
  const t = context.MT_CARD_I18N.en;
  const click = (dataset) => card._click({ composedPath: () => [{ dataset }] });
  return { card, calls, click, timers, t };
};

test("Done on a SmartTub reminder opens the box, with the days it last started from, and sends nothing", async () => {
  const { card, calls, click, t } = cardOf();
  await click({ done: SPA });
  assert.equal(calls.length, 0);
  assert.equal(card._reset.item, SPA);
  assert.equal(card._reset.days, 180);
  assert.ok(card._reset.on);
  const box = card._resetBox(t);
  assert.match(box, /Also reset the reminder in SmartTub/);
  assert.match(box, /data-reset-act="snooze"/);
  await click({ resetAct: "cancel" });
  assert.equal(card._reset, null);
});

test("Done resets in SmartTub with the days typed, without Home Assistant's own error toast", async () => {
  const { card, calls, click, t, timers } = cardOf({ response: { reset: "confirmed", reset_days: 180 } });
  await click({ done: SPA });
  await click({ resetAct: "done" });
  const [domain, service, data, target, notify, withResponse] = calls[0];
  assert.deepEqual([domain, service, { ...data }, target, notify, withResponse], ["maintenance", "done", { item: SPA, days: 180 }, undefined, false, true]);
  assert.equal(card._reset.result, "Done — SmartTub reset to 180 days");
  assert.match(card._resetBox(t), /Done — SmartTub reset to 180 days/);
  // The outcome stays a few seconds, then the box closes.
  timers.at(-1)();
  assert.equal(card._reset, null);
});

test("days out of SmartTub's range are not sent; unticked, Done is recorded alone", async () => {
  const { card, calls, click, t } = cardOf({ days: null, response: { reset: "app" } });
  await click({ done: SPA });
  card._reset.days = "12";
  await click({ resetAct: "done" });
  assert.equal(calls.length, 0);
  assert.ok(card._reset.invalid);
  card._resetInput({ target: { dataset: { reset: "on" }, checked: false } }, true);
  assert.equal(card._reset.invalid, false);
  assert.match(card._resetBox(t), /stays due until it is confirmed in the SmartTub app/);
  await click({ resetAct: "done" });
  assert.deepEqual({ ...calls[0][2] }, { item: SPA });
  assert.equal(card._reset.result, t.st_app);
});

test("without SmartTub's actions: no reset nor snooze offered, a note to confirm it in the app", async () => {
  const { card, click, t } = cardOf({ service: false, snooze: false });
  await click({ done: SPA });
  const box = card._resetBox(t);
  assert.doesNotMatch(box, /data-reset="on"/);
  assert.doesNotMatch(box, /data-reset-act="snooze"/);
  assert.match(box, /confirmed in the SmartTub app/);
});

test("snooze: 10 to 120 days, through maintenance.snooze", async () => {
  const { card, calls, click, t } = cardOf({ response: { confirmed: true, days: 20 } });
  await click({ done: SPA });
  card._resetInput({ target: { dataset: { reset: "snooze" }, value: "5" } });
  await click({ resetAct: "snooze" });
  assert.equal(calls.length, 0);
  assert.ok(card._reset.snoozeInvalid);
  card._resetInput({ target: { dataset: { reset: "snooze" }, value: "20" } }, true);
  await click({ resetAct: "snooze" });
  assert.deepEqual([calls[0][1], { ...calls[0][2] }, calls[0][4]], ["snooze", { item: SPA, days: 20 }, false]);
  assert.equal(card._reset.result, "Snoozed — due again in SmartTub in 20 days");
  assert.ok(t.st_snoozed);
});

test("a snooze the spa has not reported yet says so; an error is said in the box", async () => {
  const late = cardOf({ response: { confirmed: false } });
  await late.click({ done: SPA });
  await late.click({ resetAct: "snooze" });
  assert.equal(late.card._reset.result, late.t.st_wait);
  const broken = cardOf({ fail: "SmartTub did not take the reset: cloud down" });
  await broken.click({ done: SPA });
  await broken.click({ resetAct: "done" });
  assert.equal(broken.card._reset.result, "SmartTub did not take the reset: cloud down");
  assert.equal(broken.card._reset.busy, false);
});

test("the card leaving the page while it waits for the spa: the box closes, the late answer is dropped", async () => {
  const { card, click } = cardOf({ response: { reset: "confirmed", reset_days: 180 } });
  await click({ done: SPA });
  let answer;
  card._hass.callService = () => new Promise((resolve) => (answer = resolve));
  const pending = click({ resetAct: "done" });
  assert.ok(card._reset.busy);
  card.disconnectedCallback();
  assert.equal(card._reset, null);
  answer({ response: { reset: "confirmed", reset_days: 180 } });
  await pending;
  assert.equal(card._reset, null);
});

test("a second click while it waits sends nothing more", async () => {
  const { card, calls, click } = cardOf();
  await click({ done: SPA });
  card._reset.busy = true;
  await click({ resetAct: "done" });
  await click({ resetAct: "snooze" });
  assert.equal(calls.length, 0);
});

test("Done on any other item goes straight through, no box", async () => {
  const { card, calls, click } = cardOf();
  await click({ done: "sensor.robot_filter" });
  assert.ok(!card._reset);
  assert.deepEqual([calls[0][1], { ...calls[0][2] }], ["done", { item: "sensor.robot_filter" }]);
});
