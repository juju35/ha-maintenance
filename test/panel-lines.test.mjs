// The panel's lines and tabs: what each item and history line says, switching tabs closes what was open.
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
  const replaced = [];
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
    location: { href: "https://ha.local/home-maintenance?tab=due", search: "?tab=due" },
    history: { state: null, replaceState: (_s, _t, url) => replaced.push(String(url)) },
    URL,
    URLSearchParams,
    CSSStyleSheet: class { replaceSync() {} },
    setTimeout: () => 0,
    clearTimeout: () => {},
    console,
  };
  vm.createContext(context);
  vm.runInContext(readFileSync(new URL("../custom_components/maintenance/frontend/maintenance-panel.js", import.meta.url), "utf8"), context);
  const panel = Object.create(registry.get("maintenance-panel").prototype);
  panel._render = () => {};
  panel._hass = { locale: { language: "en" }, language: "en" };
  return { panel, replaced, t: panel._t() };
};

test("an item's line: when it is due, or what is left of a consumable", () => {
  const { panel, t } = panelOf();
  assert.equal(panel._line({ status: "unavailable" }, t), "No reading");
  assert.equal(panel._line({ status: "unavailable", seen: { date: "2026-12-29", percent: 34 } }, t), "No reading since Dec 29 · last known 34 %");
  assert.equal(panel._line({ status: "unavailable", seen: { date: "2026-12-29", percent: null } }, t), "No reading since Dec 29");
  assert.equal(panel._line({ status: "overdue", kind: "consumable", value: 0, percent: 0 }, t), "Empty", "worn out is not the same");
  assert.equal(panel._line({ kind: "consumable", status: "ok", percent: 40, days_left: 12, value: 40 }, t), "40 % left · ≈ 12 days");
  assert.equal(panel._line({ kind: "consumable", status: "overdue", value: 0, percent: 0 }, t), "Empty");
  assert.equal(panel._line({ kind: "consumable", status: "overdue", state: "problem" }, t), "Needs attention");
  assert.equal(panel._line({ kind: "task", status: "overdue", unit: "weeks", every: 2, days_left: -3 }, t), "Overdue by 3 d · every 2 wk");
  assert.match(panel._line({ kind: "consumable", status: "soon", unit: "days", days_left: 1, due: "2026-12-17" }, t), /^In 1 d · /);
});

test("the panel in French, a missing key in English", () => {
  const { panel } = panelOf();
  panel._hass = { locale: { language: "fr-CA" } };
  const t = panel._t();
  assert.equal(t.done, "Fait");
  assert.equal(t.st_here, "Valider ici seulement");
  panel._hass = { locale: { language: "ja" } };
  assert.equal(panel._t().done, "Done");
});

test("every language has the SmartTub texts", () => {
  const { panel } = panelOf();
  for (const lang of ["fr", "de", "es", "it", "nl", "pt", "pl", "sr", "sr-Latn", "ro", "da", "sv", "bg", "ru", "uk", "hu", "sk", "cs", "sl", "lv", "el"]) {
    panel._hass = { locale: { language: lang } };
    const t = panel._t();
    for (const key of ["st_here", "st_both", "st_days", "st_note", "st_app", "st_ok", "st_wait", "st_snooze", "st_snooze_days", "st_snoozed", "h_reset", "h_wait", "h_app"]) {
      assert.notEqual(t[key], panelOf().t[key], `${lang}.${key} is still English`);
    }
    assert.match(t.st_ok, /\{n\}/, lang);
    assert.match(t.st_snoozed, /\{n\}/, lang);
  }
});

