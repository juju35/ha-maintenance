// The top bar's scenes, one per tab, each on its own wall and floor: the workshop (due), the laundry room (warranties),
// the house through the seasons (calendar), the archives (history) and the plant room (settings). They follow the
// panel's data: what is overdue, the warranty about to end, the season, the tasks done, the thresholds and the
// reminder. A phone's normal header, all text, keeps one object of the scene.
// In the drawings, [light|dark] is a colour that follows the theme.
import { mtpEsc } from "./core.js";
import { MTP_W_DRAW } from "./warranties.js";

const mtpSTint = (svg, night) => svg.replace(/\[([^[\]|]*)\|([^[\]|]*)\]/g, night ? '$2' : '$1');

const mtpSGear = (x, y, r, color, hole, teeth) =>
  `<g transform="translate(${x} ${y})"><g fill="${color}">${Array.from({ length: teeth }, (_, i) => `<rect x="${-r * 0.2}" y="${-r * 1.28}" width="${r * 0.4}" height="${r * 0.5}" rx="${r * 0.07}" transform="rotate(${(360 / teeth) * i})"/>`).join('')}<circle r="${r}"/></g><circle r="${r * 0.62}" fill="#fff" opacity=".22"/><circle r="${r * 0.36}" fill="${hole}"/></g>`;
const mtpSBinder = (x, y, h, color) =>
  `<rect x="${x}" y="${y - h}" width="11" height="${h}" rx="1.5" fill="${color}"/><rect x="${x + 2.5}" y="${y - h + 4}" width="6" height="8" rx="1" fill="#fff"/><circle cx="${x + 5.5}" cy="${y - 6}" r="1.8" fill="#fff" opacity=".8"/>`;
const mtpSPlant = (x, y) =>
  `<g transform="translate(${x} ${y})"><path d="M0-10q-12-3-13-15q12 1 13 15ZM0-10q-3-14 4-21q7 10-4 21ZM0-10q12-1 14-12q-13-1-14 12Z" fill="#3da35d"/><path d="M-7-11H7L5 0H-5Z" fill="#e07a4b"/></g>`;

// What a badge says: all good, look at it soon, late.
const MTP_S_MARK = {
  ok: ['#2f9e44', '<path d="M-3.5 .5l2.5 2.5 4.5-5" stroke="#fff" stroke-width="2" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'],
  warn: ['#e67700', '<path d="M0-4.5v4.5" stroke="#fff" stroke-width="2.2" stroke-linecap="round"/><circle cy="3.5" r="1.3" fill="#fff"/>'],
  bad: ['#e03131', '<path d="M0-4.5v4.5" stroke="#fff" stroke-width="2.2" stroke-linecap="round"/><circle cy="3.5" r="1.3" fill="#fff"/>'],
  idle: ['#8793a1', '<path d="M-3.5-3.5l7 7M3.5-3.5l-7 7" stroke="#fff" stroke-width="2" stroke-linecap="round"/>'],
};
const mtpSShield = (x, y, tone) =>
  `<g transform="translate(${x} ${y})"><path d="M0-9l8 3v6q0 7-8 10q-8-3-8-10v-6z" fill="${MTP_S_MARK[tone][0]}" stroke="#fff" stroke-width="1.5"/>${MTP_S_MARK[tone][1]}</g>`;
const mtpSBadge = (x, y, tone) => `<g transform="translate(${x} ${y})"><circle r="9.5" fill="${MTP_S_MARK[tone][0]}" stroke="#fff" stroke-width="2"/>${MTP_S_MARK[tone][1]}</g>`;
const mtpSDevice = (type, x, y, size) => `<svg x="${x}" y="${y}" width="${size}" height="${size}" viewBox="0 0 80 80">${MTP_W_DRAW[type] || MTP_W_DRAW.other}</svg>`;

const MTP_S_TOOLBOX =
  '<rect x="1036" y="50" width="62" height="30" rx="3" fill="#e8590c"/><rect x="1036" y="50" width="62" height="10" rx="3" fill="#f97316"/><path d="M1055 50v-6h24v6" fill="none" stroke="#7c2d12" stroke-width="3" stroke-linejoin="round"/><rect x="1062" y="57" width="10" height="7" rx="1" fill="#ffd8a8"/><path d="M1042 70h50" stroke="#c2410c" stroke-width="1.5"/>';

