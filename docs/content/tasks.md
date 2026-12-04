---
title: Tasks
order: 4
icon: mdiCalendarCheck
subtitle: Your own recurring chores, every N days, weeks or months.
---

> [!SUMMARY]
> For everything no sensor knows about — descaling, smoke detector test, boiler service, tyre pressure — add a **task**: how often, and when you last did it. Maintenance counts from there.

## Add a task

**Due → Add a task**, then fill in:

| Field | What it's for |
|---|---|
| **Name** | What to do: *Descale the water heater* |
| **Every** + **Unit** | How often: 12 months, 2 weeks, 90 days… |
| **Category** | Home, Safety, Garden, Vehicle, Other… |
| **Last done** | When you last did it (today when left empty) |
| Icon | The icon in the list |

> [!EXAMPLE]
> *Test the smoke detectors*, every **6 months**, category **Safety**, last done on 1 June: it's due on 1 December, shown as **soon** from 17 November, and **overdue** from 2 December.

## Ideas of tasks

| Task | Every |
|---|---|
| Test the smoke detectors | 6 months |
| Descale the coffee machine | 2 months |
| Clean the dishwasher filter | 1 month |
| Bleed the radiators | 12 months |
| Boiler service | 12 months |
| Check the tyre pressure | 1 month |
| Clean the fridge | 3 months |

## When it's due

A task is due its interval after the last time it was done: **soon** within 14 days of that date, **overdue** past it. Tap **Done** and it starts again from today.

## Edit or remove

In **Due**, open a task: **Edit** to change it, **Delete** to remove it.

## From an automation

```yaml
action: maintenance.add_task
data:
  name: Descale the water heater
  every: 12
  unit: months          # days, weeks or months
  last_done: "2026-05-01"   # today when left out
  category: home
```

`maintenance.done` marks an item done and `maintenance.remove_task` removes a task. Each Done fires a `maintenance_done` event.
