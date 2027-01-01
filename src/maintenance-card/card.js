import { pickerDefine } from "./card-picker.js";
import { MT_CARD_I18N } from "./i18n/mt-card-i18n.js";
import { mtWorkshopScene } from "./scene.js";
import { mtReminderDetail, mtTaskDetail } from "./task-line.js";

export var MT_DEFAULTS = { rows: 5, illustration_theme: 'auto', animations: true };
export var MT_TONES = { overdue: 'bad', soon: 'warn', ok: 'ok', unavailable: 'idle' };

export var mtEsc = (s) =>
  String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
export var mtLang = (hass, config) => {
  var raw = String(config?.language || hass?.locale?.language || hass?.language || 'en');
  if (MT_CARD_I18N[raw]) return raw;
  var base = raw.split('-')[0];
  return MT_CARD_I18N[base] ? base : 'en';
};
export var mtFill = (text, values) => String(text).replace(/\{(\w+)\}/g, (m, k) => (values[k] == null ? m : values[k]));
// The "Overdue" sensor: the one carrying the `maintenance` attribute.
export var mtFind = (hass) => Object.keys(hass?.states || {}).find((id) => id.startsWith('sensor.') && hass.states[id]?.attributes?.maintenance);
// When it is due, in words: "Overdue by 5 d", "In 3 d", "In 7 months".
export var mtWhen = (item, t) => {
  var d = item.days_left;
  if (d == null) return '';
  if (d < 0) return mtFill(t.overdue_days, { n: -d });
  if (d === 0) return t.due_today;
  return d < 60 ? mtFill(t.in_days, { n: d }) : mtFill(t.in_months, { n: Math.round(d / 30) });
};
// The line under an item's name.
export var mtDetail = (item, t, lang) => {
  if (item.status === 'unavailable') return t.unavailable;
  if (item.kind === 'task') return mtTaskDetail(item, t, mtWhen(item, t), lang);
  // A tank or a liquid only says whether it needs seeing to.
  if (item.unit === 'days') return mtReminderDetail(item, mtWhen(item, t), lang);
  if (item.state) return item.state === 'problem' ? t.attention : '';
  if (item.status === 'overdue' && !item.percent) return t.empty;
  var parts = [];
  if (item.percent != null) parts.push(mtFill(t.left_pct, { p: item.percent }));
  if (item.days_left != null) parts.push(mtFill(t.left_days, { n: item.days_left }));
  else if (item.hours != null) parts.push(mtFill(t.left_hours, { n: item.hours }));
  return parts.join(' · ');
};

// The round button of the header that opens the panel, on Due. Nothing without the panel: Home Assistant leaves out of
// `hass.panels` the ones the user cannot open (this one is for administrators).
export var mtOpenPanel = (hass, t) =>
  hass?.panels?.['home-maintenance']
    ? `<a class="open-panel" href="/home-maintenance?tab=due" title="${mtEsc(t.open_panel)}" aria-label="${mtEsc(t.open_panel)}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14,3V5H17.59L7.76,14.83L9.17,16.24L19,6.41V10H21V3M19,19H5V5H12V3H5C3.89,3 3,3.9 3,5V19A2,2 0 0,0 5,21H19A2,2 0 0,0 21,19V12H19V19Z"/></svg></a>`
    : '';