// ── Due: the workshop ── late: the wrench at work, the beacon and the wall calendar red; soon: amber.
const mtpSDue = ({ tone }) => {
  const bad = tone === 'bad';
  const low = tone !== 'ok';
  const look = bad ? '#e03131' : low ? '#e67700' : '#0d9488';
  return `
    <defs><linearGradient id="mtps-l" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffe9a8" stop-opacity=".75"/><stop offset="1" stop-color="#ffe9a8" stop-opacity="0"/></linearGradient><linearGradient id="mtps-r" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5a6675"/><stop offset="1" stop-color="#2d3642"/></linearGradient></defs>
    <path d="M812 16L758 58H886L832 16Z" fill="url(#mtps-l)"/>
    <rect x="566" y="5" width="170" height="46" rx="3" fill="[#f6e3bf|#4d4230]" stroke="[#d9b98a|#6e5c3f]" stroke-width="2"/>
    <path d="M574 13H730M574 23H730M574 33H730M574 43H730" stroke="[#cda877|#7d6a4b]" stroke-width="2" stroke-linecap="round" stroke-dasharray=".1 9.7"/>
    <path d="M582 12v5M600 12v5M618 12v5" stroke="#7b6a55" stroke-width="1.5"/>
    <path d="M578 16h8v6h-2.5v22a1.5 1.5 0 0 1-3 0V22H578Z" fill="#64748b"/><rect x="579.5" y="29" width="5" height="16" rx="2" fill="#f97316"/>
    <path d="M598 16h4v14h-4Z" fill="#94a3b8"/><rect x="596.5" y="28" width="7" height="17" rx="3" fill="#0d9488"/>
    <path d="M615 17l3 12 3-12" stroke="#64748b" stroke-width="3" fill="none" stroke-linecap="round"/><path d="M618 28q-7 6-5 17M618 28q7 6 5 17" stroke="#e03131" stroke-width="3.5" fill="none" stroke-linecap="round"/>
    <g class="gear">${mtpSGear(654, 28, 13, '#14b8a6', '[#f6e3bf|#4d4230]', 8)}</g>
    ${bad ? `<g opacity=".25" fill="#7b5a2c"><path d="M686 12a7 7 0 0 0 3 10v18a3 3 0 0 0 6 0V22a7 7 0 0 0 3-10l-3 5h-6Z"/></g>` : `<path d="M686 12a7 7 0 0 0 3 10v18a3 3 0 0 0 6 0V22a7 7 0 0 0 3-10l-3 5h-6Z" fill="#64748b"/>`}
    <rect x="712" y="11" width="18" height="33" rx="2" fill="#fff" stroke="${low ? '#e59500' : '#14b8a6'}" stroke-width="2"/><path d="M716 14v27M719.5 14v27M723 14v27M726.5 14v27" stroke="${low ? '#f5b83d' : '#7fdccb'}" stroke-width="1.8"/>
    <path d="M822 0v7" stroke="#475569" stroke-width="2"/><path d="M808 17q2-11 14-11t14 11Z" fill="#0f766e"/><ellipse cx="822" cy="17" rx="8" ry="2.5" fill="#fff3c4"/>
    <rect x="560" y="57" width="380" height="6" rx="1.5" fill="[#b97a43|#8a5a32]"/><rect x="560" y="61.5" width="380" height="2" fill="[#94602f|#6a4425]"/>
    <path d="M572 63h9v17h-9ZM919 63h9v17h-9Z" fill="[#94602f|#6a4425]"/><rect x="590" y="65" width="74" height="13" rx="1.5" fill="[#a86c39|#7a4d29]"/><path d="M620 71h14" stroke="#f1d6ae" stroke-width="2" stroke-linecap="round"/>
    <path d="M584 57v-6h20v6ZM580 45h12v6h-12ZM596 45h12v6h-12Z" fill="#3b6fb6"/><path d="M590 48h26" stroke="#8b98a8" stroke-width="2.5"/><path d="M616 43v10" stroke="#8b98a8" stroke-width="2" stroke-linecap="round"/>
    <path d="M776 51q0-10 46-10t46 10v3q0 4-46 4t-46-4Z" fill="url(#mtps-r)"/><ellipse cx="822" cy="49" rx="45" ry="8" fill="#6d7a8a"/><ellipse cx="822" cy="48.5" rx="36" ry="5.5" fill="#4a5563"/><path d="M798 49h48" stroke="#f97316" stroke-width="5" stroke-linecap="round"/><path d="M801 46.5l3 5M808 46.5l3 5M815 46.5l3 5M822 46.5l3 5M829 46.5l3 5M836 46.5l3 5" stroke="#ffc59a" stroke-width="1.3"/>
    ${bad ? '<g class="wrench busy"><path d="M868 30l-19 15" stroke="#e03131" stroke-width="5" stroke-linecap="round"/><path d="M865 25a8 8 0 0 1 11-3l-5 5 1 4 5 1 4-5a8 8 0 0 1-9 9q-6-2-7-11Z" fill="#e03131"/></g><circle class="beam" cx="900" cy="42" r="9" fill="#e03131" opacity=".25"/>' : ''}
    <path d="M894 51v-7a6 6 0 0 1 12 0v7Z" fill="${bad ? '#e03131' : low ? '#f59f00' : '#2f9e44'}"/><path d="M897 46v-2a3 3 0 0 1 3-3" stroke="#fff" stroke-width="1.5" fill="none" stroke-linecap="round" opacity=".65"/><rect x="891" y="51" width="18" height="6" rx="1" fill="#334155"/>
    <rect x="956" y="8" width="70" height="3.5" rx="1" fill="[#b97a43|#8a5a32]"/><path d="M964 11.5v5M1018 11.5v5" stroke="[#94602f|#6a4425]" stroke-width="2"/><path d="M960 1h12v7h-12ZM976 -1h10v9h-10Z" fill="#60a5fa"/><rect x="992" y="1" width="26" height="7" rx="1" fill="#f1c27d"/>
    <g><rect x="962" y="24" width="50" height="34" rx="3" fill="#fff" stroke="#cbd5e1" stroke-width="1.5"/><path d="M962 33v-6a3 3 0 0 1 3-3h41a3 3 0 0 1 3 3v6Z" fill="${look}"/><path d="M972 21v6M1002 21v6" stroke="#475569" stroke-width="2.5" stroke-linecap="round"/>${low ? `<path d="M987 38v9" stroke="${look}" stroke-width="4" stroke-linecap="round"/><circle cx="987" cy="53" r="2.3" fill="${look}"/>` : `<path d="M978 46l6 6 12-12" stroke="#2f9e44" stroke-width="4" fill="none" stroke-linecap="round" stroke-linejoin="round"/>`}</g>
    ${MTP_S_TOOLBOX}
    <rect x="960" y="66" width="16" height="14" rx="1.5" fill="#cbd5e1"/><path d="M958 66h20" stroke="#64748b" stroke-width="2.5" stroke-linecap="round"/><path d="M986 80V68q0-3 3-3h10q3 0 3 3v12Z" fill="#3b82f6"/><rect x="990" y="60" width="8" height="5" fill="#1e3a5f"/><rect x="988" y="70" width="12" height="6" fill="#fff"/>`;
};

