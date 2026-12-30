// The ha-* charter on the card and the panel: no filled button — an outline on a see-through face, the active filter
// and the main action with an accent outline, the dangerous one in red; tiles with a 10 px radius.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

const src = (path) => readFileSync(new URL(`../src/${path}`, import.meta.url), "utf8").replace(/\/\*[\s\S]*?\*\//g, "");
const rule = (css, sel) => css.match(new RegExp(`(?:^|[}\\s])${sel.replace(/[.()[\]]/g, "\\$&")} \\{([^}]*)\\}`))?.[1] ?? "";
const OUTLINE = /border: 1px solid color-mix\(in srgb, var\(--primary-text-color, #212121\) 18%, transparent\)/;

for (const [name, path, buttons] of [
  ["card", "maintenance-card/card.js", [".btn"]],
  ["panel", "maintenance-panel/panel.js", [".btn"]],
]) {
  test(`charter: no filled button in the ${name}`, () => {
    const css = src(path);
    // The card's chip is an info chip (tinted), not a button.
    const re = new RegExp(`([^{}]*(?:${buttons.map((b) => b.replace(".", "\\.")).join("|")})\\b[^{}]*)\\{([^}]*)\\}`, "g");
    for (const [, sel, body] of css.matchAll(re)) {
      if (/:hover|\.night/.test(sel)) continue;
      const bg = body.match(/background(?:-color)?:\s*([^;]+)/);
      if (bg) assert.equal(bg[1].trim(), "transparent", `${sel.trim()} is filled: ${bg[1]}`);
    }
    for (const sel of buttons) {
      assert.match(rule(css, sel), OUTLINE, sel);
      assert.match(rule(css, sel), /border-radius: 18px;/, sel);
      assert.match(rule(css, sel), /font-size: 13px; font-weight: 500;/, sel);
    }
  });
}

test("charter: the main action, the filter picked and the dangerous action are outlined or underlined, not filled", () => {
  const css = src("maintenance-panel/panel.js");
  assert.match(rule(css, ".btn.primary"), /border-color: color-mix\(in srgb, var\(--accent\) 60%, transparent\)/);
  // The filters read as tabs: the one picked is underlined
  assert.match(rule(src("maintenance-panel/band.js"), ".ft"), /background: transparent;/);
  assert.match(rule(src("maintenance-panel/band.js"), ".ft.on"), /border-bottom-color: var\(--accent\)/);
  assert.match(rule(css, ".btn.danger"), /border-color: color-mix\(in srgb, var\(--bad\) 60%, transparent\)/);
  assert.match(rule(src("maintenance-card/card.js"), ".row"), /border-radius: 10px;/);
});