// Patches the shadow DOM in place from the new markup: kept nodes keep their running animations, loaded icons and
// sizes, so a state update never rebuilds the card (a rebuilt <ha-card> has no height until its first update, and
// the dashboard jumped). Children with a `data-key` are matched by key, the others by position.
export var mtPatchAttrs = (cur, next) => {
  for (var { name } of [...cur.attributes]) if (!next.hasAttribute(name)) cur.removeAttribute(name);
  for (var { name: n, value } of next.attributes) if (cur.getAttribute(n) !== value) cur.setAttribute(n, value);
};
export var mtKey = (n) => (n.nodeType === 1 ? n.getAttribute('data-key') : null);
export var mtPatch = (cur, next) => {
  var old = [...cur.childNodes];
  var byKey = new Map();
  for (var o of old) if (mtKey(o) !== null && !byKey.has(mtKey(o))) byKey.set(mtKey(o), o);
  var used = new Set();
  var fresh = [...next.childNodes];
  fresh.forEach((n, i) => {
    var k = mtKey(n);
    var o = k !== null ? byKey.get(k) : old[i];
    if (!o || o.nodeType !== n.nodeType || o.nodeName !== n.nodeName || used.has(o) || (k === null && mtKey(o) !== null)) o = null;
    var ref = cur.childNodes[i] ?? null;
    if (!o) {
      cur.insertBefore(n, ref);
      return;
    }
    used.add(o);
    if (o !== ref) cur.insertBefore(o, ref);
    if (n.nodeType === 1) {
      mtPatchAttrs(o, n);
      mtPatch(o, n);
    } else if (o.nodeValue !== n.nodeValue) o.nodeValue = n.nodeValue;
  });
  while (cur.childNodes.length > fresh.length) cur.removeChild(cur.lastChild);
};
export var mtMorph = (root, html) => {
  var tpl = document.createElement('template');
  tpl.innerHTML = html;
  mtPatch(root, tpl.content);
};

export class MaintenanceCard extends HTMLElement {
  static getConfigElement() {
    return document.createElement('maintenance-card-editor');
  }

  static getStubConfig() {
    return {};
  }

  setConfig(config) {
    this._config = Object.assign({}, MT_DEFAULTS, config || {});
    if (this._hass) this._render();
  }

  // Only the card's own sensor, the theme and the language matter: any other update returns at once, without
  // scanning every entity (the sensor found is kept) nor touching the DOM. State objects are immutable in Home
  // Assistant, so an unchanged sensor is the same object.
  set hass(hass) {
    this._hass = hass;
    var id = this._config?.entity || (this._found && hass.states[this._found] ? this._found : (this._found = mtFind(hass)));
    var st = id ? hass.states[id] : undefined;
    var sig = [st, hass.themes?.darkMode, hass.locale?.language, hass.language, !!hass.panels?.['home-maintenance'], this._config];
    if (this._sig && sig.every((v, i) => v === this._sig[i])) return;
    this._sig = sig;
    this._render();
  }

  // Leaving the page (another view, a conditional card hidden) closes the SmartTub box without doing anything.
  disconnectedCallback() {
    clearTimeout(this._resetTimer);
    if (this._reset) {
      this._reset = null;
      this._render();
    }
  }