// ── Warranties: the laundry room ── a shield on each piece of equipment kept. The five places show the usual ones; the
// other types that have a warranty take the place of those that have none, the ones about to end first.
const MTP_S_PLACES = [
  { type: 'fridge', x: 750, y: 3, size: 80, mark: [811, 17] },
  { type: 'washer', x: 822, y: 24, size: 58, mark: [851, 33] },
  { type: 'dishwasher', x: 872, y: 24, size: 58, mark: [918, 38] },
  { type: 'oven', x: 921, y: 20, size: 62, mark: [970, 34] },
  { type: 'tv', x: 1000, y: 3, size: 68, mark: [1072, 17] },
];
const MTP_S_WORST = ['soon', 'ok', 'expired'];
export const mtpSSlots = (warranties) => {
  const known = {};
  for (const w of warranties)
    if (!(w.type in known) || MTP_S_WORST.indexOf(w.status) < MTP_S_WORST.indexOf(known[w.type])) known[w.type] = w.status;
  const usual = MTP_S_PLACES.map((p) => p.type);
  const others = Object.keys(known)
    .filter((type) => !usual.includes(type))
    .sort((a, b) => MTP_S_WORST.indexOf(known[a]) - MTP_S_WORST.indexOf(known[b]));
  return MTP_S_PLACES.map((place) => {
    const type = place.type in known ? place.type : others.shift() || place.type;
    return { ...place, type, status: known[type] };
  });
};
const MTP_S_TONE = { soon: 'warn', ok: 'ok', expired: 'idle' };
const mtpSSlot = (s) => mtpSDevice(s.type, s.x, s.y, s.size) + (s.status ? mtpSShield(...s.mark, MTP_S_TONE[s.status] || 'ok') : '');
const mtpSWarranties = ({ warranties }) => {
  const slots = mtpSSlots(warranties);
  return `
    <rect x="545" y="36" width="104" height="4" rx="1" fill="[#b97a43|#8a5a32]"/><path d="M556 40v7M638 40v7" stroke="[#94602f|#6a4425]" stroke-width="2.5"/>
    ${mtpSBinder(552, 36, 29, '#0d9488')}${mtpSBinder(565, 36, 29, '#2b7bd6')}${mtpSBinder(578, 36, 29, '#e8590c')}${mtpSBinder(591, 36, 29, '#8250c4')}<g transform="rotate(-14 612 36)">${mtpSBinder(608, 36, 28, '#c98a00')}</g><path d="M628 36V22h14v14Z" fill="#fff" stroke="#d1b98f"/><path d="M631 26h8M631 30h6" stroke="#94a3b8" stroke-width="1.5"/>
    <path d="M548 80V60h46v20Z" fill="[#e0ab6a|#8b6237]"/><path d="M548 60h46l-4-5h-38Z" fill="[#f0c48b|#a5784a]"/><path d="M564 60h14v8h-14Z" fill="[#fbe6c6|#c79c69]"/><path d="M606 80V52q0-2 2-2h20q2 0 2 2v28Z" fill="#fff" stroke="#cbd5e1"/><path d="M606 80l4-3 4 3 4-3 4 3 4-3 4 3" fill="[#f7dfb3|#4a3a23]"/><path d="M611 56h14M611 61h9M611 66h14" stroke="#94a3b8" stroke-width="1.7"/><path d="M618 72h7" stroke="#2f9e44" stroke-width="2.2"/>
    <rect x="664" y="6" width="76" height="50" rx="2" fill="#fffdf4" stroke="#c9942f" stroke-width="4"/><rect x="669.5" y="11.5" width="65" height="39" fill="none" stroke="#e8cd8d"/><path d="M684 19h36" stroke="#7a5b1a" stroke-width="3" stroke-linecap="round"/><path d="M677 27h50M677 33h34M677 39h26" stroke="#a8b3c1" stroke-width="2" stroke-linecap="round"/><path d="M714 45l-3 15 7-3.5 7 3.5-3-15Z" fill="#d6336c"/><circle cx="718" cy="42" r="9" fill="#f59f00"/><circle cx="718" cy="42" r="6" fill="#ffd43b"/><path d="M715 42l2.3 2.3 4-4.6" stroke="#7a4d00" fill="none" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
    <rect x="828" y="19" width="152" height="5" rx="1.5" fill="[#b97a43|#8a5a32]"/>
    <path d="M838 19V8h9v11ZM850 19V4h7v15Z" fill="#7cc4a4"/><path d="M838 11h9M850 8h7" stroke="#fff" stroke-width="2"/><g transform="translate(960 19) scale(.6)">${mtpSPlant(0, 0)}</g>
    <rect x="996" y="64" width="84" height="16" rx="2" fill="[#c98d54|#7d5530]"/><path d="M1038 66v12" stroke="[#94602f|#55371c]"/><path d="M1032 71v3M1044 71v3" stroke="#fff3da" stroke-width="2" stroke-linecap="round"/>
    ${slots.map(mtpSSlot).join('')}`;
};