test("the history: who did it and what became of a SmartTub reminder", () => {
  const { panel, t } = panelOf();
  const html = panel._history(
    {
      history: [
        { time: "2026-12-20T10:00:00+01:00", name: "Refresh Water", kind: "consumable", by: "Alex", reset: "confirmed", reset_days: 180 },
        { time: "2026-12-19T10:00:00+01:00", name: "Clearray", kind: "consumable", reset: "app" },
        { time: "2026-12-18T10:00:00+01:00", name: "Descale <kettle>", kind: "task" },
      ],
    },
    t,
  );
  assert.match(html, /by Alex · SmartTub reset to 180 d/);
  assert.match(html, /to confirm in the SmartTub app/);
  assert.match(html, /Descale &lt;kettle&gt;/);
  assert.doesNotMatch(html, /<kettle>/);
  assert.match(panel._history({ history: [] }, t), /Nothing done yet/);
});

test("the history by month, with its figures and its filters", () => {
  const { panel, t } = panelOf();
  const history = [
    { time: "2026-11-18T10:00:00", name: "Side brush", kind: "consumable" },
    { time: "2026-11-12T10:00:00", name: "Water filter", kind: "task" },
    { time: "2026-10-23T10:00:00", name: "Smoke detectors", kind: "task" },
  ];
  panel._filter = "all";
  const html = panel._history({ history, counts: { done_month: 2 } }, t);
  assert.deepEqual([...html.matchAll(/<h2>([^<]*)/g)].map((m) => m[1]), ["November 2026", "October 2026"]);
  assert.deepEqual([...html.matchAll(/class="n">([^<]*)/g)].map((m) => m[1]), ["2", "1", "2"]);
  panel._filter = "consumables";
  const some = panel._history({ history, counts: {} }, t);
  assert.ok(some.includes("Side brush") && !some.includes("Water filter") && !some.includes("October"));
  // One kind only: nothing to choose, and a filter left over hides nothing.
  const tasks = panel._history({ history: history.slice(1) }, t);
  assert.ok(tasks.includes("Water filter") && !tasks.includes('data-act="filter"'));
});

test("the calendar: the day something was due, and figures that count its list", () => {
  const { panel, t } = panelOf();
  const day = (n) => new Date(new Date().getFullYear(), new Date().getMonth(), new Date().getDate() + n).toLocaleDateString("en", { weekday: "short", day: "numeric", month: "short" });
  const item = (id, days_left, status) => ({ id, name: id, kind: "task", unit: "months", every: 1, days_left, status });
  const html = panel._calendar({ counts: { overdue: 2 }, items: [item("late", -5, "overdue"), item("near", 3, "soon"), item("far", 20, "ok"), item("later", 60, "ok"), { ...item("tank", null, "overdue"), state: "problem" }] }, t);
  assert.deepEqual([...html.matchAll(/class="n">([^<]*)/g)].map((m) => m[1]), ["1", "1", "1"], "each item in one period only (#72)");
  assert.deepEqual([...html.matchAll(/<h2>([^<]*)/g)].map((m) => m[1]), ["Overdue", "Next 7 days", "Days 8 to 30"]);
  const edge = panel._calendar({ items: [item("a", 7, "ok"), item("b", 8, "ok"), item("c", 30, "ok"), item("d", 31, "ok")] }, t);
  assert.deepEqual([...edge.matchAll(/class="n">([^<]*)/g)].map((m) => m[1]), ["0", "1", "2"]);
  assert.deepEqual([...html.matchAll(/class="date">([^<]*)/g)].map((m) => m[1]), [day(-5), day(3), day(20)]);
  assert.match(html, /Next 7 days/);
  // Never done: overdue, with today's date.
  const never = panel._calendar({ items: [{ ...item("never", 0, "overdue"), never: true }] }, t);
  assert.deepEqual([...never.matchAll(/class="n">([^<]*)/g)].map((m) => m[1]), ["1", "0", "0"]);
});

test("the last item of the filter picked is gone: everything shows again", () => {
  const { panel, t } = panelOf();
  panel._options = () => ({});
  panel._filter = "garden";
  const html = panel._due({ items: [{ id: "a", name: "Kettle", kind: "task", category: "home", unit: "months", every: 1, days_left: -1, status: "overdue" }] }, t);
  assert.ok(html.includes("Kettle"));
  assert.match(html, /class="ft on" aria-pressed="true" data-act="filter" data-filter="all"/);
});

