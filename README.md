# ha-maintenance

<!-- ha-marketplace:exclude-start -->
[![Marketplace](https://img.shields.io/badge/Marketplace-Custom-41BDF5.svg)](https://www.home-assistant.io/integrations/marketplace/)
[![HACS Validation](https://github.com/juju35/ha-maintenance/actions/workflows/hacs.yml/badge.svg)](https://github.com/juju35/ha-maintenance/actions/workflows/hacs.yml)
[![Validate](https://github.com/juju35/ha-maintenance/actions/workflows/validate.yml/badge.svg)](https://github.com/juju35/ha-maintenance/actions/workflows/validate.yml)
[![Lint](https://github.com/juju35/ha-maintenance/actions/workflows/lint.yml/badge.svg)](https://github.com/juju35/ha-maintenance/actions/workflows/lint.yml)
[![Release](https://img.shields.io/github/v/release/juju35/ha-maintenance)](https://github.com/juju35/ha-maintenance/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/juju35/ha-maintenance/blob/main/LICENSE)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/julienstep9)
<!-- ha-marketplace:exclude-end -->

<p align="center">
  <img src="https://raw.githubusercontent.com/juju35/ha-maintenance/main/custom_components/maintenance/brand/icon.png" alt="Maintenance" width="120">
</p>

<p align="center">💛 <b>Free and open source.</b> Support my work with a coffee or a <a href="https://github.com/juju35/ha-maintenance">star on GitHub ⭐</a><br>
<a href="https://buymeacoffee.com/julienstep9"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="36"></a></p>

<p align="center">
  <a href="https://www.home-assistant.io/integrations/roborock/"><img src="https://raw.githubusercontent.com/juju35/ha-maintenance/main/images/roborock.svg" alt="Roborock" width="48"></a>&nbsp;&nbsp;
  <a href="https://www.home-assistant.io/integrations/xiaomi_miio/"><img src="https://raw.githubusercontent.com/juju35/ha-maintenance/main/images/xiaomi_miio.png" alt="Xiaomi Miio" width="48"></a>&nbsp;&nbsp;
  <a href="https://www.home-assistant.io/integrations/ecovacs/"><img src="https://raw.githubusercontent.com/juju35/ha-maintenance/main/images/ecovacs.png" alt="Ecovacs" width="48"></a>&nbsp;&nbsp;
  <a href="https://www.home-assistant.io/integrations/homekit_controller/"><img src="https://raw.githubusercontent.com/juju35/ha-maintenance/main/images/homekit.png" alt="HomeKit Device" width="48"></a>&nbsp;&nbsp;
  <a href="https://www.home-assistant.io/integrations/brother/"><img src="https://raw.githubusercontent.com/juju35/ha-maintenance/main/images/brother.svg" alt="Brother" height="24"></a>&nbsp;&nbsp;
  <a href="https://www.home-assistant.io/integrations/smartthings/"><img src="https://raw.githubusercontent.com/juju35/ha-maintenance/main/images/smartthings.png" alt="SmartThings" width="48"></a>&nbsp;&nbsp;
  <a href="https://github.com/mbillow/localthings"><img src="https://raw.githubusercontent.com/juju35/ha-maintenance/main/images/localthings.png" alt="LocalThings" width="48"></a>
</p>

<p align="center"><a href="https://juju35.github.io/homeassistant-projects/projects/ha-maintenance/manual/"><img src="https://img.shields.io/badge/%F0%9F%93%96%20User%20manual-start%20here-2E7D32?style=for-the-badge" alt="User manual — start here" height="36"></a></p>

<p align="center"><b>New to Maintenance?</b> The <a href="https://juju35.github.io/homeassistant-projects/projects/ha-maintenance/manual/">user manual</a> walks you through it: <a href="https://juju35.github.io/homeassistant-projects/projects/ha-maintenance/manual/getting-started/">getting started</a> · <a href="https://juju35.github.io/homeassistant-projects/projects/ha-maintenance/manual/consumables/">consumables</a> · <a href="https://juju35.github.io/homeassistant-projects/projects/ha-maintenance/manual/tasks/">tasks</a> · <a href="https://juju35.github.io/homeassistant-projects/projects/ha-maintenance/manual/reminders/">reminders</a> · <a href="https://juju35.github.io/homeassistant-projects/projects/ha-maintenance/manual/troubleshooting/">troubleshooting</a></p>

Home Assistant integration for the **household maintenance**: the consumables of your devices — vacuum brushes and filters, purifier filters, printer ink and toner — are **found by themselves** among their sensors, and your **recurring chores** (descaling, smoke detector tests, boiler service…) are added in a couple of clicks. Everything gets a due date, the most urgent first, with a daily reminder, a calendar, a history, a sidebar **panel** and a Lovelace **card**.

[![Open your Home Assistant instance and open a repository inside the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=juju35&repository=ha-maintenance&category=integration)

| Card | Something overdue |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-maintenance/main/screenshots/card-ok.png" alt="Maintenance card, all up to date" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-maintenance/main/screenshots/card-overdue.gif" alt="Maintenance card with an item overdue" width="400"> |

<img src="https://raw.githubusercontent.com/juju35/ha-maintenance/main/screenshots/panel-due.png" alt="Maintenance panel, due items" width="800">

## Features

- **Consumables found automatically** — any sensor whose name says what it is (filter, brush, mop, ink, toner, cartridge, drum…) and whose unit says how much is left (a percentage, or a time left in hours), plus the problem binary sensors of tanks and liquids (clean water empty, dirty water full, cleaning fluid…); found from the entity's translation key too, so it works whatever the language Home Assistant runs in; battery, signal and air-quality sensors are left out
- **Days left estimated** from one sample a day, so a filter at 12 % shows "≈ 18 days" at its current pace
- A manual task can be **done ahead of its date**: in the panel, its Done button stays while it is up to date
- **Done** presses the device's own **reset button** when it has one (Roborock, Xiaomi…), and keeps a line in the history
- **Manual tasks** every N days, weeks or months, in categories (home, safety, garden, vehicle…) — or **counted by a sensor** (every 15,000 km of the car's mileage, every 500 hours of a heat pump), with the days left estimated at your pace, or **due when a sensor reaches a level** (clean the solar panels at 3 % of soiling), with what it read before and after kept in the history
- **Repeat** after done (from the last time) or on a **steady rhythm** (done late, the next time keeps its date); a task never done is due right away; **done on a day gone by** when you forgot to press Done
- **Devices that say they want seeing to** found too: a binary sensor for maintenance, descaling or a filter to replace (cooker hood, coffee machine, purifier…), and the duration sensors of a consumable
- **Statuses** — overdue, soon (within 14 days or at 15 % by default) and up to date, most urgent first; a consumable whose sensor is unavailable stays listed, greyed out, last (never counted nor reminded)
- **Daily reminder** of what became overdue or soon, each item once, through any notify action or [Notify Hub](https://github.com/juju35/ha-notify-hub)
- **Calendar** entity with the due dates (and the next occurrences of the tasks) and the end of the warranties
- **Warranties** — the equipment you own, when each warranty ends (time left as a ring, an alert at the top and a line in the daily reminder 60 days before, adjustable), with its invoice, its manual and the after-sales contact one tap away; an invoice or a manual is a web address or a file (PDF, PNG, JPEG, 10 MB at most) kept in Home Assistant and its backups, opened by administrators only
- **Panel** (administrators) — Due (figures, filters, Done, the task editor with name, interval, category, last done and icon), Warranties, Calendar (overdue, the next 7 days, days 8 to 30), History (by month, with filters), Settings (thresholds, reminders, the consumables tracked); a red badge on the sidebar entry while something is overdue; an illustrated top bar with a scene per tab that follows your data (what is overdue, the warranties about to end, the season, the tasks done, the thresholds), which can be hidden (for everyone or for non-admins), the tabs stay
- **Card** — the items most urgent first with the Done button, under an animated illustrated header, light and dark
- **Sensors** — overdue, due soon, tracked; and for **each task** its own device with Due, Next due, Remaining (counted tasks) and a Done button
- **`maintenance_due` event** when an item becomes due soon or overdue (at midnight for a task due that day), for your automations
- 22 languages

## Supported integrations

Maintenance reads the consumable sensors that other integrations create. It recognises, among others:

- [Roborock](https://www.home-assistant.io/integrations/roborock/) — main brush, side brush, filter, sensors and dock strainer time left, with their reset buttons; dock clean water, dirty water and cleaning fluid
- [Xiaomi Miio](https://www.home-assistant.io/integrations/xiaomi_miio/) — vacuum consumables and purifier filter life
- [Ecovacs](https://www.home-assistant.io/integrations/ecovacs/) — brushes and filter lifespan
- [Home Connect](https://www.home-assistant.io/integrations/home_connect/) — dishwasher rinse aid, salt, machine care and filter cleaning, plus both washing machine i-Dos reservoirs
- [HomeKit Device](https://www.home-assistant.io/integrations/homekit_controller/) — purifier filter life level
- [Internet Printing Protocol (IPP)](https://www.home-assistant.io/integrations/ipp/) — ink and toner levels
- [Brother Printer](https://www.home-assistant.io/integrations/brother/) — toner and drum remaining
- [Philips Sonicare BLE](https://github.com/mtheli/philips_sonicare_ble) — brush head wear (read as what is left)
- [Philips Shaver](https://github.com/mtheli/philips_shaver) — shaver head remaining
- [SmartThings](https://www.home-assistant.io/integrations/smartthings/) — Samsung water and hood filter usage (read as what is left), with their reset buttons
- [LocalThings](https://github.com/mbillow/localthings) — Samsung filter usage: water, air, hood, HEPA, deodorizing (read as what is left), with their reset buttons

Any other integration whose sensors follow the same naming works too; a sensor can be left out in the panel's settings.

### SmartTub reminders

Maintenance automatically tracks SmartTub binary sensors with the `reminder` translation key. The `days` attribute sets a local due date even while the state is off. One day on 16 December means 17 December. Zero is due today. The existing **Soon** threshold applies (14 days by default).

The date stays fixed across restarts and repeated readings until the count changes. A new cycle updates the same item without logging a service or resetting the spa. An unavailable sensor or a missing or invalid count shows as unavailable. The panel data distinguishes these cases with `reading_error`.

Marking a SmartTub reminder done asks first, in the panel and the card: **Done here only**, or **Done, and reset SmartTub** (when SmartTub's `smarttub.reset_reminder` action is there), with the days until the next reminder, 30 to 365, prefilled with the count it last started a cycle from (until one is seen: 365 for a CLEARRAY bulb, 180 for a water refresh, the others left to type). The second one calls `smarttub.reset_reminder` and waits up to 30 s for the spa to report that count: *Done — SmartTub reset to 180 days*, or, if the spa has not reported it yet, *Sent to SmartTub, not confirmed yet*. A reset SmartTub refuses records nothing. With **Done here only**, it is recorded but the reminder stays due (and is not reminded again) until it is confirmed in the SmartTub app. The history tells which of these happened, with the days asked for. One request at a time goes to SmartTub for each reminder: another one, from the card, the panel or an action, is refused until the first has its answer. After a reset that was never confirmed, the box says so and **Done here only** becomes its main button. If the spa starts a new cycle later, the history adds it to that line (*new cycle seen on 27 Dec*), which keeps saying it was not confirmed in time. The same box can **Snooze** the reminder instead (10 to 120 days, through `smarttub.snooze_reminder`, confirmed the same way): due again then, nothing recorded as done. Called from an automation, `maintenance.done` with `days` and `maintenance.snooze` wait for that confirmation (30 s at most) before the next step. The main button is the one that resets SmartTub; **SmartTub: main button** in the panel's Settings makes it **Done here only**, in the panel and the card. Both buttons stay.

### Home Connect event sensors

Enable the relevant sensors in Home Assistant if they are disabled. Maintenance checks the integration and translation key, so translated names and renamed entities work. The Settings list lets you exclude each sensor individually.

- A `present` low rinse aid, low salt or low i-Dos level is **Soon**. The two i-Dos reservoirs are tracked separately.
- Missing rinse aid or salt is **Overdue**. The most urgent reading wins per appliance and supply, with a blocked program ahead of missing salt.
- Machine care and filter cleaning are **Overdue**. A combined reminder covers both jobs in a single row.
- A `confirmed` alert keeps its status without another reminder. An unavailable sensor does not mark the job done. After a restart or disconnection, the first `off` for an outstanding alert is treated as unavailable until a further report. The hourly scan picks up repeated reports. Clearing a synchronized alert never logs a refill.

## Prerequisites

- Home Assistant 2024.12 or later

<!-- ha-marketplace:exclude-start -->
## Installation

### Via the Marketplace (recommended)

Click the button below to add the repository directly:

[![Add to the Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=juju35&repository=ha-maintenance&category=integration)

Then click **Install** and restart Home Assistant.

Or manually:

1. Open **Settings → Marketplace → Add from link** (top right; this needs a GitHub account connected)
2. Add `https://github.com/juju35/ha-maintenance` — Type: **Integration**
3. Open **Maintenance** and click **Install**
4. Restart Home Assistant

The card is **part of the integration**: at startup it is added to the dashboard resources (`/maintenance_static/maintenance-card.js`, module). After an install or an update, restart Home Assistant and refresh the browser (clear the companion app cache if needed).

If your dashboards are in YAML mode, the card is loaded on every page without going through the resources.

### Manual

Copy `custom_components/maintenance/` to `/config/custom_components/maintenance/`, then restart Home Assistant.
<!-- ha-marketplace:exclude-end -->

## Configuration

### Integration

**Settings → Devices & services → Add integration → Maintenance**. One instance, nothing to fill in. The **Maintenance** panel appears in the sidebar (administrators); the thresholds, the reminder and **Hide the top bar** (`hide_header`: no / for everyone / for non-admins) can also be changed from the integration's **Configure** button or the panel's Settings tab.

### Actions

```yaml
action: maintenance.add_task
data:
  name: Descale the water heater
  every: 12
  unit: months          # days, weeks, months, usage or level
  repeat: after_done    # optional: after_done (default) or every (steady rhythm)
  last_done: "2026-05-01"   # optional: today when left out
  category: home        # optional
  icon: mdi:water-boiler    # optional
```

A task counted by a sensor that counts up: `unit: usage`, `source` the sensor, `every` in its unit (up to 1,000,000).

```yaml
action: maintenance.add_task
data:
  name: Oil change
  every: 15000
  unit: usage
  source: sensor.car_mileage
  category: vehicle
```

A task due when a sensor reaches a level: `unit: level`, `source` the sensor, `every` the level (from -1,000,000 to 1,000,000), `direction` which side of it: `above` (at or above, the default) or `below` (at or below).

```yaml
action: maintenance.add_task
data:
  name: Clean the solar panels
  every: 3
  unit: level
  source: sensor.energy_hub_soiling_loss
```

| Action | What it does |
|---|---|
| `maintenance.done` | Marks an item done (`item`: a consumable's sensor or `task:…`; optional `date`: a day gone by, the task counts from it; optional `days`: a SmartTub reminder, also reset in SmartTub to 30–365 days); returns the time, and for a SmartTub reminder `reset` (`confirmed`, `unconfirmed` or `app`) |
| `maintenance.add_task` | Adds a manual task; returns its `item` id (administrators and automations) |
| `maintenance.remove_task` | Removes a manual task (administrators and automations) |
| `maintenance.snooze` | Snoozes a SmartTub reminder in SmartTub (`item`, `days`: 10–120), not done; returns `confirmed` (the spa reported the new count in time) |

When the device's own reset button fails, nothing is recorded and the action fails with its error. Each Done also fires a `maintenance_done` event. An item that becomes due soon or overdue fires `maintenance_due` (`item`, `name`, `kind`, `status`, `previous`, `due`): soon once and overdue once until it is done (or replaced), including what became due while Home Assistant was restarting. The daily reminder skips an alert the device keeps on after Done (a status binary sensor, a Home Connect alert, a SmartTub reminder still to confirm in its app) until the device clears it.

### Entities

One device, **Maintenance**, with (named in Home Assistant's language):

| Entity | What it shows |
|---|---|
| Overdue (sensor) | Items overdue (its attributes carry the card's data) |
| Due soon (sensor) | Items due soon |
| Tracked (sensor) | Items tracked |
| Warranties ending soon (sensor) | Warranties within their reminder of the end; its `warranties` attribute lists each one's `name`, `end`, `days_left` and `status` |
| Due dates (calendar) | Due dates of the tasks and the consumables |

And one device per manual task, named after it:

| Entity | What it shows |
|---|---|
| Due (binary sensor) | On while the task is overdue (never done included) |
| Next due (sensor, date) | The day it is due; a counted task: the day it should be at the current pace; a task due at a level: today once it is reached |
| Remaining (sensor) | Counted tasks: what is left to count, in the counter's unit (below 0 once overdue; refreshed at most once a minute, a due crossed at once) |
| Done (button) | Marks it done today |

### Card

```yaml
type: custom:maintenance-card
```

The round button at the top right of the header opens the panel, on **Due** (administrators, like the panel).

Every option is in the visual editor (the illustration theme included).

| Option | Default | Description |
|---|---|---|
| `title` | `Maintenance` | Header title |
| `rows` | `5` | Items shown (1–10) |
| `illustration_theme` | `auto` | Header illustration: `auto` (follows the theme), `day` or `night` |
| `animations` | `true` | The animations and the transitions: `false` stops everything that moves in this card, as the reduced motion setting of the system does for all of them |
| `entity` | found | The integration's *Overdue* sensor (found by itself) |
| `language` | Home Assistant's | Force another language |

## Screenshots

### Card

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-maintenance/main/screenshots/card.png" alt="Card" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-maintenance/main/screenshots/card-dark.png" alt="Card, dark" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-maintenance/main/screenshots/card-ok.png" alt="Card, all up to date" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-maintenance/main/screenshots/card-ok-dark.png" alt="Card, all up to date, dark" width="400"> |

### Panel

| Tab | Light | Dark |
|---|---|---|
| Due | <img src="https://raw.githubusercontent.com/juju35/ha-maintenance/main/screenshots/panel-due.png" alt="Due" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-maintenance/main/screenshots/panel-due-dark.png" alt="Due, dark" width="400"> |
| Warranties | <img src="https://raw.githubusercontent.com/juju35/ha-maintenance/main/screenshots/panel-warranties.png" alt="Warranties" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-maintenance/main/screenshots/panel-warranties-dark.png" alt="Warranties, dark" width="400"> |
| A warranty | <img src="https://raw.githubusercontent.com/juju35/ha-maintenance/main/screenshots/panel-warranty-form.png" alt="A warranty" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-maintenance/main/screenshots/panel-warranty-form-dark.png" alt="A warranty, dark" width="400"> |
| Calendar | <img src="https://raw.githubusercontent.com/juju35/ha-maintenance/main/screenshots/panel-calendar.png" alt="Calendar" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-maintenance/main/screenshots/panel-calendar-dark.png" alt="Calendar, dark" width="400"> |
| History | <img src="https://raw.githubusercontent.com/juju35/ha-maintenance/main/screenshots/panel-history.png" alt="History" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-maintenance/main/screenshots/panel-history-dark.png" alt="History, dark" width="400"> |
| Settings | <img src="https://raw.githubusercontent.com/juju35/ha-maintenance/main/screenshots/panel-settings.png" alt="Settings" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-maintenance/main/screenshots/panel-settings-dark.png" alt="Settings, dark" width="400"> |
| On a phone | <img src="https://raw.githubusercontent.com/juju35/ha-maintenance/main/screenshots/phone.png" alt="On a phone" width="260"> | <img src="https://raw.githubusercontent.com/juju35/ha-maintenance/main/screenshots/phone-dark.png" alt="On a phone, dark" width="260"> |
| On a phone, tall header | <img src="https://raw.githubusercontent.com/juju35/ha-maintenance/main/screenshots/phone-tall.png" alt="On a phone, tall header" width="260"> | <img src="https://raw.githubusercontent.com/juju35/ha-maintenance/main/screenshots/phone-tall-dark.png" alt="On a phone, tall header, dark" width="260"> |

## How it works

1. Every hour (and at startup), the sensors are scanned for consumables; each one is sampled once a day.
2. A consumable is **overdue** when empty, **soon** at or below the percentage threshold or when its estimated days left fall within the days threshold.
3. A task is due its interval after the last time it was done (on a steady rhythm: one interval after the round it was done for, missed rounds skipped): **overdue** past that date, **soon** within the days threshold. A counted task is due once its counter has counted the interval since it was done: **soon** at or below the percentage threshold of the interval left, or when its estimated days left (from one reading a day) fall within the days threshold. A counter that changes unit is converted to the one it had first. A task due at a level is **overdue** while its sensor is at the level or past it, and **soon** when it is closer to it than the percentage threshold (15 % of the level); it has no date of its own. Once done, it is not due again for 14 days unless the sensor went back to normal in between, and the history keeps what the sensor read then and 7 days later.
4. At the reminder time, what became overdue or soon since the last reminder is sent once.

## Development

```bash
pip install -r requirements_test.txt && pytest
npm install --no-save --no-package-lock acorn@8.19.0
node scripts/build-frontend.mjs           # assembles the panel and the card from src/ into frontend/
node scripts/split-frontend.mjs --check   # the translation split the release makes
pip install playwright pillow && playwright install chromium
python scripts/screenshots.py    # renders the stills and the GIF (needs ffmpeg) into screenshots/
python scripts/layout_check.py   # the card and the panel patch their DOM in place: no rebuild, no height jump
```

The panel and the card are written as ES modules in `src/maintenance-panel/` and `src/maintenance-card/` (entry `index.js`, translations one file per language in `i18n/`); `scripts/build-frontend.mjs` assembles each into the single classic script served from `frontend/`, which is not committed. The badge stays written by hand in `frontend/`.

### Releasing

1. Bump the version, together, in `custom_components/maintenance/manifest.json`, `const.py` (`VERSION`), and the `MAINTENANCE_PANEL_VERSION` / `MAINTENANCE_CARD_VERSION` constants of the panel and the card (`src/maintenance-panel/header.js`, `src/maintenance-card/header.js`; the **Version consistency** check compares them)
2. Add a `## <version>` section at the top of [CHANGELOG.md](https://github.com/juju35/ha-maintenance/blob/main/CHANGELOG.md)
3. Merge to `main`, then run the **Release** workflow by hand (`gh workflow run release.yml`): it creates the tag and the GitHub release with the changelog section as notes

## Translations

The integration, the panel and the card follow the language of Home Assistant (the card's `language` option can force another one). In the release, the card file keeps English only; each other language is a small file next to it, loaded when needed. Currently supported:

| Language | Code |
|---|---|
| English | `en` |
| Français | `fr` |
| Deutsch | `de` |
| Español | `es` |
| Српски | `sr` |
| Srpski (latinica) | `sr-Latn` |
| Italiano | `it` |
| Nederlands | `nl` |
| Português (Portugal) | `pt` |
| Polski | `pl` |
| Română | `ro` |
| Dansk | `da` |
| Svenska | `sv` |
| Български | `bg` |
| Русский | `ru` |
| Українська | `uk` |
| Magyar | `hu` |
| Slovenčina | `sk` |
| Čeština | `cs` |
| Slovenščina | `sl` |
| Latviešu | `lv` |
| Ελληνικά | `el` |

Brazilian Portuguese (`pt-BR`): pt-BR uses the European Portuguese texts.

Contributions for additional languages are welcome!

## License

[MIT](https://github.com/juju35/ha-maintenance/blob/main/LICENSE)

## Support

If you find this project useful, you can support its development:

<a href="https://buymeacoffee.com/julienstep9"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="50"></a>