// ── Calendar: the house through the seasons ── the year up to now, so the current one comes last, at the
// right (never cut in a narrow panel): framed in full colour, with the state of what is due. The three before it are
// veiled, ticked when something was done in them over the last year.
const MTP_S_SEASONS = [
  {
    sky: '[#cbeeff|#13294a]', ground: '[#8fd07f|#2f5d45]', roof: '[#d9603b|#7a3b2a]', leaves: ['#f9a8c4', '#fcc4d6'],
    extra: '<circle cx="118" cy="14" r="7" fill="[#ffd257|#e9e6d0]"/><path d="M116 72v-5M122 74v-5" stroke="#3da35d" stroke-width="2"/><circle cx="116" cy="65" r="3" fill="#ff7a90"/><circle cx="122" cy="67" r="3" fill="#ffc531"/>',
  },
  {
    sky: '[#8fd3ff|#142f58]', ground: '[#6cc05e|#2b6343]', roof: '[#d9603b|#7a3b2a]', leaves: ['#3da35d', '#57b86f'],
    extra: '<circle cx="118" cy="15" r="9" fill="[#ffc531|#f3f0dc]"/><path d="M118 1v3M118 26v3M104 15h3M129 15h3" stroke="[#ffc531|none]" stroke-width="2"/><path d="M112 74h16v-6h-11Z" fill="#e8590c"/><path d="M127 69l6-8" stroke="#3b444c" stroke-width="1.5"/><circle cx="116" cy="75" r="2.5" fill="#22282e"/><circle cx="125" cy="75" r="2.5" fill="#22282e"/>',
  },
  {
    sky: '[#ffe3bf|#2b2440]', ground: '[#d9a95a|#5c4a34]', roof: '[#c2502e|#6b3325]', leaves: ['#e8772e', '#f0a03c'],
    extra: '<path d="M44 41l5-4 5 4ZM58 41l5-3 5 3ZM88 41l5-4 4 4Z" fill="#e8772e"/><path d="M110 68q4-4 6 0M118 74q4-4 6 0M112 77q3-3 5 0" stroke="#c2502e" stroke-width="2.5" fill="none"/>',
  },
  {
    sky: '[#dbe7f5|#182544]', ground: '[#fff|#b8c6dc]', roof: '[#f7fbff|#cad6e8]', leaves: null,
    extra: `${Array.from({ length: 16 }, (_, i) => `<circle cx="${((i * 37) % 130) + 2}" cy="${((i * 23) % 60) + 4}" r="${1.2 + (i % 3) * 0.4}" fill="#fff"/>`).join('')}<path d="M82 14q-5-5 0-9q4-3 1-7" stroke="[#a9b8ca|#8b9ab5]" stroke-width="4" fill="none" stroke-linecap="round"/>`,
  },
];
const MTP_S_FIR =
  '<path d="M18 74v-6" stroke="#7a5233" stroke-width="4"/><path d="M18 26l10 15h-5l8 13h-5l7 14H3l7-14H5l8-13H8Z" fill="#2f8060"/><path d="M18 26l5 8q-5 3-10 0ZM8 52q10 5 20 0" fill="#fff" stroke="#fff"/>';
const mtpSTree = ([a, b]) =>
  `<path d="M18 73V50" stroke="#7a5233" stroke-width="4" stroke-linecap="round"/><circle cx="18" cy="42" r="12" fill="${a}"/><circle cx="10" cy="49" r="8" fill="${b}"/><circle cx="26" cy="49" r="8" fill="${b}"/>`;
const mtpSHouse = (s) =>
  `<path d="M40 72V42h50v30Z" fill="[#fff4e2|#aab4c8]"/><path d="M90 42h14v30H90Z" fill="[#e8d3b4|#8590a6]"/><path d="M78 25v-9h9v16Z" fill="[#b5533c|#6d3a2f]"/><path d="M34 43L50 21h46l14 22Z" fill="${s.roof}"/><path d="M33 44h78" stroke="[#7b8794|#56616e]" stroke-width="3" stroke-linecap="round"/><path d="M107 45v27" stroke="[#7b8794|#56616e]" stroke-width="2.5"/><rect x="47" y="49" width="13" height="11" rx="1" fill="[#8fd0f5|#ffd97a]" stroke="#fff" stroke-width="1.5"/><path d="M68 72V51h14v21Z" fill="#a4582f"/><circle cx="79" cy="62" r="1.2" fill="#ffd257"/>${s.leaves ? mtpSTree(s.leaves) : MTP_S_FIR}`;