  getCardSize() {
    return 2 + Math.min(Number(this._config?.rows) || 5, 10);
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6 };
  }

  _night() {
    var theme = this._config.illustration_theme;
    if (theme === 'day') return false;
    if (theme === 'night') return true;
    return !!this._hass?.themes?.darkMode;
  }

  _render() {
    if (!this._config || !this._hass) return;
    if (!this.shadowRoot) {
      this.attachShadow({ mode: 'open' });
      this.shadowRoot.addEventListener('click', (ev) => this._click(ev));
      this.shadowRoot.addEventListener('input', (ev) => this._resetInput(ev));
      this.shadowRoot.addEventListener('change', (ev) => this._resetInput(ev, true));
    }
    var lang = mtLang(this._hass, this._config);
    var t = Object.assign({}, MT_CARD_I18N.en, MT_CARD_I18N[lang]);
    var id = this._config.entity || mtFind(this._hass);
    var a = id ? this._hass.states[id]?.attributes : undefined;
    var tone = 'ok';
    var subtitle = '';
    var pill = '';
    var body;
    if (!a?.maintenance) {
      tone = 'idle';
      body = `<div class="empty">${mtEsc(t.not_found)}</div>`;
    } else {
      var counts = a.counts || {};
      var items = a.items || [];
      var overdue = Number(counts.overdue) || 0;
      tone = overdue ? 'bad' : counts.soon ? 'warn' : 'ok';
      var next = items.find((i) => i.status === 'overdue' || i.status === 'soon') || items.find((i) => i.status === 'ok');
      subtitle = [mtFill(t.tracked_n, { n: counts.tracked || 0 }), overdue ? mtFill(t.overdue_n, { n: overdue }) : '']
        .filter(Boolean)
        .join(' · ');
      if (!overdue && next) subtitle = mtFill(t.next, { name: next.name, when: mtWhen(next, t) || mtDetail(next, t, lang) });
      var soon = Number(counts.soon) || 0;
      pill = overdue ? mtFill(t.overdue_n, { n: overdue }) : soon ? mtFill(t.soon_n, { n: soon }) : t.all_good;
      var rows = items.slice(0, Math.max(1, Number(this._config.rows) || 5));
      body = rows.length
        ? `<div class="list">${rows
            .map((i) => {
              var tn = MT_TONES[i.status] || 'ok';
              var done = i.status === 'overdue' || i.status === 'soon' ? `<button class="btn" type="button" data-done="${mtEsc(i.id)}">${mtEsc(t.done)}</button>` : '';
              return `<div class="row r-${tn}" data-key="${mtEsc(i.id)}"><span class="dot"><ha-icon icon="${mtEsc(i.icon || 'mdi:wrench')}"></ha-icon></span>
                <span class="txt"><span class="nm">${mtEsc(i.name)}</span><span class="sub">${mtEsc(mtDetail(i, t, lang))}</span></span>
                <span class="chip">${mtEsc(i.source || t.manual)}</span>${done}</div>`;
            })
            .join('')}</div>`
        : `<div class="empty">${mtEsc(t.nothing)}</div>`;
      if (this._reset) body = this._resetBox(t) + body;
    }
    var html = `<style>${MaintenanceCard.styles()}</style>
      <ha-card class="tone-${tone}${this._night() ? ' night' : ''}">
        <div class="banner">
          ${mtWorkshopScene(tone, this._night())}
          <div class="ground"></div>
          <div class="head">
            <span class="ico"><ha-icon icon="mdi:wrench-clock"></ha-icon></span>
            <span class="htxt"><span class="trow"><span class="title">${mtEsc(this._config.title || t.title)}</span>${pill ? `<span class="pill">${mtEsc(pill)}</span>` : ''}</span>${subtitle ? `<span class="subtitle">${mtEsc(subtitle)}</span>` : ''}</span>
          </div>
          ${mtOpenPanel(this._hass, t)}
        </div>
        <div class="body">${body}</div>
      </ha-card>`;
    if (html === this._html) return;
    this._html = html;
    mtMorph(this.shadowRoot, html);
  }


  // Marking a SmartTub reminder done, at the top of the card: reset it in SmartTub too (when its action is there),
  // otherwise a reminder to confirm it in the SmartTub app; then what came of it, for a few seconds.
  _resetBox(t) {
    var r = this._reset;
    var off = r.busy ? ' disabled' : '';
    var inner;
    if (r.result) inner = `<p class="note">${mtEsc(r.result)}</p>`;
    else {
      var asked = '';
      if (r.service && r.asked) {
        var when = String(r.asked.time).slice(0, 10);
        try {
          when = new Date(r.asked.time).toLocaleDateString(mtLang(this._hass, this._config), { day: 'numeric', month: 'short' });
        } catch (_err) {}
        // Sent before and never confirmed: the main button is then the one that sends nothing.
        asked = `<p class="note st-asked">${mtEsc(mtFill(t.st_asked, { n: r.asked.days, when }))}</p>`;
      }
      // The main button: the one that sends nothing when it is set so in the panel, or after a request never confirmed.
      var here = r.asked || r.main === 'here';
      inner = `${asked}${r.service ? `<label class="st-days${r.invalid ? ' invalid' : ''}"><span>${mtEsc(t.st_days)}</span><input type="number" min="30" max="365" step="1" placeholder="30–365" data-reset="days" value="${mtEsc(r.days)}"${off}></label>` : ''}<p class="note">${mtEsc(t.st_note)}</p>
        <div class="st-acts"><button class="btn" type="button" data-reset-act="cancel"${off}>${mtEsc(t.cancel)}</button>${r.service ? `<button class="btn${here ? ' primary' : ''}" type="button" data-reset-act="here"${off}>${mtEsc(t.st_here)}</button><button class="btn${here ? '' : ' primary'}" type="button" data-reset-act="done"${off}>${mtEsc(r.busy ? '…' : t.st_both)}</button>` : `<button class="btn primary" type="button" data-reset-act="here"${off}>${mtEsc(r.busy ? '…' : t.done)}</button>`}</div>
        ${r.snoozable ? `<div class="st-acts st-snooze"><label class="st-days${r.snoozeInvalid ? ' invalid' : ''}"><span>${mtEsc(t.st_snooze_days)}</span><input type="number" min="10" max="120" step="1" placeholder="10–120" data-reset="snooze" value="${mtEsc(r.snooze)}"${off}></label><button class="btn" type="button" data-reset-act="snooze"${off}>${mtEsc(t.st_snooze)}</button></div>` : ''}`;
    }
    return `<div class="st-box" data-key="reset-${mtEsc(r.item)}"><span class="nm">${mtEsc(r.name)}</span>${inner}</div>`;
  }

  _resetInput(ev, changed) {
    var el = ev.target;
    if (!this._reset || !el?.dataset?.reset) return;
    this._reset[el.dataset.reset] = el.value;
    if (changed) {
      this._reset.invalid = this._reset.snoozeInvalid = false;
      this._render();
    }
  }

  _resetEnd(text) {
    // The card left the page while it waited: the box is gone, nothing to tell.
    if (!this._reset) return;
    this._reset.busy = false;
    this._reset.result = text;
    this._render();
    clearTimeout(this._resetTimer);
    this._resetTimer = setTimeout(() => {
      this._reset = null;
      this._render();
    }, 6000);
  }

  // Postponed in SmartTub (10 to 120 days), not done.
  async _snooze(r, t) {
    var span = Number(r.snooze);
    if (!(Number.isInteger(span) && span >= 10 && span <= 120)) {
      r.snoozeInvalid = true;
      return this._render();
    }
    r.busy = true;
    this._render();
    try {
      var res = await this._hass.callService('maintenance', 'snooze', { item: r.item, days: span }, undefined, false, true);
      this._resetEnd(res?.response?.confirmed ? mtFill(t.st_snoozed, { n: span }) : t.st_wait);
    } catch (err) {
      this._resetEnd(err?.message || String(err));
    }
  }

  async _resetClick(act, t) {
    var r = this._reset;
    if (!r || r.busy) return;
    if (act === 'cancel') {
      this._reset = null;
      this._render();
      return;
    }
    if (act === 'snooze') return this._snooze(r, t);
    // Days only when resetting, and only those SmartTub takes (30 to 365).
    var days = r.service && act === 'done' ? Number(r.days) : null;
    if (days !== null && !(Number.isInteger(days) && days >= 30 && days <= 365)) {
      r.invalid = true;
      return this._render();
    }
    r.busy = true;
    this._render();
    var data = days === null ? { item: r.item } : { item: r.item, days };
    try {
      var res = await this._hass.callService('maintenance', 'done', data, undefined, false, true);
      var record = res?.response || {};
      this._resetEnd(record.reset === 'confirmed' ? mtFill(t.st_ok, { n: record.reset_days }) : record.reset === 'unconfirmed' ? t.st_wait : t.st_app);
    } catch (err) {
      this._resetEnd(err?.message || String(err));
    }
  }

  async _click(ev) {
    var path = ev.composedPath();
    var lang = mtLang(this._hass, this._config);
    var t = Object.assign({}, MT_CARD_I18N.en, MT_CARD_I18N[lang]);
    var act = path.find((n) => n?.dataset?.resetAct);
    if (act) {
      this._resetClick(act.dataset.resetAct, t);
      return;
    }
    var btn = path.find((n) => n?.dataset?.done);
    if (!btn) return;
    var a = this._hass.states[this._config.entity || mtFind(this._hass)]?.attributes;
    var item = (a?.items || []).find((i) => i.id === btn.dataset.done);
    // A SmartTub reminder: Done here alone leaves it due in SmartTub, so the card asks first.
    if (item && item.reset_service != null) {
      clearTimeout(this._resetTimer);
      this._reset = { item: item.id, name: item.name, service: !!item.reset_service, asked: item.asked, days: item.reset_days ?? '', snoozable: !!item.snooze_service, snooze: 10, main: item.reset_main };
      this._render();
      return;
    }
    btn.disabled = true;
    try {
      await this._hass.callService('maintenance', 'done', { item: btn.dataset.done });
    } catch (_err) {
      btn.disabled = false;
    }
  }

  static styles() {
    return `
      :host { --mt-ok: var(--success-color, #43a047); --mt-warn: var(--warning-color, #ffa600); --mt-bad: var(--error-color, #db4437);
              --mt-idle: var(--secondary-text-color, #727272); --mt-accent: #0d9488; }
      ha-card { overflow: hidden; container-type: inline-size; }
      ha-card.tone-ok { --c: var(--mt-accent); } ha-card.tone-warn { --c: var(--mt-warn); } ha-card.tone-bad { --c: var(--mt-bad); }
      ha-card.tone-idle { --c: var(--mt-idle); }
      .banner { position: relative; height: 90px; overflow: hidden; background: linear-gradient(#ccfbf1, #f0fdfa); }
      .night .banner { background: linear-gradient(#0c2626, #153838); }
      .ground { position: absolute; left: 0; right: 0; bottom: 0; height: 10px; background: #5eead4; }
      .night .ground { background: #2c6b66; }
      .scene { position: absolute; right: 8px; bottom: 10px; height: 72px; width: 180px; max-width: 45%; }
      /* The title block ends before the scene; on a narrow card the scene steps back behind it instead. */
      .htxt { max-width: 46%; }
      @container (max-width: 380px) { .scene { opacity: .35; } .htxt { max-width: none; } }
      .gear { transform-box: fill-box; transform-origin: 50% 50%; animation: mt-spin 12s linear infinite; }
      .wrench { transform-box: fill-box; transform-origin: 80% 15%; } .wrench.busy { animation: mt-turn 1.5s ease-in-out infinite; }
      @keyframes mt-spin { to { transform: rotate(360deg); } }
      @keyframes mt-turn { 0%, 100% { transform: rotate(0); } 50% { transform: rotate(-24deg); } }
      @media (prefers-reduced-motion: reduce) { .gear, .wrench.busy { animation: none; } }
      .head { position: absolute; left: 16px; right: 16px; top: 16px; display: flex; align-items: flex-start; gap: 12px; }
      .open-panel { position: absolute; z-index: 2; top: 5px; right: 5px; width: 24px; height: 24px; border-radius: 50%; display: grid; place-items: center;
                    color: #33506b; background: rgba(255,255,255,.55); box-shadow: inset 0 0 0 1px rgba(255,255,255,.7);
                    -webkit-backdrop-filter: blur(4px); backdrop-filter: blur(4px); }
      .open-panel:hover { background: rgba(255,255,255,.75); }
      .open-panel:focus-visible { outline: 2px solid var(--mt-accent); outline-offset: 1px; }
      .open-panel svg { width: 16px; height: 16px; fill: currentColor; }
      .night .open-panel { color: #fff; background: rgba(255,255,255,.12); box-shadow: inset 0 0 0 1px rgba(255,255,255,.2); }
      .night .open-panel:hover { background: rgba(255,255,255,.22); }
      @container (max-width: 380px) { .banner:has(> .open-panel) .head { right: 36px; } }
      .ico { flex: none; width: 40px; height: 40px; border-radius: 50%; display: grid; place-items: center;
             background: color-mix(in srgb, var(--c) 18%, #fff); color: var(--c); --mdc-icon-size: 22px; }
      .night .ico { background: color-mix(in srgb, var(--c) 30%, #153838); }
      .htxt { flex: 1; min-width: 0; display: flex; flex-direction: column; }
      .title { font-size: 16px; font-weight: 700; color: #1f2937; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
      .subtitle { font-size: 13px; color: #4b5563; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
      .night .title { color: #f3f4f6; } .night .subtitle { color: #cbd5e1; }
      .trow { display: flex; align-items: center; gap: 8px; min-width: 0; }
      .pill { flex: none; white-space: nowrap; font-size: 12px; font-weight: 600; padding: 3px 10px; border-radius: 999px;
              color: color-mix(in srgb, var(--c) 70%, #111); background: color-mix(in srgb, var(--c) 16%, #fff); }
      .night .pill { color: color-mix(in srgb, var(--c) 45%, #fff); background: color-mix(in srgb, var(--c) 25%, #153838); }
      .body { padding: 12px 16px 16px; }
      .list { display: flex; flex-direction: column; gap: 6px; }
      .row { --c: var(--mt-ok); display: flex; align-items: center; gap: 10px; min-width: 0; padding: 8px 10px; border-radius: 10px;
             background: var(--secondary-background-color, rgba(127,127,127,.08)); }
      .row.r-bad { --c: var(--mt-bad); background: color-mix(in srgb, var(--mt-bad) 9%, var(--secondary-background-color, transparent)); }
      .row.r-warn { --c: var(--mt-warn); }
      /* An unavailable consumable: kept in the list, greyed out. */
      .row.r-idle { --c: var(--mt-idle); } .row.r-idle .dot, .row.r-idle .txt { opacity: .6; }
      .dot { flex: none; width: 30px; height: 30px; border-radius: 50%; display: grid; place-items: center; --mdc-icon-size: 17px;
             background: color-mix(in srgb, var(--c) 16%, transparent); color: var(--c); }
      .txt { flex: 1; min-width: 0; display: flex; flex-direction: column; }
      .nm { font-size: 14px; font-weight: 600; color: var(--primary-text-color); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
      .sub { font-size: 12px; font-variant-numeric: tabular-nums; color: color-mix(in srgb, var(--c) 70%, var(--primary-text-color)); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
      .r-ok .sub { color: var(--secondary-text-color); }
      .chip { flex: none; max-width: 28%; font-size: 11px; font-weight: 600; padding: 2px 8px; border-radius: 999px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
              color: var(--secondary-text-color); background: color-mix(in srgb, var(--secondary-text-color) 14%, transparent); }
      /* No filled button (ha-* charter): an outline on a see-through face; the 13 px text keeps the 14 px line of the
         former 12 px one, so the button keeps its height. */
      .btn { flex: none; font: inherit; font-size: 13px; font-weight: 500; line-height: 14px; cursor: pointer; padding: 5px 12px; border-radius: 18px;
             color: var(--primary-text-color); background: transparent; border: 1px solid color-mix(in srgb, var(--primary-text-color, #212121) 18%, transparent); }
      .btn:not([disabled]):hover { background: color-mix(in srgb, var(--mt-accent) 8%, transparent); border-color: color-mix(in srgb, var(--mt-accent) 40%, transparent); }
      .btn:focus-visible { outline: 2px solid var(--mt-accent); outline-offset: 2px; }
      .btn[disabled] { opacity: .5; cursor: default; }
      .empty { padding: 10px 2px; font-size: 13px; color: var(--secondary-text-color); }
      .btn.primary { color: color-mix(in srgb, var(--mt-accent) 40%, var(--primary-text-color, #212121)); border-color: color-mix(in srgb, var(--mt-accent) 60%, transparent); }
      .st-box { display: flex; flex-direction: column; gap: 10px; margin-bottom: 10px; padding: 10px 12px; border-radius: 10px;
                border: 1px solid color-mix(in srgb, var(--mt-accent) 40%, transparent); background: var(--secondary-background-color, rgba(127,127,127,.08)); }
      .note.st-asked { color: var(--primary-text-color); padding-left: 10px; border-left: 3px solid var(--mt-warn); }
      .st-days { display: flex; flex-direction: column; gap: 4px; font-size: 12px; color: var(--secondary-text-color); }
      .st-days input { font: inherit; font-size: 14px; width: 120px; padding: 6px 8px; border-radius: 10px; color: var(--primary-text-color);
                       background: var(--card-background-color, transparent); border: 1px solid color-mix(in srgb, var(--primary-text-color, #212121) 18%, transparent); }
      .st-days.invalid input { border-color: var(--mt-bad); }
      .st-acts { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 8px; }
      .st-snooze { align-items: flex-end; justify-content: space-between; padding-top: 10px; border-top: 1px solid var(--divider-color, rgba(127,127,127,.15)); }
      .note { margin: 0; font-size: 13px; color: var(--secondary-text-color); }
      /* Narrow cards (~300 px): the source chip gives its room to the name and the Done button. */
      @container (max-width: 340px) { .chip { display: none; } }
    `;
  }
}

