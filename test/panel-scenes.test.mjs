// The panel's top bar: a scene per tab, following the panel's data.
import assert from "node:assert/strict";
import { test } from "node:test";
import { MTP_TABS } from "../src/maintenance-panel/core.js";
import { MTP_SCENES_CSS, mtpScene, mtpSDone, mtpSSeason, mtpSSlots } from "../src/maintenance-panel/scenes.js";

const now = new Date("2026-11-20T18:00:00");
const data = (over = {}) => ({ tone: "ok", warranties: [], history: [], options: {}, now, south: false, t: { done: "Done" }, lang: "en", ...over });

test("scenes: one per tab, with its wall, its colours resolved for the theme", () => {
  const seen = new Set();
  for (const tab of MTP_TABS) {
    for (const night of [false, true]) {
      const html = mtpScene(tab, night, data());
      assert.match(html, /class="scene"/);
      assert.match(html, /class="solo"/);
      assert.doesNotMatch(html, /undefined|NaN|\[#/, tab);
      seen.add(html);
    }
    assert.match(MTP_SCENES_CSS, new RegExp(`\\.night\\.on-${tab} \\{ --w1:`));
  }
  assert.equal(seen.size, MTP_TABS.length * 2);
});

test("scenes: the workshop follows what is due", () => {
  assert.match(mtpScene("due", false, data({ tone: "bad" })), /wrench busy/);
  assert.doesNotMatch(mtpScene("due", false, data({ tone: "warn" })), /wrench busy/);
  assert.notEqual(mtpScene("due", false, data({ tone: "warn" })), mtpScene("due", false, data()));
});

test("scenes: the equipment kept is drawn, the worst warranty of a type on its shield", () => {
  const slots = mtpSSlots([
    { type: "tv", status: "expired" },
    { type: "tv", status: "ok" },
    { type: "washer", status: "ok" },
    { type: "washer", status: "soon" },
    { type: "heater", status: "ok" },
    { type: "vacuum", status: "soon" },
  ]);
  const by = Object.fromEntries(slots.map((s) => [s.type, s.status]));
  assert.equal(slots.length, 5);
  assert.deepEqual(by, { vacuum: "soon", washer: "soon", heater: "ok", oven: undefined, tv: "ok" });
  assert.ok(mtpSSlots([]).every((s) => !s.status));
});

test("scenes: the season of a date, in both hemispheres, and those in which something was done", () => {
  const at = (month) => new Date(2026, month - 1, 15);
  assert.deepEqual([12, 1, 2, 3, 5, 6, 8, 9, 11].map((m) => mtpSSeason(at(m))), [3, 3, 3, 0, 0, 1, 1, 2, 2]);
  assert.equal(mtpSSeason(at(1), true), 1);
  const done = mtpSDone([{ time: "2026-07-02T10:00:00" }, { time: "2026-11-02T10:00:00" }, { time: "2025-04-02T10:00:00" }], now, false);
  assert.deepEqual([...done], [1]);
});

test("scenes: the settings show the thresholds and the reminder; a text is escaped", () => {
  const html = mtpScene("settings", false, data({ options: { soon_days: 21, soon_percent: 8, reminder_time: "07:30", notify_service: "notify.x" } }));
  assert.match(html, />21d</);
  assert.match(html, />8 %</);
  assert.match(html, />07:30</);
  assert.match(html, /class="bell"/);
  assert.doesNotMatch(mtpScene("settings", false, data()), /class="bell"/);
  assert.match(mtpScene("history", false, data({ t: { done: "<b>" } })), /&lt;B&gt;/);
});