/** The season of a date: 0 spring, 1 summer, 2 autumn, 3 winter; the other way round south of the equator. */
export const mtpSSeason = (date, south) => (Math.floor((date.getMonth() + 10) / 3) + (south ? 2 : 0)) % 4;
/** The seasons, this one left out, in which something was done over the last year. */
export const mtpSDone = (history, now, south) => {
  const since = new Date(now);
  since.setFullYear(since.getFullYear() - 1);
  const current = mtpSSeason(now, south);
  return new Set(history.map((h) => new Date(h.time)).filter((d) => d > since && d <= now).map((d) => mtpSSeason(d, south)).filter((s) => s !== current));
};
const mtpSCalendar = ({ tone, history, now, south }) => {
  const current = mtpSSeason(now, south);
  const done = mtpSDone(history, now, south);
  const year = [1, 2, 3, 0].map((n) => (current + n) % 4);
  const x = (n) => 551 + n * 138;
  return `${year.map((i, n) => {
    const s = MTP_S_SEASONS[i];
    return `<svg x="${x(n)}" y="2" width="134" height="78" viewBox="0 0 134 78"><rect width="134" height="78" fill="${s.sky}"/><path d="M0 66q40-10 70-4t64-3v21H0Z" fill="${s.ground}"/>${mtpSHouse(s)}${s.extra}${i === current ? mtpSBadge(96, 58, tone) : `<rect width="134" height="78" fill="[#eef6ff|#101d3a]" opacity="[.52|.55]"/>${done.has(i) ? mtpSBadge(96, 58, 'ok') : ''}`}</svg>`;
  }).join('')}<rect x="${x(3) + 0.5}" y="2.5" width="133" height="76" rx="3" fill="none" stroke="#14b8a6" stroke-width="3"/>`;
};

// ── History: the archives ── a line of the logbook ticked for each of the last six things done.
const MTP_S_LINES = [[9, 9, 22], [9, 20, 17], [9, 31, 24], [60, 10, 20], [60, 21, 24], [60, 32, 16]];
const mtpSLine = ([x, y, w], done) =>
  done
    ? `<rect x="${x}" y="${y}" width="7" height="7" rx="1.5" fill="#2f9e44"/><path d="M${x + 1.6} ${y + 3.6}l1.5 1.6 2.6-3" stroke="#fff" stroke-width="1.3" fill="none"/><path d="M${x + 11} ${y + 3.5}h${w}" stroke="#9aa6b8" stroke-width="2" stroke-linecap="round"/>`
    : `<rect x="${x + 0.5}" y="${y + 0.5}" width="6.5" height="6.5" rx="1.5" fill="none" stroke="#9aa6b8" stroke-width="1.3"/><path d="M${x + 11} ${y + 3.5}h${w}" stroke="#c3cbd8" stroke-width="2" stroke-dasharray="2 3"/>`;
const mtpSBook = (done) => `
    <path d="M0 54V5q26-8 52 2q26-10 52-2v49q-26-6-52 3q-26-9-52-3Z" fill="#5b3fa8"/><path d="M4 50V3q25-6 48 4v47q-23-8-48-4Z" fill="#fffdf6"/><path d="M100 50V3q-25-6-48 4v47q23-8 48-4Z" fill="#fff"/><path d="M52 7v47" stroke="#d8cdea" stroke-width="2"/>
    ${MTP_S_LINES.map((l, n) => mtpSLine(l, n < done)).join('')}<path d="M36 1l0 17 4-3.5 4 3.5V3" fill="#e03131"/>`;
