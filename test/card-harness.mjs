// Loads the built card (custom_components/maintenance/frontend/maintenance-card.js) in a bare context: no DOM, a
// stand-in HTMLElement, the card's helpers and texts reachable as globals of the returned context.
import { readFileSync } from "node:fs";
import vm from "node:vm";

const BUNDLE = readFileSync(new URL("../custom_components/maintenance/frontend/maintenance-card.js", import.meta.url), "utf8");

// Anything the card touches that a test does not look at: a callable, constructible sink.
export const sink = () =>
  new Proxy(() => {}, {
    get: (_t, k) => (k === Symbol.toPrimitive ? () => "" : k === "then" ? undefined : sink()),
    apply: () => sink(),
    construct: () => sink(),
    set: () => true,
  });

export const loadCard = () => {
  const registry = new Map();
  const timers = [];
  const created = [];
  class Element {
    constructor() {
      this.children = [];
      this.listeners = {};
      this.events = [];
    }
    addEventListener(type, fn) {
      (this.listeners[type] ||= []).push(fn);
    }
    appendChild(child) {
      this.children.push(child);
      return child;
    }
    dispatchEvent(ev) {
      this.events.push(ev);
      return true;
    }
    attachShadow() {
      this.shadowRoot = new Element();
      return this.shadowRoot;
    }
  }
  const context = {
    HTMLElement: Element,
    CustomEvent: class {
      constructor(type, init) {
        this.type = type;
        Object.assign(this, init);
      }
    },
    customElements: { get: (n) => registry.get(n), define: (n, c) => registry.set(n, c), whenDefined: async () => {} },
    document: {
      createElement: (tag) => {
        const el = new Element();
        el.localName = tag;
        created.push(el);
        return el;
      },
      querySelector: () => null,
    },
    window: { customCards: [] },
    setTimeout: (fn) => timers.push(fn),
    clearTimeout: () => {},
    console,
  };
  vm.createContext(context);
  vm.runInContext(BUNDLE, context);
  // The markup the card would patch in: kept for the test instead of a DOM.
  context.mtMorph = (root, html) => {
    root.html = html;
  };
  const Card = registry.get("maintenance-card");
  const Editor = registry.get("maintenance-card-editor");
  return { context, registry, timers, created, Card, Editor, t: context.MT_CARD_I18N.en };
};

// A card bound to a Maintenance sensor carrying ``items`` and ``counts``; services answered by ``answer``.
export const cardWith = ({ items = [], counts = {}, config = {}, hass = {}, answer } = {}) => {
  const loaded = loadCard();
  const card = new loaded.Card();
  const calls = [];
  card._hass = {
    locale: { language: "en" },
    language: "en",
    themes: { darkMode: false },
    states: { "sensor.maintenance_overdue": { attributes: { maintenance: true, items, counts } } },
    callService: async (...args) => {
      calls.push(args);
      return answer ? answer(...args) : { response: {} };
    },
    ...hass,
  };
  card.setConfig({ type: "custom:maintenance-card", ...config });
  return { ...loaded, card, calls, html: () => card.shadowRoot?.html || "" };
};
