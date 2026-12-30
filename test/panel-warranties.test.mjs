// The Warranties tab: the contact and the documents only ever open a phone call or a web page, the time left reads in
// Home Assistant's language, and the form sends whole months, then the files picked, and stays open on an error.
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
const registry = new Map();
const context = {
  HTMLElement: class {},
  customElements: { get: (n) => registry.get(n), define: (n, c) => registry.set(n, c), whenDefined: async () => {} },
  document: sink(),
  window: sink(),
  setTimeout: () => 0,
  clearTimeout: () => {},
  console,
};
vm.createContext(context);
vm.runInContext(readFileSync(new URL("../custom_components/maintenance/frontend/maintenance-panel.js", import.meta.url), "utf8"), context);
const Panel = registry.get("maintenance-panel");
const W = { id: "w1", name: "Washing machine", type: "washer", bought: "2024-12-13", months: 24, end: "2026-12-13", days_left: 23, percent: 3, status: "soon", files: [], support: "", invoice: "", manual: "", snoozed: null };
const make = (callWS, fetchWithAuth) => {
  const panel = Object.create(Panel.prototype);
  panel._render = () => {};
  panel._load = async () => {};
  panel._filter = "all";
  panel._hass = { locale: { language: "en" }, language: "en", devices: { d1: { id: "d1", name: "Washing machine" }, d2: { id: "d2", name: "Backup", entry_type: "service" } }, callWS, fetchWithAuth };
  return panel;
};
const tab = (...list) => {
  const panel = make();
  return panel._warranties({ warranties: list }, panel._t());
};

test("a phone number calls, a web address opens, anything else is no link", () => {
  assert.match(tab({ ...W, support: "+44 20 7946 0123" }), /href="tel:\+442079460123"/);
  assert.match(tab({ ...W, support: "https://example.com/s" }), /href="https:\/\/example.com\/s" target="_blank" rel="noopener noreferrer"/);
  const html = tab({ ...W, name: '<img src=x onerror="1">', support: "javascript:alert(1)", invoice: "javascript:alert(1)", manual: "data:text/html,x" });
  assert.ok(!/href="(?:javascript|data):/i.test(html));
  assert.ok(!html.includes("<img"));
});

test("the time left, the alert, and the invoice missing", () => {
  const html = tab(W, { ...W, id: "w2", days_left: 800, status: "ok" }, { ...W, id: "w3", days_left: -16, status: "expired", files: ["invoice"] });
  assert.match(html, /Washing machine: the warranty ends in 23 days/);
  assert.match(html, /In 26 months/);
  assert.match(html, /Expired 16 days ago/);
  assert.match(html, /data-filter="no_invoice"/);
  assert.match(html, /1 \/ 3/);
  assert.ok(!tab({ ...W, snoozed: "2026-12-01" }).includes("walert"), "put off: no alert");
});

test("the last missing invoice added under its filter: the cards show again", () => {
  const panel = make();
  panel._filter = "no_invoice";
  const html = panel._warranties({ warranties: [{ ...W, invoice: "https://example.com/i" }] }, panel._t());
  assert.match(html, /class="wcard/);
});

test("saved: whole months, the device found by its name, then the files", async () => {
  const sent = [];
  const files = [];
  const panel = make(
    async (m) => {
      sent.push(JSON.parse(JSON.stringify(m)));
      return { id: "new1" };
    },
    async (path, init) => {
      files.push([path, init.method]);
      return { ok: true };
    },
  );
  panel._warranty = { name: " Washing machine ", type: "washer", bought: "2025-01-14", length: "2", unit: "years", remind: "60", picked: { invoice: { name: "a.pdf" } }, files: ["manual"], dropped: ["manual"] };
  await panel._saveWarranty(panel._warranty, panel._t());
  assert.equal(sent[0].warranty.months, 24);
  assert.equal(sent[0].warranty.device_id, "d1");
  assert.deepEqual(files, [["/api/maintenance/warranty/new1/invoice", "POST"], ["/api/maintenance/warranty/new1/manual", "DELETE"]]);
  assert.equal(panel._warranty, null);
});

test("a missing name is not sent; a file refused keeps the form, on the warranty already saved", async () => {
  let calls = 0;
  const panel = make(async () => ({ id: `n${++calls}` }), async () => ({ ok: false, status: 413 }));
  panel._warranty = { name: "", bought: "2025-01-14", length: 2, unit: "years", remind: 60, picked: {} };
  await panel._saveWarranty(panel._warranty, panel._t());
  assert.deepEqual([calls, panel._invalid], [0, "name"]);
  Object.assign(panel._warranty, { name: "TV", picked: { invoice: {} } });
  await panel._saveWarranty(panel._warranty, panel._t());
  assert.deepEqual([panel._warranty.id, panel._invalid], ["n1", "invoice"]);
  assert.match(panel._toast, /larger than 10 MB/);
});

test("deleting asks first: kept on Cancel, sent once confirmed", async () => {
  const sent = [];
  const panel = make(async (msg) => {
    sent.push(msg);
    return msg.type === "maintenance/state" ? panel._data : { removed: true };
  });
  panel._data = { warranties: [W] };
  panel.shadowRoot = { querySelector: () => null };
  const t = panel._t();
  const click = (act, item) => panel._warrantyClick(act, { dataset: { item } }, t);
  const deletes = () => sent.filter((m) => m.type === "maintenance/delete_warranty");
  click("w-edit", "w1");
  // Not from the form straight away
  click("w-delete-yes");
  click("w-delete");
  assert.equal(panel._warranty.deleting, true);
  click("w-keep");
  assert.equal(panel._warranty.deleting, false);
  assert.equal(deletes().length, 0);
  click("w-delete");
  click("w-delete-yes");
  assert.equal(JSON.stringify(deletes()), JSON.stringify([{ type: "maintenance/delete_warranty", warranty: "w1" }]));
  assert.equal(panel._warranty, null);
});
