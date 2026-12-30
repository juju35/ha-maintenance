// The header card that opens a tab: its icon and name, what it shows, its figures, then its filters or its timeline.
import { mtpEsc } from "./core.js";

/** The filter picked, or all when it is no longer offered (the last item it held is gone). */
export var mtpPicked = (filters, current) => (filters.includes(current) ? current : 'all');

/** The filters of a tab, as tabs under its name; none when there is nothing to choose. */
export var mtpFilters = (filters, current, label) =>
  filters.length > 1
    ? `<div class="fts">${filters.map((f) => `<button type="button" class="ft${f === current ? ' on' : ''}" aria-pressed="${f === current}" data-act="filter" data-filter="${f}">${mtpEsc(label(f))}</button>`).join('')}</div>`
    : '';

/** `tone`: ok, warn, bad or idle; `figures`: [number, label, tone] each; `below`: at full width under them. */
export var mtpBand = ({ icon, tone, title, help, figures, below = '' }) =>
  `<section class="card band" data-key="band"><div class="bhead k-${tone}"><span class="bico"><ha-icon icon="${icon}"></ha-icon></span>
      <span class="btxt"><span class="btitle">${mtpEsc(title)}</span><span class="bhelp">${mtpEsc(help)}</span></span>
      <span class="figs">${figures.map(([n, k, cls]) => `<span class="fig k-${cls || 'idle'}"><span class="n">${mtpEsc(n ?? 0)}</span><span class="k">${mtpEsc(k)}</span></span>`).join('')}</span></div>${below}</section>`;

/** A list in one card, its rows apart by a line. */
export var mtpList = (title, rows) => (rows.length ? `<section class="card rows" data-key="list-${mtpEsc(title)}"><h2>${mtpEsc(title)}</h2><div class="list">${rows.join('')}</div></section>` : '');

export var MTP_BAND_CSS = `
  .k-ok { --k: var(--ok); } .k-warn { --k: var(--warn); } .k-bad { --k: var(--bad); } .k-idle { --k: var(--idle); }
  .card.band, .card.rows { border-radius: 14px; }
  .band { gap: 12px; }
  /* A form brought into view stops under the folded top bar */
  .editor { scroll-margin: calc(var(--pf-h, 0px) + 12px) 0 12px; }
  .bhead { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; }
  .bico { flex: none; width: 40px; height: 40px; border-radius: 50%; display: grid; place-items: center; --mdc-icon-size: 22px;
          color: color-mix(in srgb, var(--k) 80%, var(--primary-text-color)); background: color-mix(in srgb, var(--k) 16%, transparent); }
  .btxt { flex: 1 1 240px; min-width: 0; display: flex; flex-direction: column; gap: 2px; }
  .btitle { font-size: 16px; font-weight: 700; } .bhelp { font-size: 13px; line-height: 18px; color: var(--secondary-text-color); }
  .figs { flex: none; display: grid; grid-auto-flow: column; grid-auto-columns: minmax(112px, 1fr); gap: 8px; }
  .fig { display: flex; flex-direction: column; padding: 6px 10px; border-radius: 10px; background: color-mix(in srgb, var(--k) 14%, transparent); }
  .fig.k-idle { background: color-mix(in srgb, var(--primary-text-color) 6%, transparent); }
  .fig .n { font-size: 20px; font-weight: 700; font-variant-numeric: tabular-nums; } .fig .k { font-size: 12px; color: var(--secondary-text-color); }
  .fig:not(.k-idle) .n, .fig:not(.k-idle) .k { color: color-mix(in srgb, var(--k) 45%, var(--primary-text-color)); }
  /* The filters stand on the edge of the card, the one picked underlined */
  .fts { display: flex; overflow-x: auto; scrollbar-width: none; margin-bottom: -14px; border-top: 1px solid var(--divider-color, rgba(127,127,127,.18)); }
  .ft { flex: none; font: inherit; font-size: 13px; font-weight: 500; padding: 11px 10px; cursor: pointer; white-space: nowrap; background: transparent;
        color: var(--secondary-text-color); border: 0; border-bottom: 2px solid transparent; }
  .ft:hover { color: var(--primary-text-color); } .ft.on { color: var(--primary-text-color); border-bottom-color: var(--accent); }
  .ft:focus-visible { outline: 2px solid var(--accent); outline-offset: -2px; }
  .card.rows { padding-bottom: 4px; } .rows > h2 { margin: 0; } .rows .list { gap: 0; }
  .rows .row { padding: 8px 0; border-radius: 0; background: none; box-shadow: none; border-top: 1px solid var(--divider-color, rgba(127,127,127,.18)); }
  .rows .r-bad .date { color: color-mix(in srgb, var(--bad) 80%, var(--primary-text-color)); }
  @media (max-width: 760px) { .btxt { flex-basis: calc(100% - 52px); } .figs { flex: 1 1 100%; grid-auto-flow: row; grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .figs:has(> :last-child:nth-child(3)) { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
  @media (max-width: 520px) { .rows .date { width: 76px; font-size: 12px; } }
`;