export class MaintenanceCardEditor extends HTMLElement {
  setConfig(config) {
    this._config = config || {};
    this._render();
  }

  set hass(hass) {
    var first = !this._hass;
    this._hass = hass;
    if (first) this._render();
    else if (this._form) this._form.hass = hass;
  }

  _t() {
    return Object.assign({}, MT_CARD_I18N.en, MT_CARD_I18N[mtLang(this._hass, this._config)]);
  }

  // The form is built once; a hass update only hands it the new hass (the schema is not rebuilt each time).
  _render() {
    if (!this._hass || !this._config) return;
    var t = this._t();
    if (!this._form) {
      this._form = document.createElement('ha-form');
      this._form.computeLabel = (s) => this._t()[`ed_${s.name}`] || s.name;
      this._form.addEventListener('value-changed', (ev) => {
        var value = Object.assign({}, ev.detail.value);
        for (var key of Object.keys(value)) if (value[key] === '' || value[key] == null || value[key] === MT_DEFAULTS[key]) delete value[key];
        this._config = Object.assign({ type: this._config.type }, value);
        this.dispatchEvent(new CustomEvent('config-changed', { detail: { config: this._config }, bubbles: true, composed: true }));
      });
      this.appendChild(this._form);
    }
    this._form.hass = this._hass;
    this._form.data = Object.assign({}, MT_DEFAULTS, this._config);
    this._form.schema = [
      { name: 'entity', selector: { entity: { domain: 'sensor', integration: 'maintenance' } } },
      { name: 'title', selector: { text: {} } },
      { name: 'rows', selector: { number: { min: 1, max: 10, mode: 'box' } } },
      {
        name: 'illustration_theme',
        selector: { select: { mode: 'dropdown', options: ['auto', 'day', 'night'].map((v) => ({ value: v, label: t[`th_${v}`] })) } },
      },
      { name: 'animations', selector: { boolean: {} } },
      { name: 'language', selector: { select: { mode: 'dropdown', options: Object.keys(MT_CARD_I18N).map((l) => ({ value: l, label: l })) } } },
    ];
  }
}

if (!customElements.get('maintenance-card')) pickerDefine('maintenance-card', MaintenanceCard);
if (!customElements.get('maintenance-card-editor')) pickerDefine('maintenance-card-editor', MaintenanceCardEditor);
window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === 'maintenance-card')) {
  var mtT = Object.assign({}, MT_CARD_I18N.en, MT_CARD_I18N[mtLang(document.querySelector('home-assistant')?.hass, {})]);
  window.customCards.push({ type: 'maintenance-card', name: mtT.card_name, description: mtT.card_desc, preview: true });
}
