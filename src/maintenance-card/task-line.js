// A manual task's line under its name, shared by the card and the panel (both bundles list this module).
var mtlFill = (text, values) => String(text ?? '').replace(/\{(\w+)\}/g, (m, k) => (values[k] == null ? m : values[k]));
// A number as the language writes it (15 000 km), at most one decimal.
export var mtNum = (n) => Number(n).toLocaleString(undefined, { maximumFractionDigits: 1 });
// A task's line: never done, or when it is due (a counted task: what is left to count) and how often.
export var mtTaskDetail = (item, t, when) => {
  var u = item.counter_unit || '';
  var counted = item.unit === 'usage';
  var every = counted ? mtlFill(t.every_n, { n: mtNum(item.every), u }).trim() : mtlFill(t[`every_${item.unit}`] || t.every_days, { n: item.every });
  if (item.never) return [t.never_done, every].join(' · ');
  var left = '';
  if (counted && item.remaining != null) left = mtlFill(item.remaining < 0 ? t.over_n : t.left_n, { n: mtNum(Math.abs(item.remaining)), u }).replace(/\s+/g, ' ').trim();
  var pace = counted && item.remaining > 0 && item.days_left != null ? mtlFill(t.left_days, { n: item.days_left }) : '';
  return (counted ? [left, pace, every] : [when, every]).filter(Boolean).join(' · ');
};
