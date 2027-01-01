// ── End of the folded top bar ──
import { MAINTENANCE_PANEL_VERSION } from "./header.js";
import { MTP_BLANK, MTP_CATEGORIES, MTP_TABS, MTP_TONE, mtpDate, mtpDeviceIcon, mtpEsc, mtpFill, mtpSync } from "./core.js";
import { MTP_BAND_CSS, mtpBand, mtpFilters, mtpList, mtpPicked } from "./band.js";
import { maintenancePanelFold } from "./fold.js";
import { MAINTENANCE_PHONE_CSS, maintenancePanelPhoneWatch } from "./phone.js";
import { MT_PANEL_I18N } from "./i18n/mt-panel-i18n.js";
import { MTP_W_CSS, mtpWBlank, mtpWEditor, mtpWForm, mtpWTab } from "./warranties.js";
import { MTP_SCENES_CSS, mtpScene } from "./scenes.js";
import { mtReminderDetail, mtTaskDetail } from "../maintenance-card/task-line.js";

// Contrast (ha-* charter: soft-shadowed cards): the cards stand out from the page and their rows from the cards, in a
// light theme (deeper soft shadow, rows tinted from the text colour) as in a dark one (cards raised a step with a thin
// edge). An adopted stylesheet, so it survives every render and comes after the panel's own styles.
const HA_PANEL_CONTRAST_CSS = `:host { --ha-card-box-shadow:0 1px 3px rgba(31,35,40,.10), 0 12px 30px rgba(47,111,222,.16); --secondary-background-color:color-mix(in srgb, var(--primary-text-color, #1f2328) 7%, var(--card-background-color, #fff)); }
:host(.contrast-dark) { --card-background-color:color-mix(in srgb, #fff 12%, var(--primary-background-color, #111)); --ha-card-background:var(--card-background-color); --secondary-background-color:color-mix(in srgb, #fff 19%, var(--primary-background-color, #111)); --ha-card-box-shadow:inset 0 0 0 1px rgba(255,255,255,.08), 0 10px 26px rgba(0,0,0,.45); }`;

/** Applies the contrast stylesheet once the shadow root exists, and follows Home Assistant's dark mode. */
function haPanelContrast(el, hass) {
  el.classList?.toggle("contrast-dark", Boolean(hass?.themes?.darkMode));
  const root = el.shadowRoot;
  if (el._contrastSheet) return;
  if (!root) {
    // The shadow root comes with the first render: try again right after it
    setTimeout(() => el.shadowRoot && !el._contrastSheet && haPanelContrast(el, hass), 0);
    return;
  }
  try {
    const sheet = new CSSStyleSheet();
    sheet.replaceSync(HA_PANEL_CONTRAST_CSS);
    root.adoptedStyleSheets = [...root.adoptedStyleSheets, sheet];
    el._contrastSheet = sheet;
  } catch (_err) {
    // No constructable stylesheet (tests): the panel keeps its own styles
  }
}

// Whether « Up to date » was left folded in this browser; undefined when never touched.
var MTP_OK_KEY = 'maintenance-ok-folded';
var mtpOkFolded = () => {
  try {
    var kept = localStorage.getItem(MTP_OK_KEY);
    return kept == null ? undefined : kept === '1';
  } catch (_err) {
    return undefined;
  }
};