test("the SmartTub box: the days outlined when wrong, everything disabled while it waits", () => {
  const { panel, t } = panelOf();
  panel._reset = { item: "binary_sensor.spa", name: "Refresh <Water>", service: true, on: true, days: "12", invalid: true, snoozable: true, snooze: 10 };
  let box = panel._resetBox(t);
  assert.match(box, /field narrow invalid/);
  assert.match(box, /Refresh &lt;Water&gt;/);
  assert.doesNotMatch(box, / disabled/);
  panel._reset.busy = true;
  box = panel._resetBox(t);
  assert.equal((box.match(/ disabled/g) || []).length, 6);
  assert.match(box, />…</);
});

test("another tab closes the SmartTub box and the editor, and goes into the address", () => {
  const { panel, replaced } = panelOf();
  panel._reset = { item: "binary_sensor.spa" };
  panel._form = { name: "x" };
  panel._setTab("history");
  assert.equal(panel._reset, null);
  assert.equal(panel._form, null);
  assert.equal(panel._tab, "history");
  assert.match(replaced.at(-1), /tab=history/);
});

test("the toast after a SmartTub Done says what came of it", () => {
  const { panel, t } = panelOf();
  assert.equal(panel._resetToast({ reset: "confirmed", reset_days: 90 }, t), "Done — SmartTub reset to 90 days");
  assert.equal(panel._resetToast({ reset: "unconfirmed" }, t), t.st_wait);
  assert.equal(panel._resetToast({ reset: "app" }, t), t.st_app);
  assert.equal(panel._resetToast({}, t), t.saved);
});

test("a manual task up to date can be done ahead of its date, a consumable can't", async () => {
  const { panel, t } = panelOf();
  const items = [
    { id: "task:care", kind: "task", status: "ok", name: "Care 1", unit: "months", every: 3, days_left: 80 },
    { id: "sensor.filter", kind: "consumable", status: "ok", name: "Filter", percent: 60, value: 60 },
  ];
  const html = panel._devices(items, t);
  assert.deepEqual([...html.matchAll(/data-act="done" data-item="([^"]*)"/g)].map((m) => m[1]), ["task:care"]);
  // A double tap is one line in the history
  const sent = [];
  let answer;
  panel._data = { items };
  panel._load = async () => {};
  panel._hass.callWS = (msg) => {
    sent.push(msg);
    return new Promise((resolve) => (answer = resolve));
  };
  const tap = () => panel._click({ composedPath: () => [{ dataset: { act: "done", item: "task:care" } }] });
  tap();
  tap();
  assert.deepEqual(JSON.parse(JSON.stringify(sent)), [{ type: "maintenance/done", item: "task:care" }]);
  answer({});
  await new Promise((r) => setTimeout(r, 0));
  tap();
  assert.equal(sent.length, 2, "again, once the first went through");
});

test("« Up to date » folds: at first on a phone, then as it was left (#72)", () => {
  const { panel, t } = panelOf();
  panel._options = () => ({});
  panel._render = () => {};
  const data = { counts: {}, items: [{ id: "ok", name: "Brush", kind: "consumable", status: "ok", percent: 80, value: 80 }] };
  const shown = () => {
    const html = panel._due(data, t);
    assert.match(html, /class="okn">1</, "the count stays");
    return [/aria-expanded="true"/.test(html), /Brush/.test(html)];
  };
  panel.clientWidth = 1000;
  assert.deepEqual(shown(), [true, true]);
  panel.clientWidth = 390;
  assert.deepEqual(shown(), [false, false]);
  const tap = (open) => panel._click({ composedPath: () => [{ dataset: { act: "fold-ok" }, getAttribute: () => String(open) }] });
  tap(false);
  assert.deepEqual(shown(), [true, true]);
  panel.clientWidth = 1000;
  tap(true);
  assert.deepEqual(shown(), [false, false]);
});
