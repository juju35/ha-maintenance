// The Warranties tab: a card per device with its drawing, the time left, the invoice, the manual and the after-sales
// contact; the ones about to end as an alert at the top; and the form. The integration keeps them (warranties.py).
import { mtpEsc, mtpFill } from "./core.js";

// The drawings' shared gradients, once per page (an SVG without a size, not hidden: a hidden one loses its gradients).
export var MTP_W_DEFS = `<svg class="wdefs" width="0" height="0" aria-hidden="true"><defs><linearGradient id="mtw" x2="1" y2="0"><stop stop-color="#fff"/><stop offset=".55" stop-color="#eef1f4"/><stop offset="1" stop-color="#cfd6dd"/></linearGradient><linearGradient id="mtd" x2="1" y2="0"><stop stop-color="#5a636d"/><stop offset=".5" stop-color="#3f474f"/><stop offset="1" stop-color="#2b3137"/></linearGradient><linearGradient id="mts" x2="1" y2="0"><stop stop-color="#e3e8ec"/><stop offset=".5" stop-color="#c6cdd4"/><stop offset="1" stop-color="#9ba5af"/></linearGradient><linearGradient id="mtl" y2="1"><stop stop-color="#a5dcff"/><stop offset="1" stop-color="#3b8fdc"/></linearGradient></defs></svg>`;