const mtpSHistory = ({ history, t }) => {
  const done = history.length;
  // The stamp says "Done" in the panel's language, the letters smaller for a long word
  const word = String(t.done).toUpperCase();
  const size = Math.min(17, Math.round(76 / Math.max(1, word.length)));
  return `
    <rect x="545" y="3" width="150" height="77" rx="2" fill="[#a5703f|#6e4a2a]"/><rect x="550" y="7" width="140" height="31" fill="[#7d5230|#432c18]"/><rect x="550" y="43" width="140" height="33" fill="[#7d5230|#432c18]"/>
    ${mtpSBinder(553, 38, 28, '#0d9488')}${mtpSBinder(565.5, 38, 28, '#0d9488')}${mtpSBinder(578, 38, 26, '#2b7bd6')}${mtpSBinder(590.5, 38, 28, '#2b7bd6')}${mtpSBinder(603, 38, 27, '#8250c4')}${mtpSBinder(615.5, 38, 28, '#8250c4')}
    <rect x="634" y="20" width="24" height="18" rx="1" fill="#f1c27d"/><rect x="640" y="25" width="12" height="5" rx="1" fill="#fff"/><path d="M664 38V26q0-5 6-5t6 5v12Z" fill="#7cc4a4"/><circle cx="670" cy="16" r="4" fill="none" stroke="#3da35d" stroke-width="2.5"/>
    ${mtpSBinder(596, 76, 29, '#e8590c')}${mtpSBinder(608.5, 76, 27, '#e8590c')}${mtpSBinder(621, 76, 29, '#c98a00')}${mtpSBinder(633.5, 76, 29, '#c2255c')}
    <path d="M554 76h36v-5h-36ZM557 71h31v-5h-31ZM555 66h33v-5h-33Z" fill="#fff" stroke="#c9b8a0" stroke-width=".8"/><path d="M572 61v15" stroke="#e03131" stroke-width="2"/><rect x="652" y="52" width="34" height="24" rx="1" fill="#e6b36d"/><path d="M652 58h34" stroke="#b98542" stroke-width="1.5"/><rect x="662" y="62" width="14" height="6" fill="#fff"/>
    <rect x="712" y="62" width="196" height="5" rx="1.5" fill="[#b97a43|#8a5a32]"/><path d="M724 67h7v13h-7ZM889 67h7v13h-7Z" fill="[#94602f|#6a4425]"/>
    <g transform="translate(728 6)">${mtpSBook(done)}</g>
    <path d="M838 50l24-29 5 4-24 29-7 3Z" fill="#f59f00"/><path d="M862 21l5 4 3-4-5-4Z" fill="#ff8fa3"/><path d="M836 57l2-7 5 4Z" fill="#3b2a12"/>
    <g><rect x="872" y="55" width="30" height="7" rx="2" fill="#7a2236"/><path d="M876 55q0-5 6-6v-9h10v9q6 1 6 6Z" fill="#a83250"/><circle cx="887" cy="36" r="6.5" fill="#c2255c"/></g>
    <g transform="rotate(-7 960 30)"><rect x="924" y="10" width="76" height="40" rx="3" fill="#fff" stroke="[#d3c6ee|#8a7cb8]"/><rect x="930" y="15" width="64" height="30" rx="4" fill="none" stroke="#2f9e44" stroke-width="2.5"/><text x="962" y="${30 + size * 0.35}" font-size="${size}" font-weight="700" text-anchor="middle" fill="#2f9e44" letter-spacing="1">${mtpEsc(word)}</text></g><circle cx="957" cy="11" r="3" fill="#e03131"/>
    <g transform="translate(1056 34)"><circle r="22" fill="#fff" stroke="#6741d9" stroke-width="4"/><path d="M0-17v3M17 0h-3M0 17v-3M-17 0h3" stroke="#6741d9" stroke-width="2"/><path d="M0 0V-11M0 0l-8 5" stroke="#2b2150" stroke-width="2.8" stroke-linecap="round"/><circle r="2.2" fill="#2b2150"/><path d="M-20-22a30 30 0 0 0-10 24" stroke="[#8f6bf0|#b39bff]" stroke-width="3.5" fill="none" stroke-linecap="round"/><path d="M-36-3l6.5 8 5.5-8.5Z" fill="[#8f6bf0|#b39bff]"/></g>
    <path d="M940 80V62h50v18Z" fill="[#e0ab6a|#8b6237]"/><path d="M936 58h58v6h-58Z" fill="[#efc38a|#a5784a]"/><rect x="956" y="69" width="18" height="6" rx="1" fill="#fff"/>${mtpSPlant(1022, 80)}`;
};

