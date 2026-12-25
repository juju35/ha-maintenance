// A manual task's line under its name, shared by the card and the panel (both bundles list this module).
var mtlFill = (text, values) => String(text ?? '').replace(/\{(\w+)\}/g, (m, k) => (values[k] == null ? m : values[k]));
// A number as Home Assistant's language writes it (15 000 km in French, 15,000 km in English), at most one decimal.
export var mtNum = (n, lang) => {
  try {
    return Number(n).toLocaleString(lang || undefined, { maximumFractionDigits: 1 });
  } catch (err) {
    return Number(n).toLocaleString(undefined, { maximumFractionDigits: 1 });
  }
};
// A task's line: what its sensor reads and the level it waits for, never done, or when it is due (a counted task: what is left to count) and how often.
export var mtTaskDetail = (item, t, when, lang) => {
  var u = item.counter_unit || '';
  if (item.unit === 'level') {
    var amount = (n) => `${mtNum(n, lang)} ${u}`.trim();
    return [item.reading != null ? amount(item.reading) : '', `${item.direction === 'below' ? '≤' : '≥'} ${amount(item.every)}`].filter(Boolean).join(' · ');
  }
  var counted = item.unit === 'usage';
  var every = counted ? mtlFill(t.every_n, { n: mtNum(item.every, lang), u }).trim() : mtlFill(t[`every_${item.unit}`] || t.every_days, { n: item.every });
  if (item.never) return [t.never_done, every].join(' · ');
  var left = '';
  if (counted && item.remaining != null) left = mtlFill(item.remaining < 0 ? t.over_n : t.left_n, { n: mtNum(Math.abs(item.remaining), lang), u }).replace(/\s+/g, ' ').trim();
  var pace = counted && item.remaining > 0 && item.days_left != null ? mtlFill(t.left_days, { n: item.days_left }) : '';
  return (counted ? [left, pace, every] : [when, every]).filter(Boolean).join(' · ');
};

// A device countdown gives a local calendar date, independent of the browser's time zone.
export var mtReminderDetail = (item, when, lang) => {
  if (!item.due) return when;
  try {
    var date = new Date(item.due + 'T12:00:00');
    return [when, date.toLocaleDateString(lang || undefined, { day: 'numeric', month: 'short' })].filter(Boolean).join(' · ');
  } catch (_err) {
    return when;
  }
};
