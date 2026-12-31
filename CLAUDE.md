# Repository guide for agents

## Commits
- Write every commit message in **English**, following **Conventional Commits**:
  `type(scope): subject` — types: `feat`, `fix`, `chore`, `docs`, `style`, `refactor`,
  `perf`, `test`, `build`, `ci`, `revert`. Subject in imperative mood, lower case,
  no trailing period, ≤ 72 chars.
- Author identity must be **juju35** (`juju35 <julienstephan29@gmail.com>`), never an assistant identity.
- Messages are checked by **commitlint** (Conventional Commits) via the pre-commit
  `commit-msg` hook; run `pre-commit install` once so the hook is active locally.
- **External contributions**: add the contributor as a commit **co-author** (their GitHub
  noreply address) **only** when they supplied a patch/PR or a translation — never for a
  mere idea or feature issue.
- Keep history clean and linear: small, focused commits, one logical change each.
- `main` is protected by a ruleset: **squash-merge only**, the commit message is the PR
  **title + description** (not the commit list, so the screenshots bot's commits never
  reach `main`); tags follow a `v*` ruleset.

## Before opening a PR — run the checks locally
CI mirrors these; running them first avoids round-trips:
```sh
pre-commit run -a
vulture custom_components .vulture_whitelist.py --min-confidence 60
npx --yes jscpd@5.4.2 .
pytest
npm install --no-save --no-package-lock acorn@8.19.0 && node scripts/build-frontend.mjs && node scripts/split-frontend.mjs --check
node --test test/*.test.mjs
```

## Releasing — how it works here
**No merge publishes a release**, a `feat` or a `fix` included: a release is started by hand only, with the Release
workflow (`gh workflow run release.yml`), when the maintainer asks for it. It publishes the version of `main` if it
has no tag yet. The notes
gather the CHANGELOG sections of every version since the previous tag.
`release-notes.sh` opens them with a call for support (Buy Me a Coffee, a star): never write these in the CHANGELOG.
**Never create a tag by hand.**

The `Version consistency` check (validate.yml) requires the **same version in every place**,
or the release fails.

## Bumping the version
This is an **INTEGRATION** repo. A bump is complete only when **every** file below
carries the new version, updated together in one commit:
1. `CHANGELOG.md` → add a "## X.Y.Z - YYYY-MM-DD" section at the top (`### Features` | `Fixes` | `Performance` | `Maintenance`).
2. `custom_components/maintenance/manifest.json` → `"version": "X.Y.Z"`.
3. `custom_components/maintenance/const.py` → `VERSION: Final = "X.Y.Z"`.
4. `src/maintenance-panel/header.js` → `MAINTENANCE_PANEL_VERSION` and
   `src/maintenance-card/header.js` → `MAINTENANCE_CARD_VERSION`.
- Bump rule: `fix` → patch, `feat` → minor, breaking change → major.
- **Bump only when what users install changes** (shipped code, translations, assets of the
  release). CI, workflows, tests, screenshots, README, lint config, CLAUDE.md: no bump, no
  CHANGELOG entry, no version in the title (e.g. `ci: …`, `docs: …`, `test: …`, `chore: …`).
- A change that waits for the next version goes under `## Unreleased` at the top of the changelog, without a
  bump; the next bump turns that heading into its own `## X.Y.Z - YYYY-MM-DD` section.
- A bumping PR/commit title carries the version in parentheses, e.g. `feat: new option (X.Y.Z)`.

## README layout
- Header order: H1, then the badge row, then the repo's **own logo** centered under the badges —
  `<p align="center"><img src=".../custom_components/maintenance/brand/icon.png" width="120"></p>`.
- Keep the call for support under the logo (the Buy Me a Coffee button and a star, short): the Marketplace hides the badge row.
- **Brand logos**: right after the own logo, a centered `<p align="center">` row of the
  vendor logo(s) this integration targets
  (`images/*.png|svg`), each linking to the brand site where relevant.