// ── Settings: the plant room ── the sliders at the days and the percentage that make an item "soon" and at the time of
// the reminder; the bell struck through without a reminder.
const mtpSGears = `<g class="gear">${mtpSGear(1052, 48, 20, '#0d9488', '[#e6ebf2|#273342]', 10)}</g><g class="gear back">${mtpSGear(1084, 22, 11, '#f59f00', '[#e2e8f1|#212b38]', 8)}</g><g class="gear back">${mtpSGear(1026, 17, 8, '#64748b', '[#e2e8f1|#212b38]', 8)}</g>`;
const mtpSDays = (n, lang) => {
  try {
    return new Intl.NumberFormat(lang, { style: 'unit', unit: 'day', unitDisplay: 'narrow' }).format(n);
  } catch (_err) {
    return String(n);
  }
};
const mtpSSettings = ({ options, lang }) => {
  const on = !!options.notify_service;
  const days = Number(options.soon_days ?? 14) || 0;
  const percent = Number(options.soon_percent ?? 15) || 0;
  const time = String(options.reminder_time || '09:00').slice(0, 5);
  const [h, m] = time.split(':').map(Number);
  const breakers = [14, 45]
    .map((y, row) =>
      Array.from({ length: 8 }, (_, i) => {
        const up = row ? i !== 2 : i !== 5;
        return `<rect x="${558 + i * 13.5}" y="${y}" width="11" height="19" rx="1.5" fill="#fbfcfe" stroke="#b4c0ce"/><rect x="${561 + i * 13.5}" y="${y + (up ? 4 : 10)}" width="5" height="7" rx="1" fill="${up ? '#0d9488' : '#94a3b8'}"/>`;
      }).join(''),
    )
    .join('');
  const sliders = [
    [24, days / 30, '#2dd4bf', mtpSDays(days, lang)],
    [41, percent / 50, '#fbbf24', `${percent} %`],
    [57, (h + m / 60) / 24, '#74b9ff', time],
  ]
    .map(([y, part, color, text]) => {
      const at = Math.round(6 + 50 * Math.max(0, Math.min(1, part || 0)));
      return `<path d="M708 ${y}h62" stroke="#17212d" stroke-width="5" stroke-linecap="round"/><path d="M708 ${y}h${at}" stroke="${color}" stroke-width="5" stroke-linecap="round"/><circle cx="${708 + at}" cy="${y}" r="6.5" fill="#fff" stroke="${color}" stroke-width="2.5"/><rect x="782" y="${y - 6}" width="35" height="12" rx="2.5" fill="#0f1a24"/><text x="799.5" y="${y + 3.6}" font-size="${text.length > 5 ? 8 : 10}" font-weight="700" text-anchor="middle" fill="${color}">${mtpEsc(text)}</text>`;
    })
    .join('');
  return `
    <rect x="548" y="5" width="126" height="70" rx="4" fill="#fff" stroke="[#a9b6c6|#7c8b9e]" stroke-width="2"/><rect x="555" y="11" width="112" height="25" rx="2" fill="#e8edf3"/><rect x="555" y="42" width="112" height="25" rx="2" fill="#e8edf3"/>
    ${breakers}
    <rect x="690" y="8" width="136" height="64" rx="7" fill="#22303f"/><rect x="694" y="12" width="128" height="56" rx="5" fill="#2f4053"/>
    ${sliders}
    <g transform="translate(862 38)"><circle r="26" fill="#fff" stroke="[#8896a8|#94a3b8]" stroke-width="3.5"/><path d="M-17 8a19 19 0 0 1 5-23" stroke="#2f9e44" stroke-width="5" fill="none"/><path d="M-9-17a19 19 0 0 1 18 0" stroke="#fbbf24" stroke-width="5" fill="none"/><path d="M12-15a19 19 0 0 1 5 23" stroke="#e03131" stroke-width="5" fill="none"/><path d="M0 2l-9-11" stroke="#1f2937" stroke-width="3" stroke-linecap="round"/><circle cy="2" r="3.5" fill="#1f2937"/><path d="M-6 14H6" stroke="#94a3b8" stroke-width="2.5" stroke-linecap="round"/></g>
    <rect x="906" y="4" width="42" height="72" rx="7" fill="#1c2733"/><rect x="909.5" y="9" width="35" height="62" rx="3.5" fill="[#dff5f1|#23484a]"/><path d="M922 6.5h10" stroke="#64748b" stroke-width="1.5" stroke-linecap="round"/>${on ? `<rect x="912" y="16" width="30" height="19" rx="3.5" fill="#fff"/><circle cx="918.5" cy="25.5" r="4" fill="#e03131"/><path d="M925 23h13M925 28h9" stroke="#64748b" stroke-width="2" stroke-linecap="round"/>` : ``}<rect x="912" y="39" width="30" height="13" rx="3.5" fill="#fff" opacity=".75"/><path d="M917 45.5h19" stroke="#94a3b8" stroke-width="2" stroke-linecap="round"/><rect x="918" y="60" width="18" height="6" rx="3" fill="#0d9488"/>
    ${on ? `<g transform="translate(982 36)"><g class="bell"><path d="M0-22a4 4 0 0 1 4 4q12 3 12 17v9l5 6h-42l5-6v-9q0-14 12-17a4 4 0 0 1 4-4Z" fill="#fbbf24"/><path d="M-9 4v-5q0-8 6-11" stroke="#fff3c4" stroke-width="3" fill="none" stroke-linecap="round"/><path d="M-6 16a6 6 0 0 0 12 0Z" fill="#b45309"/><path d="M-22-14q-5 8-2 17M22-14q5 8 2 17" stroke="#f59f00" stroke-width="2.8" fill="none" stroke-linecap="round"/></g></g>` : `<g transform="translate(982 36)"><path d="M0-22a4 4 0 0 1 4 4q12 3 12 17v9l5 6h-42l5-6v-9q0-14 12-17a4 4 0 0 1 4-4Z" fill="#a3b0bf"/><path d="M-6 16a6 6 0 0 0 12 0Z" fill="#64748b"/><path d="M-21-18L21 19" stroke="#e03131" stroke-width="3.5" stroke-linecap="round"/></g>`}
    ${mtpSGears}`;
};

const MTP_SCENES = { due: mtpSDue, warranties: mtpSWarranties, calendar: mtpSCalendar, history: mtpSHistory, settings: mtpSSettings };

// The object kept on a phone's normal header, in its own box.
const MTP_S_SOLO = {
  due: () => ['1034 42 66 38', MTP_S_TOOLBOX],
  warranties: ({ warranties }) => {
    // The one about to end first, else the first kept
    const slots = mtpSSlots(warranties);
    const s = slots.find((x) => x.status === 'soon') || slots.find((x) => x.status === 'ok') || slots[1];
    return ['0 0 60 60', mtpSDevice(s.type, 0, 0, 60) + (s.status ? mtpSShield(47, 12, MTP_S_TONE[s.status] || 'ok') : '')];
  },
  calendar: ({ tone, now, south }) => ['2 12 112 62', mtpSHouse(MTP_S_SEASONS[mtpSSeason(now, south)]) + mtpSBadge(96, 58, tone)],
  history: ({ history }) => ['-1 -4 106 63', mtpSBook(history.length)],
  settings: () => ['1014 4 86 72', mtpSGears],
};

