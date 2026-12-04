---
title: The card
order: 7
icon: mdiCardsOutline
subtitle: What's due, on a dashboard.
---

> [!SUMMARY]
> One card, nothing to install: the items most urgent first, each with its **Done** button, under an illustrated header that tells you at a glance if something is overdue.

## Add the card

Edit a dashboard → **Add card** → search for *Maintenance*. Or in YAML:

```yaml
type: custom:maintenance-card
```

![Maintenance card](shot:card|400)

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

Maintenance also creates three sensors — **Overdue**, **Due soon**, **Tracked** — and the **Due dates** calendar, to use anywhere.