- Keep image `width`/`height` bounded so it doesn't render oversized (HACS/Marketplace).
- The README is consumed by the **homeassistant-projects** showcase site at build — keep its
  structure intact. Keep the **Marketplace** install section (badge/button, "Settings →
  Marketplace → Add from link", `/local/community/` resources) and the **Buy Me a Coffee**
  link; the public description must not mention the author's city.

## User guide (`docs/`) — keep it up to date in the same PR
`docs/content/*.md` is the user guide, read on the showcase site at https://juju35.github.io/homeassistant-projects/projects/ha-maintenance/manual/, linked from the
top of the README. The README is the full reference; the guide is the short path for a new user.
- **Every PR that changes what a user sees or does updates the guide too**, in the same PR: a consumable detection rule,
  default, threshold, action, field, panel tab or setting, card option, sensor or install step. Check each page:
  getting started, consumables, tasks, reminders and calendar, panel, card, words used, troubleshooting. A change with nothing to say there (internal refactor, CI) leaves it alone.
- Same facts as the README and the code: defaults from `const.py` (`DEFAULT_*`), labels from
  `src/maintenance-panel/i18n/en.js`, never invented.
- Built with Astro (`cd docs && npm ci && npm run build`, into `docs/dist/`, not committed), with the layout shared by
  every ha-* user guide (`docs/src/`, shared: change only `docs/guide.config.mjs` and `docs/content/` here; see
  `docs/README.md` for the front matter and the Markdown it understands).
- Each page opens with `> [!SUMMARY]` (in short), each feature gets a `> [!EXAMPLE]`; callouts `> [!TIP]` /
  `> [!NOTE]` / `> [!WARNING]`; captures `![alt](shot:<name>|<width>)` (the `-dark` twin switched with the theme),
  only captures the README already shows. English only, short steps, no option reference tables beyond the essentials
  (link to the README instead). Glossary then troubleshooting stay last.
- A guide-only change is `docs:`, no bump. **Deployment is automatic**: `pages.yml` deploys at each merge on `main`
  that touches `docs/`, and the `guide` job of `release.yml` calls it after each published release
  (Settings → Pages → Source: GitHub Actions).

## Supported integrations
This builds on other Home Assistant integrations (it reads their consumable sensors), so keep the `## Supported integrations` section (title verbatim) listing the HA integrations it works on top of, with a link to each.

## Source layout
- The panel and the card are ES modules in `src/maintenance-panel/` and `src/maintenance-card/` (entry `index.js`),
  assembled at build by `scripts/build-frontend.mjs` (`scripts/bundle.mjs`) into `custom_components/maintenance/frontend/<stem>.js`,
  which is **not committed** (run the build before the screenshots, the layout check or the translation split).
- Modules share one scope once assembled: keep top-level names unique across modules; a new module must be listed in its `index.js`.
- Translations: one file per language in `src/<stem>/i18n/<lang>.js`, rebuilt into a single table literal at build.
- `maintenance-badge.js` (small) stays written by hand in `frontend/`.
- The release adds a `.gz` next to each JavaScript file: Home Assistant serves it in the file's place. Replacing a file of an
  installed release by hand means removing its `.gz` too.
- The release minifies the frontend with `scripts/minify.mjs` (esbuild) before the zip; sources, tests and screenshots keep the readable files.
- **Only English is in the panel once released**, each other language is its own file (`scripts/split-frontend.mjs`). The panel is defined at once, never after its language file (Home Assistant would lose its values), and draws itself again in `languageLoaded()`: a text kept from an earlier drawing must be made again there.

## Translations
- English is the source. Keep every language in sync when a user-facing string changes.
- Languages to keep in sync: en, fr, de, es, it, nl, pt, pl, sr, sr-Latn, ro, da, sv, bg, ru, uk, hu, sk, cs, sl, lv, el (no Irish or Maltese).
- Integration strings: `custom_components/maintenance/translations/*.json` (all languages).
- Card UI strings are split per language by `scripts/i18n-split.mjs`; the non-English outputs are generated — **do not hand-edit them**; a CI check fails if the split is stale.

## Screenshots — do not edit or commit them by hand
The Screenshots workflow regenerates them on the PR branch and commits them as the
`juju35-screenshots[bot]` GitHub App, so the PR checks re-run on that commit by themselves.
Comparison is exact. They are English, with light/dark twins, neutral/mock data, and never
real family names. **One GIF per distinct animation/state/variant** (not one per repo).
No capture that serves no purpose: every file in `screenshots/` is shown in the README, and the README shows only captures the scripts render — `scripts/check_screenshots.py` (pre-commit hook `screenshots-used`, run in CI) fails otherwise. A capture no longer shown is removed from the screenshot list and deleted; a new one is added to the README with its twin. Tests on `screenshots/` flag only orphan files, never a capture just listed and not rendered yet (the workflow commits it after the first push).

## Cards — UX & rendering
- Check rendering under **WebKit/Safari** (a `subgrid`-at-`:hover` bug has bitten before).
- New card or visual rework: **propose design options to choose from** before implementing.
- Visual editor: a mini-card's editor also exposes the **full-card options its expanded view
  uses** (README marks them "both"); complex options (lists/objects) stay **YAML-only**,
  flagged in the README.

## Conventions
- Prefer YAML over UI configuration; keep configurations minimal; test iteratively.
- Keep `ha-*` repos **independent**: no shared/factored code across repos — duplication is fine.
- English-only README and screenshots; mock/neutral data in any published screenshot.
- Call it the **Marketplace** (Home Assistant 2026.11), not HACS, in docs, issue comments
  and user replies.
- Reply to GitHub issues in the **language of the issue / reporter**, not French by default.
