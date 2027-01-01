# Changelog

## 1.14.0 - 2027-01-01

### Features
- **SmartTub: main button**, in the panel's Settings: *Done here only* can be the main button every time, in the panel and the card. Both buttons stay, and nothing changes without it (#71).

## 1.13.0 - 2027-01-01

### Features
- **`animations: false`**: stops everything that moves in one card, its animations and its transitions, and keeps its states and its buttons. In YAML and in the visual editor, for the card. Nothing changes without it, and the reduced motion setting of the system still stops them everywhere.

### Fixes
- **Integration icon**: it comes in the two sizes Home Assistant expects, 256 px and 512 px for the high-density screens.

## 1.12.0 - 2027-01-01

### Features
- **SmartTub**: **Done** offers two buttons, *Done here only* and *Done, and reset SmartTub*, in place of a box to untick, on the card and in the panel (#71)
- **Up to date** folds under its title, with its count: at first on a phone, where what is to do comes first, then as you left it in this browser (#72)
- **Calendar**: three periods that no longer overlap, overdue, next 7 days and days 8 to 30, in the figures and in the list (#72)
- **No reading** since when, and how much was left then, in place of *Unavailable*: a silent sensor is not a worn-out part (#72)
- Long names are written whole, on several lines; on a phone, the buttons are 44 px high and **Edit** is a pencil (#72)

## 1.11.1 - 2026-12-30

### Performance
- The JavaScript files of the release are minified: they are about a quarter smaller, so dashboards download and read them faster.
- **Lighter panel**: it loads only the language shown, instead of carrying the 22 of them: about half less to download. On a slow connection, its first opening may show English for an instant.

## 1.11.0 - 2026-12-30

### Features
- **Due, Warranties, Calendar and History** open with one header: their figures, then their filters or the line of the next 30 days, in place of large tiles, loose filters and separate cards. What is to do shows higher on the page
- **History**: filters (consumables, tasks) and the lines grouped by month
- The lists are one card each, a line between their rows

### Fixes
- **Calendar**: a task overdue shows the day it was due, no longer today's date
- **Calendar**: the figure of the next 7 days says so (it had the name of the list below, which covers 30), and the figures count what the list shows
- **Edit** and **Done** (SmartTub) far down the page bring their form into view, and the page goes back to the line once it is closed
- **Warranties** and **Due**: the page no longer stays empty when the last item of the filter picked is gone
- Another tab opens at its top, no longer where the one before was scrolled to
- A line that goes away leaves the others in place: they keep the keyboard focus, and the filters their scroll

### Performance
- **History** draws about ten times faster: the date formats are made once
- With its sensor disabled, the panel no longer goes through every entity at each update of Home Assistant

## 1.10.2 - 2026-12-30

### Fixes
- Samsung filters (SmartThings and LocalThings): *Filter usage* is 0 % on a new filter and 100 % when it is to replace. It is now read as what is left, so a new filter is up to date and no longer overdue, and **Done** presses the reset button of that very filter (#63).
- LocalThings: the hours a filter has run are no longer taken for a time left.

## 1.10.1 - 2026-12-29

### Performance
- The panel opens faster the first time after an update, away from home above all: Home Assistant now sends the files of the integration compressed, 80 KB instead of 280 KB

## 1.10.0 - 2026-12-29

### Features
- **Done** on the manual tasks that are up to date, in the panel: a task done ahead of its date goes into the history, and its next date is counted as usual (#59).

## 1.9.0 - 2026-12-26

### Features
- SmartTub reminders: after a reset that was never confirmed, the box of **Done** says when it was sent and for how many days, and its reset is no longer ticked: sending another one takes a tick (#41).
- History: an unconfirmed reset shows the days asked for, and the new cycle when the spa reports one later, without changing what the line said (#41).

### Fixes
- SmartTub reminders: one request at a time for each. Two sent together, from the card and the panel, were both said confirmed by a single answer of the spa (#41).

## 1.8.0 - 2026-12-25

### Features
- Tasks due **when a sensor reaches a level**, at or above it or at or below it: clean the solar panels when their soiling loss reaches 3 %, add salt to the softener under 20 %. Soon when it comes close, by the percentage threshold of Settings. In the panel, the unit **sensor level**; in `maintenance.add_task`, `unit: level` with `source`, `every` (the level) and `direction`.
- Done on such a task keeps what the sensor read in the history, and what it reads a week later: *5 % → 1 %*. The task then waits up to 14 days for the sensor to show it before it is due again.
- **Card**: a round button at the top right of the header opens the panel, on Due. Only the administrators see it, like the panel.

## 1.7.1 - 2026-12-24

### Fixes
- The `add_task` and `remove_task` actions are for administrators, as in the panel; automations can still run them, and everyone can still mark an item done or snooze it.

## 1.7.0 - 2026-12-22

### Features
- The panel's illustrated header has a scene of its own on each tab, by day and by night, following your data: the workshop (**Due**: the wrench at work, the beacon and the wall calendar red when something is overdue), the laundry room (**Warranties**: your equipment, a shield on each kind kept, amber when its warranty is about to end), the house through the seasons (**Calendar**: the current one framed, the previous ones ticked when something was done), the archives (**History**: the logbook ticked with the last tasks done) and the plant room (**Settings**: the sliders at your thresholds and reminder time, the bell struck through without a reminder).
- On phones, the **Tall** header shows the whole scene across the screen, under the title; the **Normal** one keeps a single object, for a more readable text.

## 1.6.0 - 2026-12-22

### Features
- **Warranties** tab: the home's equipment with the time left on each warranty, its invoice, its manual and the after-sales contact (a phone number or a web address). An alert at the top when one is about to end, which can be put off for a week; filters by kind of equipment and for the missing invoices.
- An invoice or a manual is a web address, or a file (PDF, PNG or JPEG, 10 MB at most) kept in Home Assistant's storage, so in its backups, and opened by administrators only. Deleting a warranty, or the integration, deletes its files.
- The daily reminder tells once about a warranty about to end, 60 days before by default (set for each warranty); its end is in the **Due dates** calendar, and the new **Warranties ending soon** sensor counts them.

## 1.5.0 - 2026-12-22

### Features
- Add **Header on phones** to Settings: Tall gives phones a 118 px header, with the scene under the title and the buttons.
- Draw the header, the tabs and the folded bar up to the edges of the screen on phones with a status bar, a camera or a status capsule, their content staying clear of it.

## 1.4.0 - 2026-12-22

### Features
- Add detail to the workbench in the illustrated header.

## 1.3.0 - 2026-12-20

### Features
- SmartTub reminders: **Done** asks first, in the panel and the card, whether to reset the reminder in SmartTub too, with the days until the next one (30 to 365, prefilled with the count it last started from). The reset goes through `smarttub.reset_reminder`, then Maintenance waits for the spa to report the new count before telling it is done (or that it is not confirmed yet); a refused reset records nothing. Without it, Done says to confirm the maintenance in the SmartTub app, and the reminder still due there is not reminded again. `maintenance.done` takes an optional `days` for this (#41).
- SmartTub reminders can be **snoozed** in SmartTub from the same box (10 to 120 days, new `maintenance.snooze` action), confirmed by the spa the same way; a snooze is not recorded as done.
- Until a reminder is seen starting a cycle, the reset offers the documented count of a CLEARRAY bulb (365 days) and of a water refresh (180 days).
- The history says what became of a SmartTub reminder: reset to N days, sent but not confirmed, or to confirm in the SmartTub app.

### Fixes
- A device's reset button that fails no longer records the consumable as replaced: nothing is recorded and the error is shown.
- An alert the device keeps on after Done (status binary sensors, Home Connect alerts, a SmartTub reminder still to confirm in its app) is no longer reminded again after Done while the device keeps it on.
- A SmartTub reminder reset in the SmartTub app after it was told overdue is told again when it next becomes due.

## 1.2.1 - 2026-12-18

### Fixes
- Document Home Connect dishwasher/i-Dos alerts and SmartTub `days` reminder tracking in the user guide.

## 1.2.0 - 2026-12-16

### Features
- Automatically track SmartTub reminder deadlines from the days attribute, including changes while the sensor stays off (#35).

## 1.1.0 - 2026-12-16

### Features
- Recognise Home Connect dishwasher maintenance, salt and rinse aid alerts and both washing machine i-Dos levels. Group related events by device and suppress further reminders for acknowledged alerts (#36).

## 1.0.0 - 2026-12-14

### Features
- Tasks counted by a sensor: pick the unit **Counter** and a sensor that counts up (mileage, hours run, cycles) — an oil change every 15,000 km, a heat pump filter every 500 h. Shows what is left to count, the days left at the current pace (and that date in the calendar); soon at the percentage threshold of the interval left or within the days threshold. A counter that changes unit (km to miles) is converted. A counter that moves often (an energy total) refreshes what follows from it at most once a minute; a due crossed is told at once.
- Repeat on a **steady rhythm**: done late, the next time keeps its date (bins every Tuesday stay on Tuesday), rounds missed altogether are skipped; **after done** (from the last time) stays the default.
- A task with no last done date was **never done**: due right away. The panel's editor still starts on today; cleared, the task is never done.
- **Done on a day gone by**: `maintenance.done` takes an optional `date` (and so does the panel's command); the task counts from that day, and the history keeps that day.
- Each task has its **own device**, named after it, with **Due** (binary sensor, on while overdue), **Next due** (date), **Remaining** (counted tasks) and a **Done** button — for automations and dashboards. Removing the task removes them; renaming it renames the device.
- **`maintenance_due` event** when an item becomes due soon or overdue — once each until it is done, also when it happened while Home Assistant restarted, not again when a device drops off and comes back; the statuses are worked out again at midnight, so a task due today is due from midnight, not at the next hourly look.
- More found by themselves: binary sensors of a device that says it wants seeing to — maintenance, descaling or a filter to replace/clean (cooker hood, coffee machine, purifier…), in English, French, German and Dutch; a pool filter pump running is not one. A consumable's duration sensor counts as a time left (unless it counts up: used, run time, total), and Dutch, German and French words for brush and time left are understood.

## 0.7.0 - 2026-12-13

### Features
- New icon, in the shared style of the ha-* integrations: a rounded tile in the colour of its family, a white pictogram that says what it does and a round badge for the detail (mdi:tools + mdi:calendar-clock).

## 0.6.4 - 2026-12-12

### Fixes
- Card translations: a card built before its language file had loaded (masonry view, cached view, cold start of the companion app) is now redrawn in its language too, attached to the page or not. A language file that fails to load is fetched again (after 1, 2, 4, 8 then 16 s), and the language picked in Home Assistant is preloaded along with the page's.
- Buttons follow the ha-* charter in the card and the panel: an outline on a see-through face, never filled. Done, Edit, Cancel and Remind now are neutral outlines, Save an accent one, Delete a red one; the panel's filters show the one picked by an accent outline instead of a filled pill. 18 px radius and 13 px medium text, same height; hover tints the face lightly. The card's rows use the 10 px tile radius.
- Folded top bar: the tab pills and the round buttons look as in the other ha-* panels — a thin grey outline at rest, the selected tab and the active button outlined in the accent (1.5 px) with the icon in the accent, without a tinted fill.

## 0.6.3 - 2026-12-09

### Fixes
- The page background a theme sets behind every page (`ha-panel-background`, e.g. the ha-christmas scenery) now really shows behind the panel: Home Assistant paints the custom panel's wrapper with the page color, which hid it; the panel makes that wrapper transparent.

## 0.6.2 - 2026-12-09

### Fixes
- The panel page is transparent, so the background a theme sets behind every page (`ha-panel-background`, Home Assistant 2026.12+, e.g. the ha-christmas scenery) shows behind the panel instead of being hidden by a flat color. Unchanged with themes that set no such background.

## 0.6.1 - 2026-11-29

### Fixes
- Contrast: the panel's cards stand out from the page with a deeper soft shadow (raised cards with a thin edge in a dark theme) and their rows from the cards, as in the other ha-* panels.

## 0.6.0 - 2026-11-27

### Features
- Illustrated header (card and panel): a workshop scene — a pegboard with a turning gear, a wrench, a filter cartridge and a wall calendar, over a workbench with a toolbox. Overdue: the wrench gets to work and the calendar shows a red day; due soon: the filter turns amber.
- Card: the status pill sits right after the title, like on the panel and the other ha-* cards; a long subtitle ends before the scene.

## 0.5.5 - 2026-11-27

### Fixes
- Tiles have the 10 px corner radius shared by the ha-* cards.
- Illustrated header (card and panel): the ground bar is 10 px thick and the warning colour is the theme's `--warning-color` (fallback `#ffa600`), like on the other ha-* cards.

## 0.5.4 - 2026-11-24

### Fixes
- Philips Sonicare BLE: the brush head wear sensor (`brushhead_wear`) counts wear up — 0 % on a new head, 100 % when it is due. It is now read the other way round (100 % − wear = what is left), so a new head is up to date and a worn one due. It is found whatever Home Assistant's language (the German entity ID, `…_burstenkopf_verschleiss`, has no consumable word in it) (#14)
- Philips Shaver: the shaver head (`head_remaining`, counting down) is now found (#14)
- Both are recognised by their integration and translation key before the word matching; the other brush head sensors (usage, lifetime limit…) stay out. A name ending in « Wear » loses that word, as « Remaining » already did

## 0.5.3 - 2026-11-24

### Maintenance
- The panel and the card sources are split into ES modules: `src/maintenance-panel/` and `src/maintenance-card/` (entry `index.js`), cut at their sections, with the translations in one file per language (`i18n/<lang>.js`). `scripts/build-frontend.mjs` assembles them, in their original order, into the same `frontend/maintenance-panel.js` and `frontend/maintenance-card.js` as before, which are no longer committed; the release zip is unchanged.

## 0.5.2 - 2026-11-22

### Performance
- Card picker: the previews are back (`preview: true`), and light. Each card's preview is drawn only once it scrolls into view of Home Assistant's card picker, which otherwise builds the preview of every card at once: until then it holds Home Assistant's state (no render, no history request, no animation). On a dashboard or in the card editor the card is drawn as before.

## 0.5.1 - 2026-11-22

### Performance
- Card picker: the cards no longer ask Home Assistant for a live preview (`preview: false` in `window.customCards`). The picker drew every card at once (history requests, animations), which made the list slow to open; it now shows each card's description instead.

## 0.5.0 - 2026-11-21

### Features
- Panel: past 24 px of scroll the top bar folds into one sticky bar, as on the dashboards' illustrated headers (ha-dashboard-header) — the icon, title and line, the tabs as round icon pills with their counts, the status pill and the round buttons; back at the top it unfolds. The content does not move. On a narrow panel the pills get a row of their own under the bar, the status turns to a dot and only the first round button is kept.

## 0.4.2 - 2026-11-21

### Fixes

- Panel, Due tab: two devices with the same name get their own card (grouped by device id, not by name)
- A consumable's short name drops the device's name only when it is a whole word in front (« Saros 20 Filter » on a « Saros 2 » keeps its name)
- Panel on a phone: the device cards no longer overflow the screen below 372 px, the device tag of the To do rows shrinks to its icon below 520 px so the item name stays readable, and long device names end in an ellipsis instead of pushing the row

## 0.4.1 - 2026-11-21

### Fixes

- Panel: the devices have their icon (from their category; the manual tasks their own), in the head of each device card and in the device tag of the To do and Unavailable rows

## 0.4.0 - 2026-11-20

### Features

- Panel, Due tab: what is up to date is grouped by device (the manual tasks together), a compact card each with a line and a gauge per item; what is to do stays one list, most urgent first, with the device as its tag
- Consumables carry their device (`device`) and their name without the device's in front (`short`), shown in the panel

## 0.3.0 - 2026-11-20

### Features

- Panel: the task editor has an **Icon** field (`mdi:…`), like the `add_task` action
- Card: the illustration theme (`auto` / `day` / `night`) is in the visual editor
- Card and panel: the status pill also says how many items are due soon (it said "All up to date" in amber)
- Panel: option **Hide the top bar** (`hide_header`: no / for everyone / for non-admins), as on the other ha-* panels — the tabs stay, with the menu button and the round button beside them; in the options and the Settings tab
- Consumables (tanks and liquids included) whose sensor is unavailable stay in the card and the panel, greyed out and last, instead of vanishing (never counted as overdue/soon, never reminded)

### Fixes

- Card: a state update no longer rebuilds the card — it is patched in place, so the dashboard no longer jumps (the re-created card had no height for a frame) and the header animation no longer restarts; updates of other entities are ignored at once
- Panel: no longer redrawn on every Home Assistant update — a field being typed in keeps its text and focus, and Save in the settings works at the first click
- Panel: the status pill is always shown, beside the title, and the illustration sits at the right of the top bar, just left of the round button, like the other panels; the card's pill sits at the right of the header and the source chip is hidden on narrow cards (~300 px)
- An impossible last-done date (e.g. 2026-13-45) or icon sent from the panel is refused: it broke the due date of every item
- Task names are trimmed and limited to 80 characters in the `add_task` action too
- No more "Unable to remove unknown job listener" error in the log when the options change after a start
- A failing notify action no longer raises from the daily reminder: it is logged and tried again next time

### Maintenance

- Version consistency also checks `const.py` and the panel's and the card's version constants
- Browser layout check (no DOM rebuild, no height change on hass updates) in the Screenshots workflow
- Tests for the panel's task validation, the reminder retry, the diagnostics and the dashboard resource; brand logos in the README

## 0.2.0 - 2026-11-20

### Features

- Tanks and liquids: the problem binary sensors of a device's clean water tank, dirty water tank, cleaning fluid, detergent, softener and dust bin are tracked (overdue while they report a problem)
- Dock strainer time left (Roborock), with its reset button

### Fixes

- Consumables are also found from the entity's translation key, and accents are dropped from the names: with Home Assistant in another language than English (entity IDs made from the translated names, such as `temps_restant_brosse_laterale`), the brushes, filter and sensors were not found, nor their reset buttons
- The mop drying time left is no longer taken for a mop consumable

## 0.1.2 - 2026-11-20

### Fixes

- Panel: illustrated header 90 px high, like the card and the other ha-* panels (was 110 px)

## 0.1.1 - 2026-11-20

### Fixes

- The sidebar panel is now served at `/home-maintenance`: Home Assistant already uses `/maintenance`, so the panel was never added to the sidebar
- The device consumables found at startup no longer update the calendar from a worker thread (Home Assistant thread-safety error in the log)

## 0.1.0 - 2026-11-20

### Features

- Consumables found among the device sensors (filters, brushes, mops, ink, toner…), with their days left estimated from a daily sample
- Done presses the device's own reset button when it has one, and keeps a history
- Manual tasks every N days, weeks or months, in categories
- Overdue / soon / up to date statuses with configurable thresholds
- Daily reminder through any notify action or Notify Hub, each item once
- Calendar entity with the due dates
- `maintenance.done`, `maintenance.add_task`, `maintenance.remove_task` actions, `maintenance_done` event
- Sensors: overdue, due soon, tracked
- Sidebar panel (due, calendar, history, settings) with a badge while something is overdue
- Lovelace card with an animated illustrated header and the Done button
- 22 languages
