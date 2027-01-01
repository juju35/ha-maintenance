// The card: what each line says, the header (tone, pill, subtitle), the rows shown and their Done button, the
// language picked, the redraws it skips, its size and its visual editor.
import assert from "node:assert/strict";
import { test } from "node:test";
import { cardWith, loadCard } from "./card-harness.mjs";

const { context: c, t } = loadCard();

test("when an item is due, in words", () => {
  assert.equal(c.mtWhen({ days_left: null }, t), "");
  assert.equal(c.mtWhen({ days_left: -5 }, t), "Overdue by 5 d");
  assert.equal(c.mtWhen({ days_left: 0 }, t), "Due today");
  assert.equal(c.mtWhen({ days_left: 3 }, t), "In 3 d");
  assert.equal(c.mtWhen({ days_left: 59 }, t), "In 59 d");
  assert.equal(c.mtWhen({ days_left: 210 }, t), "In 7 months");
});

test("a consumable's line: what is left, at what pace, or that it is empty", () => {
  assert.equal(c.mtDetail({ status: "unavailable" }, t, "en"), "Unavailable");
  assert.equal(c.mtDetail({ status: "ok", percent: 40, days_left: 12 }, t, "en"), "40 % left · ≈ 12 days");
  assert.equal(c.mtDetail({ status: "ok", hours: 30 }, t, "en"), "≈ 30 h");
  assert.equal(c.mtDetail({ status: "overdue", percent: 0 }, t, "en"), "Empty");
  assert.equal(c.mtDetail({ status: "overdue", state: "problem" }, t, "en"), "Needs attention");
  assert.equal(c.mtDetail({ status: "ok", state: "ok" }, t, "en"), "");
});

test("a SmartTub reminder's line: when, then the local date of the due day", () => {
  const line = c.mtDetail({ status: "soon", unit: "days", days_left: 1, due: "2026-12-17" }, t, "en");
  assert.match(line, /^In 1 d · /);
  assert.match(line, /17/);
  assert.equal(c.mtDetail({ status: "soon", unit: "days", days_left: 1, due: null }, t, "en"), "In 1 d");
});

test("a task's line: when and how often; a counted task, what is left to count", () => {
  assert.equal(c.mtDetail({ kind: "task", status: "soon", unit: "months", every: 6, days_left: 4 }, t, "en"), "In 4 d · every 6 mo");
  assert.equal(c.mtDetail({ kind: "task", status: "overdue", unit: "days", every: 7, never: true }, t, "en"), "Never done · every 7 d");
  const counted = { kind: "task", status: "ok", unit: "usage", every: 15000, remaining: 4200, counter_unit: "km", days_left: 61 };
  assert.equal(c.mtDetail(counted, t, "en"), "4,200 km left · ≈ 61 days · every 15,000 km");
  assert.equal(c.mtDetail({ ...counted, remaining: -300 }, t, "en"), "300 km over · every 15,000 km");
});

test("texts: placeholders filled, unknown ones kept; markup escaped", () => {
  assert.equal(c.mtFill("{a} and {b}", { a: 1 }), "1 and {b}");
  assert.equal(c.mtEsc(`<b a="x">&'`), "&lt;b a=&quot;x&quot;&gt;&amp;&#39;");
  assert.equal(c.mtEsc(null), "");
});

test("the language: the card's own, then Home Assistant's, its base language, else English", () => {
  assert.equal(c.mtLang({ locale: { language: "de" } }, { language: "fr" }), "fr");
  assert.equal(c.mtLang({ locale: { language: "fr-CA" } }, {}), "fr");
  assert.equal(c.mtLang({ language: "sr-Latn" }, {}), "sr-Latn");
  assert.equal(c.mtLang({ locale: { language: "ja" } }, {}), "en");
  assert.equal(c.mtLang(undefined, undefined), "en");
});

test("the card finds the Maintenance sensor by itself", () => {
  const hass = { states: { "sensor.other": { attributes: {} }, "binary_sensor.x": { attributes: { maintenance: true } }, "sensor.m": { attributes: { maintenance: true } } } };
  assert.equal(c.mtFind(hass), "sensor.m");
  assert.equal(c.mtFind({ states: {} }), undefined);
});