/** The scene of a tab and the object that stands for it on a phone. `c`: tone, warranties, history, options, now, south, t, lang. */
export const mtpScene = (tab, night, c) => {
  const [box, solo] = MTP_S_SOLO[tab](c);
  return `<div class="stage"><svg class="scene" viewBox="540 0 570 80" preserveAspectRatio="xMaxYMax meet" aria-hidden="true">${mtpSTint(MTP_SCENES[tab](c), night)}</svg></div>
    <svg class="solo" viewBox="${box}" preserveAspectRatio="xMaxYMax meet" aria-hidden="true">${mtpSTint(solo, night)}</svg>`;
};

// Each tab's wall (top, bottom), skirting and floor (with its edge), by day then by night.
const MTP_S_WALLS = {
  due: [['#d3f7f0', '#effcf9', '#c3ece4', '#4cc9b8', '#2fae9d'], ['#0d2b2b', '#163d3c', '#1c4b48', '#2c6b66', '#3d8880']],
  warranties: [['#fdeccb', '#fff8ea', '#f7dfb3', '#dba765', '#bd8742'], ['#2e2516', '#403321', '#4a3a23', '#5e4527', '#7d5f38']],
  calendar: [['#bfe3ff', '#eaf6ff', '#d3ead3', '#79b56a', '#5c9a4e'], ['#101d3a', '#22365f', '#24463f', '#355c46', '#4a7a5e']],
  history: [['#e8e0fb', '#f8f5ff', '#dccff7', '#b79ae6', '#9474cf'], ['#231c3e', '#322a55', '#40366b', '#4d4180', '#6b5ca6']],
  settings: [['#dde4ee', '#f4f7fb', '#cfd8e4', '#9fb0c3', '#8093a9'], ['#19212d', '#273342', '#334051', '#465567', '#5d6f84']],
};
const mtpSWall = ([a, b, skirting, floor, edge]) => `--w1:${a}; --w2:${b}; --w3:${skirting}; --w4:${floor}; --w5:${edge};`;

export const MTP_SCENES_CSS = `
  ${Object.entries(MTP_S_WALLS).map(([tab, [day, night]]) => `.on-${tab} { ${mtpSWall(day)} } .night.on-${tab} { ${mtpSWall(night)} }`).join('\n  ')}
  .top { position: relative; height: 90px; overflow: hidden; background: linear-gradient(var(--w3), var(--w3)) 0 100% / 100% 28px no-repeat, linear-gradient(var(--w1), var(--w2)); }
  .ground { position: absolute; left: 0; right: 0; bottom: 0; height: 10px; box-sizing: border-box; background: var(--w4); border-top: 1.5px solid var(--w5); }
  /* The text's side of the wall, paler (darker at night) */
  .top::before { content: ""; position: absolute; left: 0; top: 0; bottom: 10px; width: 480px; background: linear-gradient(90deg, rgba(255,255,255,.6) 60%, rgba(255,255,255,0)); }
  .night .top::before { background: linear-gradient(90deg, rgba(18,26,40,.6) 60%, rgba(18,26,40,0)); }
  /* The scene at the right, left of the round button; in a narrow panel its left end fades out before the text */
  .stage { position: absolute; left: 520px; right: 82px; bottom: 10px; height: 80px; overflow: hidden; -webkit-mask-image: linear-gradient(90deg, transparent, #000 20px); mask-image: linear-gradient(90deg, transparent, #000 20px); }
  .scene { position: absolute; right: 0; bottom: 0; width: 570px; height: 80px; font-family: inherit; }
  .solo { display: none; position: absolute; right: calc(66px + var(--ph-r,0px)); bottom: 10px; width: 76px; height: 46px; opacity: .36; }
  @media (max-width: 700px) { .stage, .top::before { display: none; } .solo { display: block; } }
  /* Amber on the sand-coloured wall: deeper, to stay readable */
  .on-warranties.tone-warn:not(.night) :is(.ico, .pill) { background: color-mix(in srgb, var(--c) 45%, #fff); }
  .on-warranties.tone-warn:not(.night) :is(.ico, .pill, .round) { color: color-mix(in srgb, var(--c) 45%, #2b1a00); }
  .gear, .beam, .bell, .wrench { transform-box: fill-box; transform-origin: 50% 50%; }
  .gear { animation: mtp-spin 12s linear infinite; } .gear.back { animation-direction: reverse; animation-duration: 8s; }
  .wrench.busy { transform-origin: 10% 90%; animation: mtp-turn 1.5s ease-in-out infinite; }
  .beam { animation: mtp-beam 1.5s ease-in-out infinite; }
  .bell { transform-origin: 50% 0; animation: mtp-ring 4s ease-in-out infinite; }
  @keyframes mtp-spin { to { transform: rotate(360deg); } }
  @keyframes mtp-turn { 0%, 100% { transform: rotate(0); } 50% { transform: rotate(-14deg); } }
  @keyframes mtp-beam { 0%, 100% { transform: scale(1); } 50% { transform: scale(1.6); } }
  @keyframes mtp-ring { 0%, 20%, 100% { transform: rotate(0); } 4%, 12% { transform: rotate(9deg); } 8%, 16% { transform: rotate(-9deg); } }
  @media (prefers-reduced-motion: reduce) { .gear, .wrench.busy, .beam, .bell { animation: none; } }
`;