var MTP_W_DRAW = {
  washer: '<rect x="13" y="5" width="54" height="70" rx="4" fill="url(#mtw)" stroke="#a3afba"/><path d="M13 19h54" stroke="#b4bfc9"/><rect x="17" y="9" width="13" height="6" rx="1.5" fill="#d5dce2"/><circle cx="37" cy="12" r="3.6" fill="#dfe5ea" stroke="#8d99a5"/><path d="M37 12v-3" stroke="#495057"/><rect x="45" y="8" width="18" height="8" rx="1.5" fill="#17212b"/><path d="M48 12h7M58 12h2" stroke="#69e0b4" stroke-width="1.5"/><circle cx="40" cy="46" r="20" fill="#bcc6cf"/><circle cx="40" cy="46" r="18" fill="#e9edf0" stroke="#8d99a5"/><circle cx="40" cy="46" r="13.5" fill="#22313f"/><path d="M27 48q6-5 13 0t13 0a13.2 13.2 0 0 1-26 0z" fill="url(#mtl)"/><circle cx="34" cy="44" r="3" fill="#ff8fab"/><circle cx="45" cy="46" r="3.5" fill="#ffd166"/><path d="M31 38q4-5 9-5" stroke="#fff" stroke-width="2" fill="none" stroke-linecap="round" opacity=".7"/><rect x="57" y="42" width="3" height="8" rx="1.5" fill="#7b8794"/><path d="M17 71h46" stroke="#b4bfc9"/><path d="M17 75v2h6v-2M57 75v2h6v-2" fill="#495057"/>',
  dishwasher: '<rect x="13" y="6" width="54" height="69" rx="3" fill="url(#mts)" stroke="#87929d"/><rect x="13" y="6" width="54" height="11" rx="3" fill="url(#mtd)"/><path d="M18 11.5h12" stroke="#cfd6dd" stroke-width="1.5"/><rect x="44" y="9" width="12" height="5" rx="1" fill="#0f1a22"/><path d="M46 11.5h7" stroke="#69e0b4"/><circle cx="62" cy="11.5" r="1.6" fill="#69e0b4"/><rect x="21" y="22" width="38" height="4" rx="2" fill="#6d7883"/><rect x="21" y="22" width="38" height="1.5" rx=".7" fill="#f3f6f8"/><path d="M20 30v36" stroke="#fff" stroke-width="3" opacity=".45"/><path d="M13 69h54" stroke="#87929d"/><path d="M40 40c5 7 8 10 8 14a8 8 0 0 1-16 0c0-4 3-7 8-14z" fill="#4dabf7" opacity=".75"/>',
  fridge: '<rect x="18" y="2" width="44" height="73" rx="4" fill="url(#mts)" stroke="#87929d"/><path d="M18 27h44" stroke="#6d7883" stroke-width="1.5"/><rect x="23" y="12" width="3" height="11" rx="1.5" fill="#5b646d"/><rect x="23" y="32" width="3" height="20" rx="1.5" fill="#5b646d"/><rect x="41" y="9" width="14" height="9" rx="1.5" fill="#17212b"/><path d="M44 14h3M49 14h4" stroke="#74c0fc" stroke-width="1.5"/><rect x="36" y="34" width="11" height="13" fill="#fff3bf" transform="rotate(-4 41 40)"/><path d="M38 39l7-.5M38 42l5-.4" stroke="#b08900"/><circle cx="41" cy="34" r="1.8" fill="#f05252"/><circle cx="53" cy="37" r="3" fill="#69db7c"/><path d="M31 6v18M31 31v40" stroke="#fff" stroke-width="2.5" opacity=".5"/><path d="M22 75v2h6v-2M52 75v2h6v-2" fill="#495057"/>',
  oven: '<rect x="8" y="12" width="64" height="58" rx="3" fill="url(#mtd)" stroke="#22282e"/><rect x="8" y="12" width="64" height="13" rx="3" fill="#2b3137"/><circle cx="18" cy="18.5" r="3.4" fill="#c6cdd4"/><circle cx="62" cy="18.5" r="3.4" fill="#c6cdd4"/><path d="M18 18.5v-3M62 18.5l2-2.3" stroke="#22282e" stroke-width="1.4"/><rect x="30" y="15" width="20" height="7" rx="1" fill="#0f1a22"/><path d="M34 18.500h12" stroke="#ff922b" stroke-width="1.6"/><rect x="15" y="29" width="50" height="3.5" rx="1.7" fill="#c6cdd4"/><rect x="15" y="36" width="50" height="28" rx="2" fill="#1a1412"/><path d="M15 56q25-9 50 0v8H15z" fill="#ff922b" opacity=".35"/><path d="M17 57h46" stroke="#8a93a0"/><path d="M29 56q0-9 11-9t11 9z" fill="#c9803f"/><path d="M33 51q3-2 6-2" stroke="#f3c08a" stroke-width="1.6" fill="none" stroke-linecap="round"/><path d="M20 39l10 0-10 12z" fill="#fff" opacity=".12"/>',
  vacuum: '<ellipse cx="40" cy="67" rx="35" ry="5" opacity=".14"/><path d="M6 48v11q0 13 34 13t34-13V48z" fill="url(#mtd)"/><path d="M9 60q8 8 31 8t31-8" stroke="#79838d" fill="none" stroke-width="1.5"/><ellipse cx="40" cy="47" rx="34" ry="15" fill="#5b646d"/><ellipse cx="40" cy="45.5" rx="31" ry="13" fill="#717b85"/><ellipse cx="40" cy="44" rx="29" ry="11" fill="#646e78"/><path d="M29 36v-4q0-4 11-4t11 4v4q0 4-11 4t-11-4z" fill="#22282e"/><ellipse cx="40" cy="32" rx="11" ry="4" fill="#3b444c"/><path d="M29 36q11 5 22 0" stroke="#ff8787" fill="none" opacity=".8"/><circle cx="36" cy="51" r="1.7" fill="#69e0b4"/><circle cx="44" cy="51" r="1.7" fill="#e9edf0"/>',
  heater: '<path d="M30 64v13" stroke="#4dabf7" stroke-width="3.5"/><path d="M50 64v13" stroke="#f05252" stroke-width="3.5"/><rect x="21" y="3" width="38" height="63" rx="13" fill="url(#mtw)" stroke="#a3afba"/><path d="M21 17q19 5 38 0M21 53q19 5 38 0" stroke="#c0cad3" fill="none"/><circle cx="40" cy="31" r="8" fill="#fff" stroke="#7b8794" stroke-width="1.5"/><path d="M35 35a7 7 0 0 1 10-8" stroke="#4dabf7" stroke-width="2" fill="none"/><path d="M45 27a7 7 0 0 1 0 8" stroke="#f05252" stroke-width="2" fill="none"/><path d="M40 31l4-3" stroke="#22313f" stroke-width="1.5" stroke-linecap="round"/><rect x="34" y="45" width="12" height="4" rx="2" fill="#17212b"/><circle cx="37" cy="47" r="1" fill="#ffa94d"/><path d="M27 12v44" stroke="#fff" stroke-width="3" stroke-linecap="round"/>',
  tv: '<ellipse cx="40" cy="72" rx="24" ry="2.5" opacity=".15"/><rect x="3" y="12" width="74" height="47" rx="3" fill="#14191e"/><rect x="5.5" y="14.5" width="69" height="40" fill="#23408e"/><path d="M5.5 40l16-14 13 10 14-16 26 20v14.5h-69z" fill="#3f6ad8"/><path d="M5.5 48l20-10 18 8 14-7 17 8v7.5h-69z" fill="#7ea2f5"/><circle cx="62" cy="22" r="4" fill="#ffd166"/><path d="M8 16h18L8 40z" fill="#fff" opacity=".12"/><circle cx="40" cy="57" r=".9" fill="#ff6b6b"/><path d="M36 59h8l1 9H35z" fill="#3a434b"/><rect x="22" y="68" width="36" height="3.5" rx="1.7" fill="#4a545e"/>',
  computer: '<ellipse cx="40" cy="68" rx="36" ry="3" opacity=".15"/><rect x="13" y="16" width="54" height="37" rx="3" fill="#2b3137"/><rect x="16" y="19" width="48" height="31" fill="#e7f5ff"/><rect x="16" y="19" width="48" height="6" fill="#4263eb"/><path d="M20 31h18M20 36h24M20 41h14" stroke="#74a9f0" stroke-width="2" stroke-linecap="round"/><rect x="48" y="30" width="12" height="14" rx="1.5" fill="#ffd166"/><path d="M5 60l8-7h54l8 7q0 5-4 5H9q-4 0-4-5z" fill="url(#mts)"/><path d="M15 56h50" stroke="#6d7883" stroke-width="2" stroke-dasharray="3 1.5"/><path d="M33 61h14" stroke="#8a93a0" stroke-width="2.5" stroke-linecap="round"/>',
  garden: '<path d="M4 70h72" stroke="#69b34c" stroke-width="5" stroke-linecap="round"/><path d="M10 68l2-6 2 6M66 68l3-7 2 7" fill="#69b34c"/><path d="M50 44L70 14h6" stroke="#3b444c" stroke-width="3.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/><path d="M10 58q0-14 14-14h28q8 0 8 14z" fill="#e8590c"/><path d="M10 55h50v5H10z" fill="#b8430a"/><rect x="22" y="34" width="22" height="11" rx="3" fill="url(#mtd)"/><path d="M26 38h12" stroke="#8a93a0" stroke-width="1.6"/><circle cx="19" cy="62" r="7.5" fill="#22282e"/><circle cx="19" cy="62" r="3" fill="#c6cdd4"/><circle cx="52" cy="62" r="7.5" fill="#22282e"/><circle cx="52" cy="62" r="3" fill="#c6cdd4"/>',
  other: '<ellipse cx="40" cy="70" rx="32" ry="4" opacity=".14"/><path d="M10 28l30-12 30 12v30L40 71 10 58z" fill="#d9a066"/><path d="M40 40l30-12v30L40 71z" fill="#b97f45"/><path d="M10 28l30-12 30 12-30 12z" fill="#eec08d"/><path d="M25 22l30 12v10l-5 2V36L20 24z" fill="#f7e3c5"/><path d="M16 50l10 4M16 55l7 3" stroke="#8a5a2b" stroke-width="2" stroke-linecap="round"/>',
};
export var MTP_W_TYPES = ['washer', 'dishwasher', 'fridge', 'oven', 'vacuum', 'heater', 'tv', 'computer', 'garden', 'other'];
// The filters: kinds of equipment together, then what lacks its invoice.
export var MTP_W_GROUPS = { appliance: ['washer', 'dishwasher', 'fridge', 'oven', 'vacuum'], heating: ['heater'], media: ['tv', 'computer'], other: ['garden', 'other'] };
export var mtpWDrawing = (type) => `<svg class="wart" viewBox="0 0 80 80" aria-hidden="true">${MTP_W_DRAW[type] || MTP_W_DRAW.other}</svg>`;