test("without Maintenance: a grey card that says so", () => {
  const { card, html } = cardWith({ hass: { states: {} } });
  card._render();
  assert.match(html(), /tone-idle/);
  assert.match(html(), /Maintenance is not set up/);
});

const ITEMS = [
  { id: "task:a", kind: "task", name: "Descale <kettle>", status: "overdue", unit: "days", every: 30, days_left: -2 },
  { id: "sensor.brush", kind: "consumable", name: "Main brush", status: "soon", percent: 10, days_left: 5, source: "Roborock", icon: "mdi:brush" },
  { id: "sensor.filter", kind: "consumable", name: "Filter", status: "ok", percent: 80, days_left: 90, source: "Roborock" },
  { id: "sensor.ink", kind: "consumable", name: "Ink", status: "unavailable", source: "IPP" },
];

test("overdue: red header, its count in the pill and the subtitle; Done only on what is due", () => {
  const { card, html } = cardWith({ items: ITEMS, counts: { overdue: 1, soon: 1, tracked: 4 } });
  card._render();
  const out = html();
  assert.match(out, /tone-bad/);
  assert.match(out, /<span class="pill">1 overdue<\/span>/);
  assert.match(out, /4 tracked · 1 overdue/);
  assert.equal((out.match(/data-done=/g) || []).length, 2);
  assert.match(out, /data-done="task:a"/);
  assert.match(out, /data-done="sensor.brush"/);
  assert.match(out, /r-idle/);
  // Names are text, never markup; a manual task's chip says so.
  assert.match(out, /Descale &lt;kettle&gt;/);
  assert.doesNotMatch(out, /<kettle>/);
  assert.match(out, /<span class="chip">Manual<\/span>/);
  assert.match(out, /icon="mdi:brush"/);
  assert.match(out, /icon="mdi:wrench"/);
});

test("nothing overdue: amber when something is soon, the next one in the subtitle; all good otherwise", () => {
  const soon = cardWith({ items: ITEMS.slice(1), counts: { soon: 1, tracked: 3 } });
  soon.card._render();
  assert.match(soon.html(), /tone-warn/);
  assert.match(soon.html(), /1 due soon/);
  assert.match(soon.html(), /Next: Main brush, In 5 d/);
  const fine = cardWith({ items: [ITEMS[2]], counts: { tracked: 1 } });
  fine.card._render();
  assert.match(fine.html(), /tone-ok/);
  assert.match(fine.html(), /All up to date/);
  const empty = cardWith({ items: [], counts: {} });
  empty.card._render();
  assert.match(empty.html(), /Nothing tracked yet/);
});

