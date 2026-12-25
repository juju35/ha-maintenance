---
title: The card
order: 8
icon: mdiCardsOutline
subtitle: What's due, on a dashboard.
---

> [!SUMMARY]
> One card, nothing to install: the items most urgent first, each with its **Done** button, under an illustrated header that tells you at a glance if something is overdue. A task counted by a sensor shows what is left to count (*4,200 km left*).

## Add the card

Edit a dashboard → **Add card** → search for *Maintenance*. Or in YAML:

```yaml
type: custom:maintenance-card
```

![Maintenance card](shot:card|400)

The round button at the top right opens the panel, on **Due**. Only administrators see it, like the panel.

When everything is up to date:

![Maintenance card, all up to date](shot:card-ok|400)

## Options

Every option is in the visual editor.

| Option | Default | What it does |
|---|---|---|
| `title` | `Maintenance` | The header title |
| `rows` | `5` | How many items (1–10) |
| `illustration_theme` | `auto` | The header at night with a dark theme, by day otherwise; or force `day` / `night` |

> [!EXAMPLE]
> On the kitchen tablet, a card with `rows: 3`: whoever descales the coffee machine taps **Done** right there.

## The sensors

Maintenance also creates four sensors — **Overdue**, **Due soon**, **Tracked**, **Warranties ending soon** — and the **Due dates** calendar, to use anywhere.

Each task also gets its own device, named after it: **Due** (on while it's overdue), **Next due** (a date), **Remaining** (a task counted by a sensor) and a **Done** button. Put them on any card — a tile for the **Done** button by the door, say.

```yaml
type: tile
entity: button.bins_done
```