// The top bar's own drawing on this tab: a certificate, a fridge and a washing machine, left of the workbench.
export var mtpWScene = () =>
  `<svg class="wscene" viewBox="0 0 184 80" aria-hidden="true"><g transform="translate(6 12)"><rect width="50" height="40" rx="2" fill="#fffdf5" stroke="#c99a3d" stroke-width="3"/><path d="M10 10h30M14 16h22M10 22h18" stroke="#94a3b8" stroke-width="2"/><path d="M33 30l-3 14 6-3 6 3-3-14z" fill="#e03131"/><circle cx="36" cy="27" r="7" fill="#f59f00"/><circle cx="36" cy="27" r="4.5" fill="#ffd43b"/><path d="M33.500 27l2 2 3.500-4" stroke="#8a5a00" fill="none" stroke-width="1.3"/></g><svg x="68" y="12" width="70" height="70" viewBox="0 0 80 80">${MTP_W_DRAW.fridge}</svg><svg x="122" y="22" width="58" height="58" viewBox="0 0 80 80">${MTP_W_DRAW.washer}</svg></svg>`;

export var mtpWBlank = (today) => ({ name: '', type: 'other', bought: today, length: 2, unit: 'years', remind: 60, support: '', invoice: '', manual: '', files: [], picked: {} });
/** A warranty in the form: whole years are edited as years. */
export var mtpWForm = (w) => Object.assign({}, w, w.months % 12 ? { length: w.months, unit: 'months' } : { length: w.months / 12, unit: 'years' }, { picked: {} });