test("rows: 5 by default, as many as asked, at least one", () => {
  const many = Array.from({ length: 12 }, (_, i) => ({ id: `sensor.s${i}`, name: `S${i}`, status: "ok", percent: 50 }));
  const count = (config) => {
    const { card, html } = cardWith({ items: many, counts: { tracked: 12 }, config });
    card._render();
    return (html().match(/class="row /g) || []).length;
  };
  assert.equal(count({}), 5);
  assert.equal(count({ rows: 2 }), 2);
  assert.equal(count({ rows: 0 }), 5);
  assert.equal(count({ rows: -3 }), 1);
});

test("a title of its own, escaped", () => {
  const { card, html } = cardWith({ items: [], config: { title: "Home <care>" } });
  card._render();
  assert.match(html(), /Home &lt;care&gt;/);
});

test("night follows the theme, or the illustration_theme option", () => {
  const night = (config, dark) => {
    const { card, html } = cardWith({ items: [], config, hass: { themes: { darkMode: dark } } });
    card._render();
    return / night"/.test(html()) || /night">/.test(html()) || html().includes(" night");
  };
  assert.equal(night({}, true), true);
  assert.equal(night({}, false), false);
  assert.equal(night({ illustration_theme: "night" }, false), true);
  assert.equal(night({ illustration_theme: "day" }, true), false);
});

test("the SmartTub box is drawn at the top of the card, above the list", () => {
  const spa = { id: "binary_sensor.spa", name: "Refresh Water", status: "overdue", reset_service: true, reset_days: 180 };
  const { card, html } = cardWith({ items: [spa], counts: { overdue: 1, tracked: 1 } });
  card._reset = { item: spa.id, name: spa.name, service: true, on: true, days: 180 };
  card._render();
  const out = html();
  assert.ok(out.indexOf('class="st-box"') < out.indexOf('class="list"'));
});

test("a Home Assistant update that changes nothing the card shows does not redraw it", () => {
  const { card } = cardWith({ items: ITEMS, counts: { tracked: 4 } });
  let draws = 0;
  const draw = card._render.bind(card);
  card._render = () => {
    draws += 1;
    draw();
  };
  const hass = card._hass;
  card.hass = hass;
  assert.equal(draws, 1);
  card.hass = { ...hass }; // Another entity changed: same sensor, same theme, same language.
  assert.equal(draws, 1);
  card.hass = { ...hass, locale: { language: "fr" } };
  assert.equal(draws, 2);
  card.hass = { ...hass, locale: { language: "fr" }, states: { "sensor.maintenance_overdue": { attributes: { maintenance: true, items: [] } } } };
  assert.equal(draws, 3);
});

test("the card in French", () => {
  const { card, html } = cardWith({ items: [ITEMS[0]], counts: { overdue: 1, tracked: 1 }, hass: { locale: { language: "fr" } } });
  card._render();
  assert.match(html(), /1 en retard/);
  assert.match(html(), />Fait</);
});

test("size and grid: rows decide its height, full width by default", () => {
  const { card } = cardWith({ config: { rows: 3 } });
  assert.equal(card.getCardSize(), 5);
  card.setConfig({ rows: 50 });
  assert.equal(card.getCardSize(), 12);
  assert.deepEqual({ ...card.getGridOptions() }, { columns: 12, min_columns: 6 });
  const { Card } = loadCard();
  assert.deepEqual({ ...Card.getStubConfig() }, {});
});

test("the card is listed in the card picker, with a preview", () => {
  const { context } = loadCard();
  const entry = context.window.customCards.find((x) => x.type === "maintenance-card");
  assert.ok(entry);
  assert.equal(entry.preview, true);
  assert.equal(entry.name, "Maintenance Card");
});

test("the editor: one form, defaults and empty values left out of the saved config", () => {
  const { Editor, created } = loadCard();
  const editor = new Editor();
  editor.setConfig({ type: "custom:maintenance-card", rows: 3 });
  editor.hass = { locale: { language: "en" }, language: "en" };
  const forms = created.filter((el) => el.localName === "ha-form");
  assert.equal(forms.length, 1);
  const form = forms[0];
  assert.deepEqual([...form.schema.map((s) => s.name)], ["entity", "title", "rows", "illustration_theme", "animations", "language"]);
  const themes = form.schema[3].selector.select.options.map((o) => o.label);
  assert.deepEqual([...themes], ["Automatic (theme)", "Day", "Night"]);
  // Every language of the card can be picked.
  const languages = form.schema[5].selector.select.options.map((o) => o.value);
  for (const l of ["en", "fr", "de", "sr-Latn", "el"]) assert.ok(languages.includes(l), l);
  assert.equal(form.data.rows, 3);
  assert.equal(form.computeLabel({ name: "rows" }), "Rows");
  form.listeners["value-changed"][0]({ detail: { value: { rows: 5, title: "", entity: "sensor.maintenance_overdue", illustration_theme: "night" } } });
  const saved = editor.events.at(-1).detail.config;
  assert.deepEqual({ ...saved }, { type: "custom:maintenance-card", entity: "sensor.maintenance_overdue", illustration_theme: "night" });
  // A later update only hands the form the new hass: no second form.
  const next = { locale: { language: "en" }, language: "en", states: {} };
  editor.hass = next;
  assert.equal(form.hass, next);
  assert.equal(created.filter((el) => el.localName === "ha-form").length, 1);
});

test("the header button opens the panel on Due, only for a user who has the panel", () => {
  assert.match(c.mtOpenPanel({ panels: { "home-maintenance": {} } }, t), /^<a class="open-panel" href="\/home-maintenance\?tab=due" title="Open the panel" aria-label="Open the panel">/);
  assert.equal(c.mtOpenPanel({ panels: { config: {} } }, t), "");
  assert.equal(c.mtOpenPanel({}, t), "");
});