export class MaintenancePanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
    this._data = null;
    this._draft = {};
    this._filter = 'all';
    this._okFolded = mtpOkFolded();
    this._form = null;
    // A SmartTub reminder being marked done: whether to reset it in SmartTub too, and to how many days.
    this._reset = null;
    // The warranty being added or changed, and the files picked for it.
    this._warranty = null;
    var tab = new URLSearchParams(location.search).get('tab');
    this._tab = MTP_TABS.includes(tab) ? tab : 'due';
    this.shadowRoot.addEventListener('click', (ev) => this._click(ev));
    this.shadowRoot.addEventListener('change', (ev) => this._change(ev));
    this.shadowRoot.addEventListener('input', (ev) => this._input(ev));
  }

  // Reloads when the integration's sensor changes (the sensor found is kept: no scan of every entity on each
  // update); redraws only when the theme or the language changes. Any other update just reaches the menu button.
  set hass(hass) {
    haPanelContrast(this, hass);
    var first = !this._hass;
    this._hass = hass;
    // Looked for again now and then only: it means going through every entity, and it may be disabled.
    if ((!this._sensor || !hass.states[this._sensor]) && !(Date.now() - this._sought < 10000)) {
      this._sought = Date.now();
      this._sensor = Object.keys(hass.states).find((k) => k.startsWith('sensor.') && hass.states[k]?.attributes?.maintenance);
    }
    var stamp = hass.states[this._sensor]?.last_updated || '';
    var look = `${!!hass.themes?.darkMode}|${hass.locale?.language || hass.language}`;
    if (first || stamp !== this._stamp) {
      this._stamp = stamp;
      this._look = look;
      this._load();
    } else if (look !== this._look) {
      this._look = look;
      this._render();
    } else {
      var menu = this.shadowRoot.querySelector('ha-menu-button');
      if (menu) menu.hass = hass;
    }
  }

  /** Drawn in English until its language file is in (scripts/i18n-split.mjs), then again in that language. */
  languageLoaded() {
    if (this._hass) this._render();
  }

  set narrow(value) {
    if (value === this._narrow) return;
    this._narrow = value;
    this._render();
  }

  connectedCallback() {
    this._timer = setInterval(() => this._form || this._reset || this._warranty || this._load(), 60000);
    if (this._hass && this._box) this._render();
  }

  disconnectedCallback() {
    clearInterval(this._timer);
    this._fold?.detach();
    this._fold = null;
    this._foldTop = null;
  }

  _t() {
    var raw = String(this._hass?.locale?.language || this._hass?.language || 'en');
    var lang = MT_PANEL_I18N[raw] ? raw : MT_PANEL_I18N[raw.split('-')[0]] ? raw.split('-')[0] : 'en';
    return Object.assign({}, MT_PANEL_I18N.en, MT_PANEL_I18N[lang]);
  }

  async _load() {
    if (!this._hass) return;
    try {
      this._data = await this._hass.callWS({ type: 'maintenance/state' });
      this._error = '';
    } catch (err) {
      this._error = err?.message || String(err);
    }
    this._render();
  }

  _options() {
    return Object.assign({}, this._data?.options || {}, this._draft);
  }

  _setTab(tab) {
    this._tab = tab;
    this._draft = {};
    this._form = null;
    this._reset = null;
    this._warranty = null;
    this._invalid = '';
    this._filter = 'all';
    var url = new URL(location.href);
    url.searchParams.set('tab', tab);
    history.replaceState(history.state, '', url);
    this._shown = null;
    this._render();
    // Another tab opens at its top, not where the one before was scrolled to.
    if (this.getBoundingClientRect?.().top < 0) this.scrollIntoView({ block: 'start' });
  }

  // The forms open above the lists: brought into view when one opens, and the line it came from once it is closed.
  _reveal() {
    var open = this._form || this._reset || this._warranty || null;
    if (open === (this._shown || null)) return;
    this._shown = open;
    if (open) {
      this.shadowRoot.querySelector('.editor')?.scrollIntoView?.({ block: 'nearest' });
      return;
    }
    var line = this._from && [...this.shadowRoot.querySelectorAll('.wrap [data-item]')].find((n) => n.dataset.item === this._from);
    this._from = null;
    var box = line?.getBoundingClientRect?.();
    if (box && (box.top < 120 || box.bottom > globalThis.innerHeight)) line.scrollIntoView({ block: 'center' });
  }

  // `done`: the message once it went through, or a function of the result giving it.
  async _ws(message, done) {
    var long = false;
    try {
      var result = await this._hass.callWS(message);
      this._toast = typeof done === 'function' ? done(result) : done;
      long = typeof done === 'function';
    } catch (err) {
      this._toast = err?.code === 'reset_in_progress' ? this._t().st_busy : `${this._t().error}: ${err?.message || err}`;
      long = true;
    }
    clearTimeout(this._toastTimer);
    this._toastTimer = setTimeout(
      () => {
        this._toast = '';
        this._render();
      },
      long ? 6000 : 2500,
    );
    await this._load();
  }

  // What came of a SmartTub reminder marked done (the record's `reset`).
  _resetToast(record, t) {
    if (record?.reset === 'confirmed') return mtpFill(t.st_ok, { n: record.reset_days });
    if (record?.reset === 'unconfirmed') return t.st_wait;
    return record?.reset === 'app' ? t.st_app : t.saved;
  }

  _click(ev) {
    var el = ev.composedPath().find((n) => n?.dataset?.act);
    if (!el) return;
    var t = this._t();
    var act = el.dataset.act;
    // Where a form is opened from: the page goes back there once it is closed.
    if (el.dataset.item) this._from = el.dataset.item;
    else if (act === 'new' || act === 'w-new') this._from = null;
    if (act.startsWith('w-')) this._warrantyClick(act, el, t);
    else if (act === 'tab') this._setTab(el.dataset.tab);
    else if (act === 'filter') {
      this._filter = el.dataset.filter;
      this._render();
    } else if (act === 'fold-ok') {
      this._okFolded = el.getAttribute('aria-expanded') === 'true';
      try {
        localStorage.setItem(MTP_OK_KEY, this._okFolded ? '1' : '0');
      } catch (_err) {}
      this._render();
    } else if (act === 'done') {
      var item = (this._data?.items || []).find((x) => x.id === el.dataset.item);
      // A SmartTub reminder: asked first whether to reset it in SmartTub too (Done here alone leaves it due there).
      if (item && item.reset_service != null) {
        this._form = null;
        this._reset = { item: item.id, name: item.name, service: !!item.reset_service, asked: item.asked, days: item.reset_days ?? '', snoozable: !!item.snooze_service, snooze: 10, main: item.reset_main };
        this._render();
      } else {
        // A task up to date keeps its button: a double tap is one line in the history, not two.
        var doing = el.dataset.item;
        this._doing ??= new Set();
        if (this._doing.has(doing)) return;
        this._doing.add(doing);
        this._ws({ type: 'maintenance/done', item: doing }, t.saved).finally(() => this._doing.delete(doing));
      }
    } else if (act === 'reset-cancel') {
      this._reset = null;
      this._render();
    } else if (act === 'reset-snooze') {
      // Postponed in SmartTub (10 to 120 days), not done: nothing goes into the history.
      var z = this._reset;
      var span = Number(z?.snooze);
      if (!z || z.busy) return;
      if (!(Number.isInteger(span) && span >= 10 && span <= 120)) {
        z.snoozeInvalid = true;
        this._render();
        return;
      }
      z.busy = true;
      this._render();
      this._ws({ type: 'maintenance/snooze', item: z.item, days: span }, (res) => (res?.confirmed ? mtpFill(t.st_snoozed, { n: res.days }) : t.st_wait)).finally(() => {
        this._reset = null;
        this._render();
      });
    } else if (act === 'reset-done' || act === 'reset-here') {
      var r = this._reset;
      if (!r || r.busy) return;
      var days = Number(r.days);
      var reset = r.service && act === 'reset-done';
      if (reset && !(Number.isInteger(days) && days >= 30 && days <= 365)) {
        r.invalid = true;
        this._render();
        return;
      }
      r.busy = true;
      this._render();
      var message = { type: 'maintenance/done', item: r.item };
      if (reset) message.days = days;
      this._ws(message, (record) => this._resetToast(record, t)).finally(() => {
        this._reset = null;
        this._render();
      });
    } else if (act === 'new') {
      this._reset = null;
      // Last done today by default; cleared, the task was never done and is due right away.
      this._form = Object.assign({}, MTP_BLANK, { last_done: this._today() });
      this._invalid = '';
      this._render();
    } else if (act === 'edit') {
      this._reset = null;
      var task = (this._data?.tasks || []).find((x) => `task:${x.id}` === el.dataset.item);
      this._form = task ? Object.assign({}, task) : null;
      this._invalid = '';
      this._render();
    } else if (act === 'cancel') {
      this._form = null;
      this._invalid = '';
      this._render();
    } else if (act === 'save-task') {
      var form = this._form;
      var counted = form.unit === 'usage';
      var level = form.unit === 'level';
      // Kept open, the missing field outlined: a task counted by a sensor needs its sensor.
      if (!form?.name?.trim() || ((counted || level) && !form.source)) {
        this._invalid = !form?.name?.trim() ? 'name' : 'source';
        this._render();
        return;
      }
      this._form = null;
      this._invalid = '';
      var payload = { name: form.name.trim(), every: Number(form.every) || 1, unit: form.unit, category: form.category, repeat: form.repeat || 'after_done' };
      if (counted || level) payload.source = form.source;
      if (level) {
        // A level may be 0 or below; it has neither rhythm nor last time.
        payload.every = Number(form.every) || 0;
        payload.direction = form.direction || 'above';
      }
      if (form.id) payload.id = form.id;
      if (!level || form.last_done) payload.last_done = form.last_done || null;
      var icon = String(form.icon || '').trim();
      if (/^[a-z0-9-]+:[a-z0-9-]+$/.test(icon)) payload.icon = icon;
      this._ws({ type: 'maintenance/task', task: payload }, t.saved);
    } else if (act === 'delete') {
      var id = this._form?.id;
      this._form = null;
      if (id) this._ws({ type: 'maintenance/delete_task', task: id }, t.saved);
    } else if (act === 'remind') this._ws({ type: 'maintenance/remind' }, t.sent);
    else if (act === 'save') {
      var draft = this._draft;
      this._draft = {};
      this._ws({ type: 'maintenance/save', options: draft }, t.saved);
    }
  }

  _today() {
    var now = new Date();
    return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;
  }

  /** Home Assistant's devices by name, for the form's suggestions (its services are not equipment). */
  _devicesByName() {
    return Object.values(this._hass?.devices || {})
      .filter((d) => d.entry_type !== 'service' && !d.disabled_by)
      .map((d) => ({ id: d.id, name: String(d.name_by_user || d.name || '').trim() }))
      .filter((d) => d.name)
      .sort((a, b) => a.name.localeCompare(b.name));
  }

  _warrantyClick(act, el, t) {
    var w = (this._data?.warranties || []).find((x) => x.id === el.dataset.item);
    var f = this._warranty;
    if (act === 'w-new' || act === 'w-edit') {
      this._warranty = w ? mtpWForm(w) : mtpWBlank(this._today());
      this._invalid = '';
      this._render();
    } else if (act === 'w-cancel') {
      this._warranty = null;
      this._invalid = '';
      this._render();
    } else if (act === 'w-later' && w) this._ws({ type: 'maintenance/snooze_warranty', warranty: w.id, days: 7 }, t.saved);
    else if (act === 'w-open' && w) this._openFile(w.id, el.dataset.doc);
    else if (act === 'w-drop' && f) {
      if (f.picked[el.dataset.doc]) delete f.picked[el.dataset.doc];
      else f.dropped = [...(f.dropped || []), el.dataset.doc];
      this._render();
    } else if ((act === 'w-delete' || act === 'w-keep') && f?.id) {
      // Asked first: the invoice and the manual go with it.
      f.deleting = act === 'w-delete';
      this._render();
      this.shadowRoot?.querySelector('[data-act="w-keep"]')?.focus?.();
    } else if (act === 'w-delete-yes' && f?.id && f.deleting) {
      this._warranty = null;
      this._ws({ type: 'maintenance/delete_warranty', warranty: f.id }, t.saved);
    } else if (act === 'w-save' && f && !this._wbusy) this._saveWarranty(f, t);
  }

  // A file is served to a signed-in administrator only: opened with an address signed for a few seconds. The tab is
  // opened at once (a browser refuses one opened after waiting), then sent there.
  async _openFile(id, doc) {
    var tab = window.open('', '_blank');
    try {
      var signed = await this._hass.callWS({ type: 'auth/sign_path', path: `/api/maintenance/warranty/${id}/${doc}` });
      var url = this._hass.hassUrl ? this._hass.hassUrl(signed.path) : signed.path;
      if (tab) {
        tab.opener = null;
        tab.location.href = url;
      } else location.assign(url);
    } catch (err) {
      tab?.close();
      this._tell(`${this._t().error}: ${err?.message || err}`);
    }
  }

  _tell(text) {
    this._toast = text;
    clearTimeout(this._toastTimer);
    this._toastTimer = setTimeout(() => {
      this._toast = '';
      this._render();
    }, 6000);
    this._render();
  }

  // Saves the warranty, then its files. The form stays open on an error, the field at fault outlined.
  async _saveWarranty(f, t) {
    var name = String(f.name || '').trim();
    var months = Number(f.length) * (f.unit === 'years' ? 12 : 1);
    this._invalid = !name ? 'name' : !f.bought ? 'bought' : !(Number.isInteger(months) && months > 0 && months <= 600) ? 'months' : '';
    if (this._invalid) {
      this._render();
      return;
    }
    var device = this._devicesByName().find((d) => d.name === name);
    var warranty = { name, type: f.type, bought: f.bought, months, remind: f.remind === '' ? 60 : Number(f.remind), support: f.support || '', invoice: f.invoice || '', manual: f.manual || '', device_id: device?.id || null };
    if (f.id) warranty.id = f.id;
    this._wbusy = true;
    this._render();
    try {
      f.id = (await this._hass.callWS({ type: 'maintenance/warranty', warranty })).id;
      for (var doc of ['invoice', 'manual']) {
        var file = f.picked[doc];
        if (!file && !(f.dropped || []).includes(doc)) continue;
        var answer = await this._hass.fetchWithAuth(`/api/maintenance/warranty/${f.id}/${doc}`, file ? { method: 'POST', body: file } : { method: 'DELETE' });
        if (!answer.ok) {
          this._invalid = doc;
          throw new Error(answer.status === 413 ? t.w_big : answer.status === 415 ? t.w_bad_type : `HTTP ${answer.status}`);
        }
        delete f.picked[doc];
      }
      this._warranty = null;
      this._toast = t.saved;
      clearTimeout(this._toastTimer);
      this._toastTimer = setTimeout(() => {
        this._toast = '';
        this._render();
      }, 2500);
    } catch (err) {
      var known = ['name', 'bought', 'months', 'remind', 'support', 'invoice', 'manual'];
      if (err?.code === 'invalid' && known.includes(err.message)) this._invalid = err.message;
      this._tell(`${t.error}: ${err?.code === 'invalid' ? t.w_invalid : err?.message || err}`);
    } finally {
      this._wbusy = false;
    }
    await this._load();
  }

  _input(ev) {
    var wfield = ev.target?.dataset?.wfield;
    if (wfield && this._warranty) {
      this._warranty[wfield] = ev.target.value;
      return;
    }
    var typed = ev.target?.dataset?.reset;
    if ((typed === 'days' || typed === 'snooze') && this._reset) {
      this._reset[typed] = ev.target.value;
      return;
    }
    var field = ev.target?.dataset?.field;
    if (field && this._form) this._form[field] = ev.target.value;
  }

  _change(ev) {
    var el = ev.target;
    if (this._warranty && (el?.dataset?.wfield || el?.dataset?.wfile)) {
      if (el.dataset.wfile) {
        if (el.files?.[0]) this._warranty.picked[el.dataset.wfile] = el.files[0];
      } else this._warranty[el.dataset.wfield] = el.value;
      this._invalid = '';
      this._render();
      return;
    }
    if (el?.dataset?.reset && this._reset) {
      this._reset[el.dataset.reset] = el.value;
      this._reset.invalid = this._reset.snoozeInvalid = false;
      this._render();
      return;
    }
    if (el?.dataset?.field && this._form) {
      this._form[el.dataset.field] = el.value;
      if (this._invalid === el.dataset.field && el.value) {
        this._invalid = '';
        this._render();
      }
      // Counted by a sensor or not: the counter field comes or goes.
      if (el.dataset.field === 'unit') this._render();
      return;
    }
    if (el?.dataset?.track) {
      var ignored = new Set(this._options().ignored || []);
      if (el.checked) ignored.delete(el.dataset.track);
      else ignored.add(el.dataset.track);
      this._ws({ type: 'maintenance/save', options: { ignored: [...ignored] } }, this._t().saved);
      return;
    }
    var key = el?.dataset?.key;
    if (!key) return;
    this._draft[key] = el.type === 'number' ? Number(el.value) : el.value || null;
    this._render();
  }

  // An item's line: when it is due or how much is left, and how often.
  _line(item, t) {
    // No reading is not an empty consumable: since when, and how much was left then (#72).
    if (item.status === 'unavailable') {
      if (!item.seen) return t.no_reading;
      var known = mtpFill(t.no_reading_since, { when: this._when(`${item.seen.date}T12:00:00`) });
      return item.seen.percent == null ? known : `${known} · ${mtpFill(t.last_known, { p: item.seen.percent })}`;
    }
    var d = item.days_left;
    var when = d == null ? '' : d < 0 ? mtpFill(t.overdue_days, { n: -d }) : d === 0 ? t.due_today : d < 60 ? mtpFill(t.in_days, { n: d }) : mtpFill(t.in_months, { n: Math.round(d / 30) });
    if (item.unit === 'days' && item.kind !== 'task') return mtReminderDetail(item, when, this._hass?.locale?.language || this._hass?.language);
    if (item.state) return item.state === 'problem' ? t.attention : '';
    if (item.kind === 'task') return mtTaskDetail(item, t, when, this._hass?.locale?.language || this._hass?.language);
    var left = item.percent != null ? mtpFill(t.left_pct, { p: item.percent }) : '';
    var pace = d != null ? mtpFill(t.left_days, { n: d }) : item.hours != null ? mtpFill(t.left_hours, { n: item.hours }) : '';
    return item.value <= 0 ? t.empty : [left, pace].filter(Boolean).join(' · ');
  }

  /** The top bar folds on scroll into one bar with the tabs as icon pills (see maintenancePanelFold). */
  _attachFold() {
    this._fold?.detach();
    this._fold = maintenancePanelFold(this, {
      top: ".top",
      tabs: ".tabbar",
      tab: ".tab",
      key: (b) => b.dataset.tab,
      icons: { due: "mdi:clipboard-check-outline", warranties: "mdi:shield-check-outline", calendar: "mdi:calendar-month-outline", history: "mdi:history", settings: "mdi:cog" },
      badge: ".cnt",
      name: ".top .title",
      sub: ".top .subtitle",
      icon: ".top .ico",
      status: ".top .pill",
      acts: ".top .round",
      accent: "#0d9488",
      mount: this._box,
      css: ":host([pf-folded]) .top, :host([pf-folded]) .tabbar { display:none !important; }",
      menu: () => ({ hass: this._hass, narrow: this._narrow, show: Boolean(this._narrow) }),
    });
  }

  /** What the top bar's scene follows (see scenes.js). */
  _sceneData(tone, t) {
    var d = this._data || {};
    return {
      tone,
      t,
      warranties: d.warranties || [],
      history: d.history || [],
      options: this._options(),
      now: new Date(),
      south: this._hass.config?.latitude < 0,
      lang: this._hass.locale?.language || this._hass.language || 'en',
    };
  }

  _render() {
    if (!this._hass) return;
    var t = this._t();
    var d = this._data;
    var counts = d?.counts || {};
    var tone = counts.overdue ? 'bad' : counts.soon ? 'warn' : 'ok';
    var found = (d?.items || []).filter((i) => i.kind === 'consumable').length;
    var subtitle = d ? mtpFill(t.subtitle, { n: counts.tracked || 0, a: found, b: (d.tasks || []).length }) : '';
    var body = !d ? `<div class="empty">${mtpEsc(this._error || '…')}</div>` : this[`_${this._tab}`](d, t);
    var dark = !!this._hass.themes?.darkMode;
    // The warranties about to end, in the pill of their own tab.
    var ending = (d?.warranties || []).filter((w) => w.status === 'soon').length;
    var onWarranties = this._tab === 'warranties';
    if (onWarranties) tone = ending ? 'warn' : 'ok';
    var pill = onWarranties
      ? ending
        ? `${t.w_soon}: ${ending}`
        : t.all_good
      : counts.overdue
      ? mtpFill(t.overdue_n, { n: counts.overdue })
      : counts.soon
        ? mtpFill(t.soon_n, { n: counts.soon })
        : t.all_good;
    // The top bar hidden (option hide_header, as on the other ha-* panels): the tabs stay, with the menu button at
    // their left and the round button at their right.
    this._phone?.();
    var mode = d?.options?.hide_header || 'off';
    var bare = mode === 'all' || (mode === 'non_admin' && this._hass.user?.is_admin === false);
    var menuButton = this._narrow ? '<ha-menu-button class="menu"></ha-menu-button>' : '';
    var add = `<button class="round" type="button" data-act="${onWarranties ? 'w-new' : 'new'}" title="${mtpEsc(onWarranties ? t.w_add : t.add_task)}" aria-label="${mtpEsc(onWarranties ? t.w_add : t.add_task)}"><ha-icon icon="mdi:plus"></ha-icon></button>`;
    var html = `<style>${MaintenancePanel.styles()}${MTP_SCENES_CSS}${MTP_W_CSS}${MTP_BAND_CSS}${MAINTENANCE_PHONE_CSS}</style>
      <div class="page tone-${tone} on-${this._tab}${dark ? ' night' : ''}${bare ? ' bare' : ''}">
        ${bare ? '' : `<header class="top">
          ${mtpScene(this._tab, dark, this._sceneData(tone, t))}
          <div class="ground"></div>
          <div class="bar">
            ${menuButton}
            <span class="ico"><ha-icon icon="mdi:wrench-clock"></ha-icon></span>
            <span class="htxt"><span class="trow"><span class="title">${mtpEsc(t.title)}</span>${d ? `<span class="pill">${mtpEsc(pill)}</span>` : ''}</span><span class="subtitle">${mtpEsc(subtitle)}</span></span>
            ${add}
          </div>
        </header>`}
        <div class="tabbar">${bare ? menuButton : ''}<nav class="tabs" role="tablist">${MTP_TABS.map((tab) => `<button type="button" role="tab" class="tab${tab === this._tab ? ' on' : ''}" aria-selected="${tab === this._tab}" data-act="tab" data-tab="${tab}">${mtpEsc(t[`tab_${tab}`])}</button>`).join('')}</nav>${bare ? `<span class="tb-side">${add}</span>` : ''}</div>
        <main class="wrap" data-key="tab-${this._tab}">${this._form ? this._editor(t) : ''}${this._reset ? this._resetBox(t) : ''}${this._warranty ? mtpWEditor(this._warranty, t, this._invalid, this._devicesByName(), this._wbusy) : ''}${body}</main>
        ${this._toast ? `<div class="toast">${mtpEsc(this._toast)}</div>` : ''}
      </div>`;
    if (html !== this._html) {
      this._html = html;
      var tpl = document.createElement('template');
      tpl.innerHTML = html;
      // Drawn into a box of its own: the folded top bar stays beside it, out of the diff
      if (!this._box) {
        this._box = document.createElement('div');
        this._box.className = 'mt-box';
        this.shadowRoot.append(this._box);
      }
      mtpSync(this._box, tpl.content, this.shadowRoot.activeElement);
      this._reveal();
    }
    // The top bar folds on scroll; set up again when the top bar comes back (option Hide the top bar)
    var top = this.shadowRoot.querySelector('.top');
    if (top !== this._foldTop) {
      this._foldTop = top;
      this._attachFold();
    }
    var menu = this.shadowRoot.querySelector('ha-menu-button');
    if (menu) {
      menu.hass = this._hass;
      menu.narrow = this._narrow;
    }
  }


  _row(item, t, todo) {
    var tone = MTP_TONE[item.status] || 'ok';
    var tag = item.kind === 'task' ? t.manual : item.device || item.source || '—';
    var actions = [
      item.kind === 'task' ? `<button class="btn ghost" type="button" data-act="edit" data-item="${mtpEsc(item.id)}" aria-label="${mtpEsc(t.edit)}"><ha-icon icon="mdi:pencil-outline"></ha-icon><span>${mtpEsc(t.edit)}</span></button>` : '',
      todo ? `<button class="btn" type="button" data-act="done" data-item="${mtpEsc(item.id)}">${mtpEsc(t.done)}</button>` : '',
    ].join('');
    return `<div class="row r-${tone}" data-key="${mtpEsc(item.id)}"><span class="dot"><ha-icon icon="${mtpEsc(item.icon || 'mdi:wrench')}"></ha-icon></span>
      <span class="txt"><span class="nm">${mtpEsc(item.short || item.name)}</span><span class="sub">${mtpEsc(this._line(item, t))}</span></span>
      <span class="tag" title="${mtpEsc(item.source || '')}"><ha-icon icon="${mtpEsc(mtpDeviceIcon(item))}"></ha-icon><span class="tagt">${mtpEsc(tag)}</span></span><span class="acts">${actions}</span></div>`;
  }

  // What is up to date, by device (the manual tasks together): a card each, a compact line and a gauge per item. A task
  // can be done ahead of its date.
  _devices(list, t) {
    var groups = new Map();
    for (var i of list) {
      // By device id: two devices with the same name stay apart.
      var key = i.kind === 'task' ? '\u0000tasks' : i.device_id || i.device || `\u0000${i.source || 'other'}`;
      if (!groups.has(key)) groups.set(key, { key, name: i.kind === 'task' ? t.f_tasks : i.device || i.source || t.cat_other, tag: i.kind === 'task' ? '' : i.source, icon: mtpDeviceIcon(i), items: [] });
      groups.get(key).items.push(i);
    }
    var gauge = (i) => (i.percent != null ? `<span class="gauge"><span style="width:${Math.max(2, Math.min(100, i.percent))}%"></span></span>` : '');
    var line = (i) => `<div class="cline" data-key="${mtpEsc(i.id)}"><span class="dot"><ha-icon icon="${mtpEsc(i.icon || 'mdi:wrench')}"></ha-icon></span>
      <span class="txt"><span class="nm">${mtpEsc(i.short || i.name)}</span><span class="sub">${mtpEsc(this._line(i, t))}</span>${gauge(i)}</span>
      ${i.kind === 'task' ? `<span class="acts"><button class="btn ghost" type="button" data-act="edit" data-item="${mtpEsc(i.id)}" aria-label="${mtpEsc(t.edit)}"><ha-icon icon="mdi:pencil-outline"></ha-icon><span>${mtpEsc(t.edit)}</span></button><button class="btn" type="button" data-act="done" data-item="${mtpEsc(i.id)}">${mtpEsc(t.done)}</button></span>` : ''}</div>`;
    return `<div class="dgrid">${[...groups.values()].map((g) => `<section class="dcard" data-key="dev-${mtpEsc(g.key)}"><div class="dhead"><span class="dico"><ha-icon icon="${mtpEsc(g.icon)}"></ha-icon></span><span class="gname">${mtpEsc(g.name)}</span>
      ${g.tag && g.tag !== g.name ? `<span class="tag dtag">${mtpEsc(g.tag)}</span>` : ''}<span class="grow"></span><span class="gcount">${g.items.length}</span></div>${g.items.map(line).join('')}</section>`).join('')}</div>`;
  }

  // What is up to date folds under its title: at first on a phone, where what is to do comes first; then as it was left
  // in this browser (#72).
  _upToDate(list, t) {
    var folded = this._okFolded ?? (this.clientWidth || globalThis.innerWidth || 1000) < 600;
    return `<h2 class="okh"><button class="okb" type="button" data-act="fold-ok" aria-expanded="${!folded}"><span>${mtpEsc(t.g_ok)}</span><span class="okn">${list.length}</span><ha-icon icon="mdi:chevron-down"></ha-icon></button></h2>${folded ? '' : this._devices(list, t)}`;
  }

  _due(d, t) {
    var c = d.counts || {};
    var o = this._options();
    var figures = [
      [c.overdue, t.c_overdue, c.overdue ? 'bad' : ''],
      [c.soon, t.c_soon, c.soon ? 'warn' : ''],
      [c.ok, t.c_ok],
      [c.done_month, t.c_done_month],
    ];
    var cats = MTP_CATEGORIES.filter((k) => (d.items || []).some((i) => i.category === k));
    var filters = ['all', 'consumables', 'tasks', ...cats];
    var picked = mtpPicked(filters, this._filter);
    var label = (f) => t[`f_${f}`] || t[`cat_${f}`];
    var keep = (i) =>
      picked === 'all' || (picked === 'consumables' ? i.kind === 'consumable' : picked === 'tasks' ? i.kind === 'task' : i.category === picked);
    var items = (d.items || []).filter(keep);
    var todo = items.filter((i) => i.status === 'overdue' || i.status === 'soon');
    var fine = items.filter((i) => i.status === 'ok');
    var gone = items.filter((i) => i.status === 'unavailable');
    var group = (title, list, isTodo) => mtpList(title, list.map((i) => this._row(i, t, isTodo)));
    var band = mtpBand({
      icon: 'mdi:clipboard-check-outline',
      tone: c.overdue ? 'bad' : c.soon ? 'warn' : 'ok',
      title: t.tab_due,
      help: `${t.c_soon}: ${mtpFill(t.soon_hint, { d: o.soon_days ?? 14, p: o.soon_percent ?? 15 })}`,
      figures,
      below: mtpFilters(filters, picked, label),
    });
    return `${band}
      ${items.length ? group(t.g_todo, todo, true) + (fine.length ? this._upToDate(fine, t) : '') + group(t.no_reading, gone, false) : `<div class="empty">${mtpEsc(t.nothing)}</div>`}`;
  }

  // The sensors that measure something, for a task due at a level.
  _sensors() {
    return Object.values(this._hass?.states || {})
      .filter((s) => s.entity_id.startsWith('sensor.') && s.state !== '' && Number.isFinite(Number(s.state)) && (s.attributes.unit_of_measurement || s.attributes.state_class))
      .map((s) => ({ entity_id: s.entity_id, name: s.attributes.friendly_name || s.entity_id, unit: s.attributes.unit_of_measurement }))
      .sort((a, b) => a.name.localeCompare(b.name));
  }

  _editor(t) {
    var f = this._form;
    var counted = f.unit === 'usage';
    var level = f.unit === 'level';
    var counters = level ? this._sensors() : this._data?.counters || [];
    if (f.source && !counters.some((c) => c.entity_id === f.source)) counters = [{ entity_id: f.source, name: f.source }, ...counters];
    var opt = (value, text, current) => `<option value="${value}"${String(value) === String(current) ? ' selected' : ''}>${mtpEsc(text)}</option>`;
    return `<section class="card form editor" data-key="editor-${mtpEsc(f.id || 'new')}"><h2>${mtpEsc(f.id ? t.edit : t.add_task)}</h2>
      <div class="grid4">
        <label class="field wide${this._invalid === 'name' ? ' invalid' : ''}"><span>${mtpEsc(t.f_name)}</span><input type="text" maxlength="80" data-field="name" value="${mtpEsc(f.name)}"></label>
        ${level ? `<label class="field span2"><span>${mtpEsc(t.f_when)}</span><select data-field="direction">${['above', 'below'].map((v) => opt(v, t[`d_${v}`], f.direction || 'above')).join('')}</select></label>` : ''}
        <label class="field"><span>${mtpEsc(level ? t.f_limit : t.f_every)}</span><input type="number" min="${level ? '-1000000' : counted ? '0.1' : '1'}" max="${level || counted ? '1000000' : '999'}" step="${level || counted ? 'any' : '1'}" data-field="every" value="${mtpEsc(f.every)}"></label>
        <label class="field"><span>${mtpEsc(t.f_unit)}</span><select data-field="unit">${['days', 'weeks', 'months', 'usage', 'level'].map((u) => opt(u, t[`u_${u}`], f.unit)).join('')}</select></label>
        ${counted || level ? `<label class="field span2${this._invalid === 'source' ? ' invalid' : ''}"><span>${mtpEsc(level ? t.ed_entity : t.f_source)}</span><select data-field="source">${counters.length ? `<option value=""></option>${counters.map((c) => opt(c.entity_id, `${c.name}${c.unit ? ` (${c.unit})` : ''}`, f.source)).join('')}` : `<option value="">${mtpEsc(t.no_counter)}</option>`}</select></label>` : ''}
        ${level ? '' : `<label class="field"><span>${mtpEsc(t.f_repeat)}</span><select data-field="repeat">${['after_done', 'every'].map((r) => opt(r, t[`r_${r}`], f.repeat || 'after_done')).join('')}</select></label>`}
        <label class="field"><span>${mtpEsc(t.f_category)}</span><select data-field="category">${MTP_CATEGORIES.map((k) => opt(k, t[`cat_${k}`], f.category)).join('')}</select></label>
        ${level ? '' : `<label class="field"><span>${mtpEsc(t.f_last)}</span><input type="date" data-field="last_done" value="${mtpEsc(f.last_done || '')}"></label>`}
        <label class="field"><span>${mtpEsc(t.f_icon)}</span><input type="text" maxlength="60" placeholder="mdi:wrench" data-field="icon" value="${mtpEsc(f.icon || '')}"></label>
      </div>
      <div class="actions">${f.id ? `<button class="btn danger" type="button" data-act="delete">${mtpEsc(t.delete)}</button>` : ''}<span class="grow"></span>
        <button class="btn ghost" type="button" data-act="cancel">${mtpEsc(t.cancel)}</button>
        <button class="btn primary" type="button" data-act="save-task">${mtpEsc(t.save)}</button></div></section>`;
  }

  // Marking a SmartTub reminder done: at the top, like the task editor. After a reset that was never confirmed, the box
  // says so and the main button is the one that sends nothing. A button for each: here only, or here and in SmartTub
  // (#71). Its reset is offered when SmartTub's action
  // is there (with the days it last started a cycle from), otherwise a reminder to confirm it in the SmartTub app.
  _resetBox(t) {
    var r = this._reset;
    var off = r.busy ? ' disabled' : '';
    // The main button: the one that sends nothing when it is set so, or after a request never confirmed.
    var here = r.asked || r.main === 'here';
    return `<section class="card form editor" data-key="reset-${mtpEsc(r.item)}"><h2>${mtpEsc(r.name)}</h2>
      ${r.service && r.asked ? `<p class="note st-asked">${mtpEsc(mtpFill(t.st_asked, { n: r.asked.days, when: this._when(r.asked.time) }))}</p>` : ''}
      ${r.service ? `<label class="field narrow${r.invalid ? ' invalid' : ''}"><span>${mtpEsc(t.st_days)}</span><input type="number" min="30" max="365" step="1" placeholder="30–365" data-reset="days" value="${mtpEsc(r.days)}"${off}></label>` : ''}
      <p class="note">${mtpEsc(t.st_note)}</p>
      <div class="actions st-acts"><span class="grow"></span>
        <button class="btn ghost" type="button" data-act="reset-cancel"${off}>${mtpEsc(t.cancel)}</button>
        ${r.service ? `<button class="btn${here ? ' primary' : ''}" type="button" data-act="reset-here"${off}>${mtpEsc(t.st_here)}</button>
        <button class="btn${here ? '' : ' primary'}" type="button" data-act="reset-done"${off}>${mtpEsc(r.busy ? '…' : t.st_both)}</button>` : `<button class="btn primary" type="button" data-act="reset-here"${off}>${mtpEsc(r.busy ? '…' : t.done)}</button>`}</div>
      ${r.snoozable ? `<div class="actions st-snooze"><label class="field narrow${r.snoozeInvalid ? ' invalid' : ''}"><span>${mtpEsc(t.st_snooze_days)}</span><input type="number" min="10" max="120" step="1" placeholder="10–120" data-reset="snooze" value="${mtpEsc(r.snooze)}"${off}></label>
        <button class="btn" type="button" data-act="reset-snooze"${off}>${mtpEsc(t.st_snooze)}</button></div>` : ''}</section>`;
  }

  _warranties(d, t) {
    return mtpWTab(d.warranties || [], this._filter, t, this._hass.locale?.language || this._hass.language || 'en');
  }

  _calendar(d, t) {
    var lang = this._hass.locale?.language || 'en';
    var today = new Date(Date.now());
    var dated = (d.items || []).filter((i) => i.days_left != null && i.days_left <= 30).sort((a, b) => a.days_left - b.days_left);
    // Counted among what the list shows: an item overdue without a date is on Due only. A task never done is overdue
    // with today's date.
    // Each item in one period only: late, the next 7 days, days 8 to 30 (#72).
    var periods = [
      [t.c_overdue, dated.filter((i) => i.status === 'overdue')],
      [t.cal_next7, dated.filter((i) => i.status !== 'overdue' && i.days_left <= 7)],
      [t.cal_8_30, dated.filter((i) => i.status !== 'overdue' && i.days_left > 7)],
    ];
    var [late, week, later] = periods.map(([, list]) => list.length);
    var marks = dated
      .map((i) => {
        var at = Math.max(0, Math.min(30, i.days_left)) / 30;
        return `<span class="mark m-${MTP_TONE[i.status]}" style="left:${(at * 100).toFixed(2)}%" title="${mtpEsc(i.name)}"></span>`;
      })
      .join('');
    var day = (n) => {
      return mtpDate(new Date(today.getFullYear(), today.getMonth(), today.getDate() + n), lang, { weekday: 'short', day: 'numeric', month: 'short' });
    };
    var band = mtpBand({
      icon: 'mdi:calendar-month-outline',
      tone: late ? 'bad' : week ? 'warn' : 'ok',
      title: t.tab_calendar,
      help: t.cal_help,
      figures: [
        [late, t.c_overdue, late ? 'bad' : ''],
        [week, t.cal_next7, week ? 'warn' : ''],
        [later, t.cal_8_30],
      ],
      below: `<div><div class="line"><span class="track"></span>${marks}</div>
        <div class="scale"><span>${mtpEsc(t.today)}</span><span>+15</span><span>+30</span></div></div>`,
    });
    var row = (i) => `<div class="row r-${MTP_TONE[i.status]}" data-key="${mtpEsc(i.id)}"><span class="date">${mtpEsc(day(i.days_left))}</span><span class="dot"><ha-icon icon="${mtpEsc(i.icon || 'mdi:wrench')}"></ha-icon></span><span class="txt"><span class="nm">${mtpEsc(i.name)}</span><span class="sub">${mtpEsc(this._line(i, t))}</span></span><span class="acts"><button class="btn" type="button" data-act="done" data-item="${mtpEsc(i.id)}">${mtpEsc(t.done)}</button></span></div>`;
    return `${band}${periods.map(([title, list]) => mtpList(title, list.map(row))).join('') || `<div class="empty">${mtpEsc(t.no_due)}</div>`}`;
  }

  _when(time) {
    try {
      return new Date(time).toLocaleDateString(this._hass.locale?.language || 'en', { day: 'numeric', month: 'short' });
    } catch (_err) {
      return String(time).slice(0, 10);
    }
  }

  // A SmartTub reminder's line in the history: reset there, sent but not confirmed, or to confirm in its app.
  _resetLine(h, t) {
    if (h.reset === 'confirmed') return mtpFill(t.h_reset, { n: h.reset_days });
    if (h.reset === 'unconfirmed') {
      return [mtpFill(t.h_wait, { n: h.reset_days }), h.seen ? mtpFill(t.h_seen, { n: h.seen.days, when: this._when(h.seen.time) }) : ''].filter(Boolean).join(' · ');
    }
    return h.reset === 'app' ? t.h_app : '';
  }

  // What the sensor of a task due at a level read when it was done, then some days later.
  _measureLine(h, lang) {
    if (h.before == null) return '';
    return [h.before, h.after].filter((v) => v != null).map((v) => `${mtNum(v, lang)} ${h.unit || ''}`.trim()).join(' → ');
  }

  _history(d, t) {
    var lang = this._hass.locale?.language || 'en';
    var all = d.history || [];
    if (!all.length) return `<div class="empty">${mtpEsc(t.h_empty)}</div>`;
    var tasks = all.filter((h) => h.kind === 'task').length;
    var filters = tasks && tasks < all.length ? ['all', 'consumables', 'tasks'] : [];
    var picked = mtpPicked(filters, this._filter);
    var seen = new Map();
    // By month, the latest first, as the history comes.
    var months = new Map();
    for (var h of all) {
      if (picked !== 'all' && (h.kind === 'task') !== (picked === 'tasks')) continue;
      // A line of its own for each record, two alike told apart: a new one is added above, the others stay.
      var key = `${h.time}|${h.name}`;
      seen.set(key, (seen.get(key) || 0) + 1);
      var month = mtpDate(h.time, lang, { month: 'long', year: 'numeric' });
      if (!months.has(month)) months.set(month, []);
      months.get(month).push(`<div class="row r-ok" data-key="${mtpEsc(`${key}|${seen.get(key)}`)}"><span class="dot"><ha-icon icon="${h.kind === 'task' ? 'mdi:check' : 'mdi:autorenew'}"></ha-icon></span>
        <span class="txt"><span class="nm">${mtpEsc(h.name)}</span><span class="sub">${mtpEsc([mtpDate(h.time, lang, { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }), h.by ? mtpFill(t.h_by, { who: h.by }) : '', this._resetLine(h, t), this._measureLine(h, lang)].filter(Boolean).join(' · '))}</span></span>
        <span class="tag">${mtpEsc(h.kind === 'task' ? t.f_tasks : t.f_consumables)}</span></div>`);
    }
    var band = mtpBand({
      icon: 'mdi:history',
      tone: 'ok',
      title: t.tab_history,
      help: t.h_help,
      figures: [
        [d.counts?.done_month, t.c_done_month],
        [all.length - tasks, t.f_consumables],
        [tasks, t.f_tasks],
      ],
      below: mtpFilters(filters, picked, (f) => t[`f_${f}`]),
    });
    return band + [...months].map(([month, rows]) => mtpList(month, rows)).join('');
  }

  _settings(d, t) {
    var o = this._options();
    var dirty = Object.keys(this._draft).length > 0;
    var found = (d.found || [])
      .map((f) => `<label class="check"><input type="checkbox" data-track="${mtpEsc(f.entity_id)}"${f.ignored ? '' : ' checked'}><span class="txt"><span class="nm">${mtpEsc(f.name)}</span><span class="sub">${mtpEsc([f.source, t[`cat_${f.category}`]].filter(Boolean).join(' · '))}</span></span></label>`)
      .join('');
    return `<div class="cols"><section class="col"><h2>${mtpEsc(t.s_thresholds)}</h2><div class="card form">
        <label class="field"><span>${mtpEsc(t.s_soon_days)}</span><input type="number" min="0" max="365" data-key="soon_days" value="${mtpEsc(o.soon_days ?? 14)}"></label>
        <label class="field"><span>${mtpEsc(t.s_soon_percent)}</span><input type="number" min="0" max="100" data-key="soon_percent" value="${mtpEsc(o.soon_percent ?? 15)}"></label>
        <h2>${mtpEsc(t.s_reminders)}</h2>
        <label class="field"><span>${mtpEsc(t.s_time)}</span><input type="time" data-key="reminder_time" value="${mtpEsc(o.reminder_time || '09:00')}"></label>
        <label class="field"><span>${mtpEsc(t.s_service)}</span><select data-key="notify_service"><option value="">${mtpEsc(t.s_none)}</option>${(d.services || []).map((s) => `<option value="${mtpEsc(s)}"${s === o.notify_service ? ' selected' : ''}>${mtpEsc(s)}</option>`).join('')}</select></label>
        <h2>${mtpEsc(t.s_panel)}</h2>
        <label class="field"><span>${mtpEsc(t.settings_hide_header)}</span><select data-key="hide_header">${['off', 'all', 'non_admin'].map((v) => `<option value="${v}"${v === (o.hide_header || 'off') ? ' selected' : ''}>${mtpEsc(t[`hide_header_${v}`])}</option>`).join('')}</select><small class="hint">${mtpEsc(t.settings_hide_header_hint)}</small></label>
        <label class="field"><span>${mtpEsc(t.phone_header)}</span><select data-key="phone_header">${['normal', 'tall'].map((v) => `<option value="${v}"${v === (o.phone_header || 'normal') ? ' selected' : ''}>${mtpEsc(t[`phone_${v}`])}</option>`).join('')}</select></label>
        ${o.smarttub_main || (d.items || []).some((i) => i.reset_service != null) ? `<label class="field"><span>${mtpEsc(t.st_main)}</span><select data-key="smarttub_main">${['reset', 'here'].map((v) => `<option value="${v}"${v === (o.smarttub_main || 'reset') ? ' selected' : ''}>${mtpEsc(v === 'here' ? t.st_here : t.st_both)}</option>`).join('')}</select></label>` : ''}
        <div class="actions"><button class="btn ghost" type="button" data-act="remind"${o.notify_service ? '' : ' disabled'}>${mtpEsc(t.remind_now)}</button><span class="grow"></span>
          <button class="btn primary" type="button" data-act="save"${dirty ? '' : ' disabled'}>${mtpEsc(t.save)}</button></div>
      </div></section>
      <section class="col"><h2>${mtpEsc(t.s_found)}</h2><div class="card"><p class="text">${mtpEsc(t.s_found_text)}</p>${found || `<div class="empty">${mtpEsc(t.nothing)}</div>`}
        <p class="muted">Maintenance ${mtpEsc(d.version || MAINTENANCE_PANEL_VERSION)}</p></div></section></div>`;
  }

  static styles() {
    return `
      :host { display: block; --ok: var(--success-color, #43a047); --warn: var(--warning-color, #ffa600); --bad: var(--error-color, #db4437);
              --idle: var(--secondary-text-color, #727272); --accent: #0d9488; }
      .page { min-height: 100vh; background: transparent; color: var(--primary-text-color); }
      .page.tone-ok { --c: var(--accent); } .page.tone-warn { --c: var(--warn); } .page.tone-bad { --c: var(--bad); }
      .bar { position: absolute; left: 24px; right: 24px; top: 0; bottom: 10px; display: flex; align-items: center; gap: 12px; }
      .menu { color: #1f2937; } .night .menu { color: #f3f4f6; }
      .ico { flex: none; width: 40px; height: 40px; border-radius: 50%; display: grid; place-items: center; color: var(--c); --mdc-icon-size: 22px;
             background: color-mix(in srgb, var(--c) 18%, #fff); }
      .night .ico { background: color-mix(in srgb, var(--c) 30%, #153838); }
      .htxt { flex: 1; min-width: 0; display: flex; flex-direction: column; }
      .trow { display: flex; align-items: center; gap: 10px; min-width: 0; }
      .title { font-size: 20px; font-weight: 700; color: #1f2937; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; } .subtitle { font-size: 13px; color: #4b5563; }
      .night .title { color: #f3f4f6; } .night .subtitle { color: #cbd5e1; }
      .pill { flex: none; white-space: nowrap; font-size: 12px; font-weight: 600; padding: 4px 12px; border-radius: 999px; color: color-mix(in srgb, var(--c) 70%, #111); background: color-mix(in srgb, var(--c) 16%, #fff); }
      .round { flex: none; width: 40px; height: 40px; border-radius: 50%; display: grid; place-items: center; cursor: pointer; color: var(--c); --mdc-icon-size: 20px;
               border: 1px solid color-mix(in srgb, var(--c) 30%, transparent); background: rgba(255,255,255,.6); }
      .night .round { background: rgba(0,0,0,.25); }
      .round:focus-visible, .tab:focus-visible, .btn:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
      .tabbar { display: flex; align-items: center; gap: 8px; padding: 0 24px; border-bottom: 1px solid var(--divider-color, rgba(127,127,127,.2)); background: var(--card-background-color, #fff); }
      .bare .tabbar { padding: 0 12px 0 16px; } .bare .tabbar .menu { color: var(--primary-text-color); }
      .tabs { flex: 1; min-width: 0; display: flex; gap: 24px; overflow-x: auto; }
      .tb-side { flex: none; display: flex; align-items: center; } .tb-side .round { width: 36px; height: 36px; --c: var(--accent); background: transparent; }
      .hint { font-size: 12px; font-weight: 400; color: var(--secondary-text-color); }
      .tab { font: inherit; font-size: 14px; font-weight: 600; background: none; border: 0; padding: 14px 0; cursor: pointer; white-space: nowrap;
             color: var(--secondary-text-color); border-bottom: 3px solid transparent; }
      .tab.on { color: var(--primary-text-color); border-bottom-color: var(--accent); }
      .wrap { max-width: 1180px; margin: 0 auto; padding: 20px 24px 40px; display: flex; flex-direction: column; gap: 14px; }
      h2 { margin: 6px 0 0; font-size: 13px; font-weight: 700; letter-spacing: .04em; text-transform: uppercase; color: var(--secondary-text-color); }
      .card { background: var(--card-background-color, #fff); border-radius: 10px; box-shadow: var(--ha-card-box-shadow, 0 1px 3px rgba(0,0,0,.08)); }
      /* Buttons never filled (ha-* charter): an outline on a see-through face, the main action with an accent outline, the
         dangerous one in red. The 13 px text keeps the 14 px line of the former 12 px. */
      .dico { flex: none; width: 32px; height: 32px; border-radius: 50%; display: grid; place-items: center; --mdc-icon-size: 18px;
              color: var(--accent); background: color-mix(in srgb, var(--accent) 14%, transparent); }
      .row .tag { display: inline-flex; align-items: center; gap: 5px; flex: 0 1 auto; min-width: 0; max-width: 40%; } .row .tag ha-icon { flex: none; --mdc-icon-size: 14px; }
      .tagt { min-width: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
      @media (max-width: 520px) { .row .tag { display: none; } }
      .dgrid { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(340px, 100%), 1fr)); gap: 12px; align-items: start; }
      .dcard { background: var(--card-background-color, #fff); border-radius: 14px; box-shadow: var(--ha-card-box-shadow, 0 1px 3px rgba(0,0,0,.08)); overflow: hidden; }
      .dhead { display: flex; align-items: center; gap: 8px; padding: 10px 14px; font-size: 14px; font-weight: 700; border-bottom: 1px solid var(--divider-color, rgba(127,127,127,.18)); }
      .gname { min-width: 0; overflow-wrap: anywhere; } .dhead .grow { flex: 1; }
      .dhead .dtag { min-width: 0; flex: 0 1 auto; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
      .gcount { font-size: 12px; font-weight: 600; color: var(--secondary-text-color); font-variant-numeric: tabular-nums; }
      .cline { --c: var(--ok); display: flex; align-items: center; gap: 12px; padding: 8px 14px; }
      .cline + .cline { border-top: 1px solid var(--divider-color, rgba(127,127,127,.12)); }
      .cline .dot { width: 30px; height: 30px; --mdc-icon-size: 16px; } .cline .sub { color: var(--secondary-text-color); } .cline .acts { min-width: 0; }
      .gauge { display: block; height: 4px; border-radius: 2px; margin-top: 5px; background: color-mix(in srgb, var(--c) 18%, transparent); overflow: hidden; }
      .gauge > span { display: block; height: 100%; border-radius: 2px; background: var(--c); }
      .list { display: flex; flex-direction: column; gap: 6px; }
      .row { --c: var(--ok); display: flex; align-items: center; gap: 12px; padding: 10px 14px; border-radius: 14px;
             background: var(--card-background-color, #fff); box-shadow: var(--ha-card-box-shadow, 0 1px 3px rgba(0,0,0,.06)); }
      .row.r-bad { --c: var(--bad); background: color-mix(in srgb, var(--bad) 8%, var(--card-background-color, #fff)); } .row.r-warn { --c: var(--warn); }
      .row.r-idle { --c: var(--idle); } .row.r-idle .dot, .row.r-idle .txt { opacity: .6; }
      .dot { flex: none; width: 34px; height: 34px; border-radius: 50%; display: grid; place-items: center; color: var(--c); --mdc-icon-size: 18px;
             background: color-mix(in srgb, var(--c) 16%, transparent); }
      .txt { flex: 1; min-width: 0; display: flex; flex-direction: column; }
      .nm { font-size: 14px; font-weight: 600; overflow-wrap: anywhere; }
      .sub { font-size: 12px; color: color-mix(in srgb, var(--c) 70%, var(--primary-text-color)); overflow-wrap: anywhere; }
      .r-ok .sub, .check .sub { color: var(--secondary-text-color); }
      .tag { flex: none; font-size: 11px; font-weight: 600; padding: 3px 9px; border-radius: 999px; color: var(--secondary-text-color);
             background: color-mix(in srgb, var(--secondary-text-color) 14%, transparent); }
      .acts { flex: none; display: flex; gap: 6px; justify-content: flex-end; min-width: 64px; }
      .date { flex: none; width: 110px; font-size: 13px; font-weight: 600; color: var(--secondary-text-color); }
      .btn { font: inherit; font-size: 13px; font-weight: 500; line-height: 14px; padding: 6px 14px; border-radius: 18px; cursor: pointer; color: var(--primary-text-color);
             background: transparent; border: 1px solid color-mix(in srgb, var(--primary-text-color, #212121) 18%, transparent); }
      .btn:not([disabled]):hover { background: color-mix(in srgb, var(--accent) 8%, transparent); border-color: color-mix(in srgb, var(--accent) 40%, transparent); }
      .btn.primary { color: color-mix(in srgb, var(--accent) 40%, var(--primary-text-color, #212121)); border-color: color-mix(in srgb, var(--accent) 60%, transparent); }
      .btn.danger { color: color-mix(in srgb, var(--bad) 40%, var(--primary-text-color, #212121)); border-color: color-mix(in srgb, var(--bad) 60%, transparent); }
      .btn.danger:not([disabled]):hover { background: color-mix(in srgb, var(--bad) 8%, transparent); border-color: color-mix(in srgb, var(--bad) 40%, transparent); }
      /* Edit is a pencil where the name needs the room */
      .btn[data-act="edit"] { --mdc-icon-size: 18px; } .btn[data-act="edit"] ha-icon { display: none; }
      @media (max-width: 520px) { .btn[data-act="edit"] { padding: 0; width: 44px; display: inline-grid; place-items: center; }
        .btn[data-act="edit"] ha-icon { display: block; } .btn[data-act="edit"] span { display: none; } }
      /* A finger wants 44 px */
      @media (max-width: 600px), (pointer: coarse) { .btn { min-height: 44px; border-radius: 22px; } .ft { min-height: 44px; } .st-acts { flex-wrap: wrap; } }
      .okh { display: flex; } .okb { all: unset; box-sizing: border-box; flex: 1; min-height: 44px; display: flex; align-items: center; gap: 8px; cursor: pointer; border-radius: 10px; --mdc-icon-size: 22px; }
      .okb:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; } .okb[aria-expanded="true"] ha-icon { transform: rotate(180deg); }
      .okn { font-size: 12px; font-weight: 600; letter-spacing: 0; padding: 2px 9px; border-radius: 999px; color: color-mix(in srgb, var(--ok) 45%, var(--primary-text-color)); background: color-mix(in srgb, var(--ok) 16%, transparent); }
      .btn[disabled] { opacity: .45; cursor: default; }
      .card { padding: 14px; display: flex; flex-direction: column; gap: 10px; }
      .cols { display: flex; flex-wrap: wrap; gap: 20px; } .col { flex: 1 1 420px; min-width: 0; display: flex; flex-direction: column; gap: 12px; }
      .form { gap: 14px; } .grid4 { display: grid; grid-template-columns: 2fr repeat(5, minmax(0, 1fr)); gap: 12px; }
      .field.span2 { grid-column: span 2; } .field.invalid input, .field.invalid select { border-color: var(--error-color, #db4437); }
      @media (max-width: 860px) { .grid4 { grid-template-columns: repeat(2, minmax(0, 1fr)); } .field.wide { grid-column: 1 / -1; } }
      .field { display: flex; flex-direction: column; gap: 6px; font-size: 13px; font-weight: 500; color: var(--secondary-text-color); }
      .field input, .field select { font: inherit; font-size: 14px; padding: 8px 10px; border-radius: 10px; color: var(--primary-text-color);
             background: transparent; border: 1px solid var(--divider-color, rgba(127,127,127,.35)); color-scheme: light dark; }
      .editor { border: 1px solid color-mix(in srgb, var(--accent) 40%, transparent); }
      .actions { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; } .grow { flex: 1; }
      .note.st-asked { color: var(--primary-text-color); padding-left: 10px; border-left: 3px solid var(--warning-color, #ffa600); }
      .field.narrow { max-width: 220px; }
      .note { margin: 0; font-size: 13px; color: var(--secondary-text-color); }
      .st-snooze { align-items: flex-end; padding-top: 12px; border-top: 1px solid var(--divider-color, rgba(127,127,127,.15)); }
      .check { display: flex; align-items: center; gap: 10px; padding: 6px 0; border-top: 1px solid var(--divider-color, rgba(127,127,127,.15)); cursor: pointer; }
      .check input { width: 18px; height: 18px; accent-color: var(--accent); }
      .text { margin: 0; font-size: 13px; color: var(--secondary-text-color); } .muted { margin: 4px 0 0; font-size: 12px; color: var(--secondary-text-color); }
      .line { position: relative; height: 26px; margin: 6px 6px 0; }
      .track { position: absolute; left: 0; right: 0; top: 11px; height: 4px; border-radius: 2px; background: var(--divider-color, rgba(127,127,127,.25)); }
      .mark { position: absolute; top: 5px; width: 16px; height: 16px; margin-left: -8px; border-radius: 50%; border: 2px solid var(--card-background-color, #fff); }
      .m-bad { background: var(--bad); } .m-warn { background: var(--warn); } .m-ok { background: var(--accent); }
      .scale { display: flex; justify-content: space-between; font-size: 12px; color: var(--secondary-text-color); }
      .empty { padding: 16px; color: var(--secondary-text-color); font-size: 13px; }
      .toast { position: fixed; left: 50%; bottom: 24px; transform: translateX(-50%); padding: 10px 18px; border-radius: 999px; font-size: 13px;
               background: var(--primary-text-color); color: var(--primary-background-color); box-shadow: 0 6px 20px rgba(0,0,0,.2); }
    `;
  }
}

// Home Assistant paints the custom panel's wrapper (ha-panel-custom) with the page color, as an inline style:
// make it transparent, so the page background a theme sets (ha-panel-background) shows behind the panel.
{
  const connected = MaintenancePanel.prototype.connectedCallback;
  MaintenancePanel.prototype.connectedCallback = function (...args) {
    const wrapper = this.parentElement;
    if (wrapper?.localName === "ha-panel-custom") wrapper.style.backgroundColor = "transparent";
    return connected?.apply(this, args);
  };
}
maintenancePanelPhoneWatch(MaintenancePanel, (panel) => panel._data?.options?.phone_header);
if (!customElements.get('maintenance-panel')) customElements.define('maintenance-panel', MaintenancePanel);