var mtpWDate = (iso, lang) => {
  // Noon: the day stays the same in every time zone.
  var d = new Date(`${iso}T12:00:00`);
  try {
    return d.toLocaleDateString(lang, { day: 'numeric', month: 'short', year: 'numeric' });
  } catch (_err) {
    return iso;
  }
};
/** "in 23 days", "in 6 months", "in 2 years" (or "16 days ago"), in the panel's language. */
export var mtpWWhen = (days, lang) => {
  var n = Math.abs(days);
  var [value, unit] = n < 60 ? [n, 'day'] : n < 1095 ? [Math.round(n / 30.44), 'month'] : [Math.floor(n / 365.25), 'year'];
  var signed = days < 0 ? -value : value;
  try {
    return new Intl.RelativeTimeFormat(lang, { numeric: 'auto' }).format(signed, unit);
  } catch (_err) {
    return `${signed} ${unit}`;
  }
};
/** "2 years", "18 months", in the panel's language. */
export var mtpWLength = (months, lang) => {
  var [value, unit] = months % 12 ? [months, 'month'] : [months / 12, 'year'];
  try {
    return new Intl.NumberFormat(lang, { style: 'unit', unit, unitDisplay: 'long' }).format(value);
  } catch (_err) {
    return `${value} ${unit}`;
  }
};
/** What the after-sales contact opens: a phone call, or a web page. */
export var mtpWContact = (support) => (/^https?:\/\//i.test(support) ? support : support ? `tel:${support.replace(/[^\d+]/g, '')}` : '');
var mtpWCap = (s) => s.charAt(0).toUpperCase() + s.slice(1);

var mtpWLink = (href, icon, label) =>
  `<a class="btn wbtn" href="${mtpEsc(href)}"${href.startsWith('tel:') ? '' : ' target="_blank" rel="noopener noreferrer"'}><ha-icon icon="${icon}"></ha-icon>${mtpEsc(label)}</a>`;
/** The button of a document: the file kept, else its web address, else nothing (the invoice: the way to add it). */
var mtpWDocument = (w, doc, icon, t) => {
  if ((w.files || []).includes(doc)) return `<button class="btn wbtn" type="button" data-act="w-open" data-item="${mtpEsc(w.id)}" data-doc="${doc}"><ha-icon icon="${icon}"></ha-icon>${mtpEsc(t[`w_${doc}`])}</button>`;
  if (/^https?:\/\//i.test(w[doc] || '')) return mtpWLink(w[doc], icon, t[`w_${doc}`]);
  return doc === 'invoice' ? `<button class="btn wbtn wmiss" type="button" data-act="w-edit" data-item="${mtpEsc(w.id)}"><ha-icon icon="mdi:plus"></ha-icon>${mtpEsc(t.w_add_invoice)}</button>` : '';
};
var mtpWSupport = (w, t) => {
  var href = mtpWContact(w.support);
  return href ? mtpWLink(href, href.startsWith('tel:') ? 'mdi:phone-outline' : 'mdi:lifebuoy', t.w_support) : '';
};
export var mtpWHasInvoice = (w) => !!w.invoice || (w.files || []).includes('invoice');
var MTP_W_TONE = { soon: 'warn', ok: 'ok', expired: 'idle' };

var mtpWCard = (w, t, lang) => {
  var tone = MTP_W_TONE[w.status];
  var when = w.days_left < 0 ? mtpFill(t.w_ended, { when: mtpWWhen(w.days_left, lang) }) : mtpWCap(mtpWWhen(w.days_left, lang));
  var arc = 150.8;
  return `<section class="wcard w-${tone}" data-key="w-${mtpEsc(w.id)}">
      <div class="whead"><span class="wpic">${mtpWDrawing(w.type)}</span>
        <span class="wtxt"><span class="wname">${mtpEsc(w.name)}</span><span class="wlen">${mtpEsc(mtpWLength(w.months, lang))}</span><span class="wpill">${mtpEsc(when)}</span></span>
        <svg class="wring" viewBox="0 0 58 58" role="img" aria-label="${w.percent} %"><circle cx="29" cy="29" r="24" class="wtrack"/>${w.percent ? `<circle cx="29" cy="29" r="24" class="wleft" stroke-dasharray="${((arc * w.percent) / 100).toFixed(1)} 151" transform="rotate(-90 29 29)"/>` : ''}<text x="29" y="33.5" text-anchor="middle">${w.percent} %</text></svg></div>
      <div class="wdates"><span><b>${mtpEsc(t.w_bought)}</b>${mtpEsc(mtpWDate(w.bought, lang))}</span><span><b>${mtpEsc(t.w_end)}</b>${mtpEsc(mtpWDate(w.end, lang))}</span>
        <button class="btn wbtn wedit" type="button" data-act="w-edit" data-item="${mtpEsc(w.id)}" title="${mtpEsc(t.edit)}" aria-label="${mtpEsc(`${t.edit} · ${w.name}`)}"><ha-icon icon="mdi:pencil-outline"></ha-icon></button></div>
      <div class="wacts">${mtpWDocument(w, 'invoice', 'mdi:file-document-outline', t)}${mtpWSupport(w, t)}${mtpWDocument(w, 'manual', 'mdi:book-open-page-variant-outline', t)}</div>
    </section>`;
};

var mtpWAlert = (w, t, lang) =>
  `<section class="walert" data-key="wa-${mtpEsc(w.id)}"><span class="wpic">${mtpWDrawing(w.type)}</span>
    <span class="wtxt"><span class="wname">${mtpEsc(mtpFill(t.w_alert, { name: w.name, when: mtpWWhen(w.days_left, lang) }))}</span><span class="wlen">${mtpEsc(`${mtpWDate(w.end, lang)} · ${t.w_alert_text}`)}</span></span>
    <span class="wacts">${mtpWSupport(w, t)}${mtpWDocument(w, 'invoice', 'mdi:file-document-outline', t)}<button class="btn wbtn" type="button" data-act="w-later" data-item="${mtpEsc(w.id)}"><ha-icon icon="mdi:clock-outline"></ha-icon>${mtpEsc(t.w_later)}</button></span></section>`;

/** The tab: the counts, the alerts (not the ones put off), the filters and the cards. */
export var mtpWTab = (list, filter, t, lang) => {
  var count = (s) => list.filter((w) => w.status === s).length;
  var over = count('expired');
  var tiles = [
    [list.length - over, t.w_ok, 'mdi:shield-check-outline', 'ok'],
    [count('soon'), t.w_soon, 'mdi:clock-alert-outline', count('soon') ? 'warn' : 'idle'],
    [over, t.w_expired, 'mdi:shield-off-outline', 'idle'],
    [`${list.filter(mtpWHasInvoice).length} / ${list.length}`, t.w_docs, 'mdi:file-document-outline', 'idle'],
  ];
  if (!list.length)
    return `${MTP_W_DEFS}<div class="wnone">${mtpWDrawing('other')}<span>${mtpEsc(t.w_none)}</span><button class="btn primary" type="button" data-act="w-new">${mtpEsc(t.w_add)}</button></div>`;
  var keep = (w) => (filter === 'all' ? true : filter === 'no_invoice' ? !mtpWHasInvoice(w) : (MTP_W_GROUPS[filter] || []).includes(w.type));
  var groups = Object.keys(MTP_W_GROUPS).filter((g) => list.some((w) => MTP_W_GROUPS[g].includes(w.type)));
  var filters = ['all', ...(groups.length > 1 ? groups : []), ...(list.some((w) => !mtpWHasInvoice(w)) ? ['no_invoice'] : [])];
  var label = (f) => (f === 'all' ? t.f_all : f === 'other' ? t.cat_other : f === 'no_invoice' ? t.w_no_invoice : t[`wg_${f}`]);
  return `${MTP_W_DEFS}<div class="tiles">${tiles.map(([n, k, icon, tone]) => `<div class="tile wtile w-${tone}"><span class="wic"><ha-icon icon="${icon}"></ha-icon></span><span class="wtxt"><span class="n">${mtpEsc(n)}</span><span class="k">${mtpEsc(k)}</span></span></div>`).join('')}</div>
    ${list.filter((w) => w.status === 'soon' && !w.snoozed).map((w) => mtpWAlert(w, t, lang)).join('')}
    ${filters.length > 1 ? `<div class="chips">${filters.map((f) => `<button type="button" class="chip${f === filter ? ' on' : ''}" data-act="filter" data-filter="${f}">${mtpEsc(label(f))}</button>`).join('')}</div>` : ''}
    <div class="wgrid">${list.filter(keep).map((w) => mtpWCard(w, t, lang)).join('')}</div>`;
};

/** The form: the device (one of Home Assistant's, or any name), its purchase, the length, the contact and the documents. */
export var mtpWEditor = (f, t, invalid, devices, busy) => {
  var bad = (k) => (invalid === k ? ' invalid' : '');
  var opt = (value, text, current) => `<option value="${value}"${String(value) === String(current) ? ' selected' : ''}>${mtpEsc(text)}</option>`;
  var document = (doc) => {
    var file = f.picked[doc]?.name || ((f.files || []).includes(doc) && !(f.dropped || []).includes(doc) ? t.w_kept : '');
    return `<div class="field span2${bad(doc)}"><span>${mtpEsc(t[`w_${doc}_f`])}</span><span class="wdoc"><input type="url" placeholder="https://" data-wfield="${doc}" value="${mtpEsc(f[doc] || '')}" aria-label="${mtpEsc(t[`w_${doc}_f`])}">
        <label class="btn wbtn"><ha-icon icon="mdi:paperclip"></ha-icon>${mtpEsc(t.w_file)}<input type="file" accept="application/pdf,image/png,image/jpeg" data-wfile="${doc}"></label></span>
        ${file ? `<span class="wkept"><ha-icon icon="mdi:file-check-outline"></ha-icon>${mtpEsc(file)}<button class="wdrop" type="button" data-act="w-drop" data-doc="${doc}" title="${mtpEsc(t.delete)}" aria-label="${mtpEsc(t.delete)}"><ha-icon icon="mdi:close"></ha-icon></button></span>` : ''}</div>`;
  };
  var off = busy ? ' disabled' : '';
  return `<section class="card form editor" data-key="weditor-${mtpEsc(f.id || 'new')}"><h2>${mtpEsc(f.id ? f.name : t.w_add)}</h2>
    <div class="wform">
      <label class="field span2${bad('name')}"><span>${mtpEsc(t.w_device)}</span><input type="text" maxlength="80" list="mtp-devices" autocomplete="off" data-wfield="name" value="${mtpEsc(f.name)}"><datalist id="mtp-devices">${devices.map((d) => `<option value="${mtpEsc(d.name)}"></option>`).join('')}</datalist></label>
      <label class="field"><span>${mtpEsc(t.w_type)}</span><select data-wfield="type">${MTP_W_TYPES.map((k) => opt(k, k === 'vacuum' || k === 'garden' || k === 'other' ? t[`cat_${k}`] : t[`wt_${k}`], f.type)).join('')}</select></label>
      <label class="field${bad('bought')}"><span>${mtpEsc(t.w_bought)}</span><input type="date" data-wfield="bought" value="${mtpEsc(f.bought || '')}"></label>
      <label class="field${bad('months')}"><span>${mtpEsc(t.w_length)}</span><span class="wdoc"><input type="number" min="1" max="600" step="1" data-wfield="length" value="${mtpEsc(f.length)}"><select data-wfield="unit" aria-label="${mtpEsc(t.f_unit)}">${opt('years', t.w_years, f.unit)}${opt('months', t.u_months, f.unit)}</select></span></label>
      <label class="field${bad('remind')}"><span>${mtpEsc(t.w_remind)}</span><input type="number" min="0" max="365" step="1" data-wfield="remind" value="${mtpEsc(f.remind)}"></label>
      <label class="field span2${bad('support')}"><span>${mtpEsc(t.w_support_f)}</span><input type="text" maxlength="1000" data-wfield="support" value="${mtpEsc(f.support || '')}"></label>
      ${document('invoice')}${document('manual')}
    </div>
    <p class="note">${mtpEsc(t.w_files_note)}</p>
    ${f.deleting ? `<div class="actions wask" role="alert"><span class="grow">${mtpEsc(t.w_delete_ask)}</span>
      <button class="btn ghost" type="button" data-act="w-keep">${mtpEsc(t.cancel)}</button>
      <button class="btn danger" type="button" data-act="w-delete-yes">${mtpEsc(t.delete)}</button></div></section>` : `<div class="actions">${f.id ? `<button class="btn danger" type="button" data-act="w-delete"${off}>${mtpEsc(t.delete)}</button>` : ''}<span class="grow"></span>
      <button class="btn ghost" type="button" data-act="w-cancel"${off}>${mtpEsc(t.cancel)}</button>
      <button class="btn primary" type="button" data-act="w-save"${off}>${mtpEsc(busy ? '…' : t.save)}</button></div></section>`}`;
};

export var MTP_W_CSS = `
  .wdefs { position: absolute; }
  .wask .grow { min-width: 200px; font-size: 13.5px; font-weight: 600; } .wask { flex-wrap: wrap; }
  .wscene { position: absolute; right: 290px; bottom: 10px; height: 80px; width: 184px; } @media (max-width: 1020px) { .wscene { display: none; } }
  .w-ok { --c: var(--ok); } .w-warn { --c: var(--warn); } .w-idle { --c: var(--idle); }
  .wtile { flex-direction: row; align-items: center; gap: 14px; }
  .wic { flex: none; width: 42px; height: 42px; border-radius: 50%; display: grid; place-items: center; --mdc-icon-size: 22px; color: color-mix(in srgb, var(--c) 80%, var(--primary-text-color)); background: color-mix(in srgb, var(--c) 15%, transparent); }
  .wtile.w-ok .n, .wtile.w-warn .n { color: color-mix(in srgb, var(--c) 75%, var(--primary-text-color)); }
  .wtxt { flex: 1; min-width: 0; display: flex; flex-direction: column; align-items: flex-start; gap: 3px; }
  .wname { max-width: 100%; font-size: 15px; font-weight: 700; overflow-wrap: anywhere; } .wlen { font-size: 12.5px; color: var(--secondary-text-color); }
  .wpill { font-size: 12px; font-weight: 600; padding: 3px 10px; border-radius: 999px; color: color-mix(in srgb, var(--c) 60%, var(--primary-text-color)); background: color-mix(in srgb, var(--c) 15%, transparent); }
  .wart { display: block; width: 80px; height: 80px; }
  .wpic { flex: none; padding: 7px; border-radius: 14px; background: color-mix(in srgb, var(--accent) 9%, transparent); }
  .walert { display: flex; flex-wrap: wrap; align-items: center; gap: 12px 16px; padding: 10px 16px; border-radius: 14px; background: color-mix(in srgb, var(--warn) 16%, var(--card-background-color, #fff)); box-shadow: var(--ha-card-box-shadow, 0 1px 3px rgba(0,0,0,.08)); }
  .walert .wpic { padding: 0; background: none; } .walert .wart { width: 68px; height: 68px; } .walert .wtxt { flex: 1 1 260px; } .walert .wacts { margin-top: 0; }
  .wgrid { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(330px, 100%), 1fr)); gap: 14px; }
  .wcard { display: flex; flex-direction: column; gap: 12px; padding: 14px; border-radius: 14px; background: var(--card-background-color, #fff); box-shadow: var(--ha-card-box-shadow, 0 1px 3px rgba(0,0,0,.08)); }
  .whead { display: flex; align-items: center; gap: 12px; } .w-idle .wpic { opacity: .7; }
  .wring { flex: none; width: 56px; height: 56px; } .wring circle { fill: none; stroke-width: 6; } .wtrack { stroke: color-mix(in srgb, var(--primary-text-color) 12%, transparent); } .wleft { stroke: var(--c); stroke-linecap: round; }
  .wring text { font-size: 13px; font-weight: 700; fill: color-mix(in srgb, var(--c) 60%, var(--primary-text-color)); }
  .wdates { display: grid; grid-template-columns: 1fr 1fr auto; align-items: center; gap: 8px; padding-top: 12px; border-top: 1px solid var(--divider-color, rgba(127,127,127,.18)); font-size: 12.5px; color: var(--secondary-text-color); }
  .wdates span { display: flex; flex-direction: column; gap: 1px; } .wdates b { font-size: 13px; font-weight: 600; color: var(--primary-text-color); }
  .wacts { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; margin-top: auto; }
  .wbtn { display: inline-flex; align-items: center; gap: 6px; text-decoration: none; --mdc-icon-size: 16px; } .wbtn:focus-visible, .wbtn:focus-within { outline: 2px solid var(--accent); outline-offset: 2px; }
  .wmiss { color: color-mix(in srgb, var(--warn) 55%, var(--primary-text-color)); } .wedit { padding: 6px 8px; }
  .wnone { display: flex; flex-direction: column; align-items: center; gap: 12px; padding: 40px 16px; text-align: center; color: var(--secondary-text-color); font-size: 14px; }
  .wform { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; } .wform .field { min-width: 0; } @media (max-width: 860px) { .wform { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
  .wdoc { display: flex; align-items: center; gap: 6px; } .wdoc > input { flex: 1; min-width: 0; width: 100%; } .wdoc .wbtn input { position: absolute; width: 1px; height: 1px; opacity: 0; }
  .wkept { display: flex; align-items: center; gap: 6px; font-size: 12px; overflow-wrap: anywhere; --mdc-icon-size: 16px; } .wdrop { display: grid; place-items: center; padding: 4px; border: 0; background: none; color: inherit; cursor: pointer; }
`;
