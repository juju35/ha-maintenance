---
title: Tasks
order: 4
icon: mdiCalendarCheck
subtitle: Your own recurring chores, every N days, weeks or months, every so many hours, km or cycles of a counter, or when a sensor reaches a level.
---

> [!SUMMARY]
> For everything no sensor knows about — descaling, smoke detector test, boiler service, tyre pressure — add a **task**: how often, and when you last did it. Maintenance counts from there.

## Add a task

**Due → Add a task**, then fill in:

| Field | What it's for |
|---|---|
| **Name** | What to do: *Descale the water heater* |
| **Every** + **Unit** | How often: 12 months, 2 weeks, 90 days… or, with the unit **counter**, 15,000 km, 500 h… |
| **Counter** | With the unit counter: the sensor that counts (mileage, hours run, cycles) |
| **Repeat** | **After done** (the next time counts from when you did it) or **Steady rhythm** (done late, the next time keeps its date) |
| **Category** | Home, Safety, Garden, Vehicle, Other… |
| **Last done** | When you last did it (today by default); empty: never done, due right away |
| Icon | The icon in the list |

> [!EXAMPLE]
> *Test the smoke detectors*, every **6 months**, category **Safety**, last done on 1 June: it's due on 1 December, shown as **soon** from 17 November, and **overdue** from 2 December.

## Count with a sensor

Some chores follow how much a device was used, not the calendar: the car's oil every 15,000 km, the heat pump's filter every 500 hours. Pick the unit **counter** and the sensor that counts up; the interval is in that sensor's unit.

> [!EXAMPLE]
> *Oil change*, every **15,000** with the counter **Car mileage** (km), done at 10,000 km: it shows **4,200 km left** at 20,800 km, and once Maintenance has seen a few days of driving, **≈ 61 days** at your pace (that date also goes in the calendar). It's **soon** at 15 % left or within 14 days, **overdue** at 25,000 km.

> [!NOTE]
> The counters offered are the sensors that count up (a total, a distance, a duration). If the counter changes unit (km to miles), it is converted.

## When a sensor reaches a level

Other chores wait for a measure: the dirt on the solar panels, the salt left in the softener. Pick the unit **sensor level**, then the sensor, the **Level** and **Due when**: **At or above** it, or **At or below** it.

> [!EXAMPLE]
> *Clean the solar panels*, at or above **3 %** of the **Soiling loss** sensor of Energy Hub: **soon** from 2.55 % (15 % away from the level), **overdue** at 3 %. If the rain washes them first, the task goes back to **Up to date** by itself.

Tap **Done** and the **History** keeps what the sensor read, then what it reads a week later: *5 % → 1 %* says the cleaning was worth it. A sensor can take days to show the change, so the task isn't due again for 14 days, unless the measure went back to normal and rose again.

> [!NOTE]
> Any sensor with a number is offered. Such a task has no date ahead: it shows in the calendar once it is due.

## Ideas of tasks

| Task | Every |
|---|---|
| Test the smoke detectors | 6 months |
| Descale the coffee machine | 2 months |
| Clean the dishwasher filter | 1 month |
| Bleed the radiators | 12 months |
| Boiler service | 12 months |
| Check the tyre pressure | 1 month |
| Change the car's oil | 15,000 km (counter) |
| Clean the heat pump filter | 500 h (counter) |
| Clean the fridge | 3 months |
| Clean the solar panels | at or above 3 % of soiling (sensor level) |
| Refill the softener's salt | at or below 20 % (sensor level) |

## When it's due

A task is due its interval after the last time it was done: **soon** within 14 days of that date, **overdue** past it. Tap **Done** and it starts again from today, even when it was not due yet.

With **Steady rhythm**, a task done late keeps its rhythm: bins out every Tuesday, put out on Wednesday, are due again the next Tuesday. Rounds missed altogether are skipped, not piled up.

> [!EXAMPLE]
> *Water the plants*, every **1 week**, steady rhythm, due on Monday 7: done on Wednesday 9, it's due again on Monday 14 (after done, it would be Wednesday 16).

Forgot to tap **Done**? **Edit** the task and set **Last done** to the day you did it, or call `maintenance.done` with a `date`: it counts from that day.

## Edit or remove

In **Due**, open a task: **Edit** to change it, **Delete** to remove it.

## From an automation

```yaml
action: maintenance.add_task
data:
  name: Descale the water heater
  every: 12
  unit: months          # days, weeks, months, usage or level (with source)
  repeat: after_done    # or every (steady rhythm)
  last_done: "2026-05-01"   # today when left out
  category: home
```

```yaml
action: maintenance.add_task
data:
  name: Oil change
  every: 15000
  unit: usage
  source: sensor.car_mileage
  category: vehicle
```

```yaml
action: maintenance.add_task
data:
  name: Refill the softener's salt
  every: 20             # the level
  unit: level
  direction: below      # or above (default)
  source: sensor.softener_salt
```

`maintenance.done` marks an item done (`date`: a day gone by) and `maintenance.remove_task` removes a task. Adding and removing are for administrators and automations. Each Done fires a `maintenance_done` event, and an item that becomes due soon or overdue fires `maintenance_due`.

## Each task's own entities

Each task gets its own device, named after it, with:

- **Due** (binary sensor) — on while the task is overdue
- **Next due** (date sensor) — the day it's due (a counted task: the day it should be, at your pace; a sensor level: today, once it is reached)
- **Remaining** (sensor, counted tasks) — what is left to count, in the counter's unit
- **Done** (button) — the same as tapping Done

> [!EXAMPLE]
> Flash the hall light when the bins are due: trigger on `binary_sensor.bins_due` turning on. Or put the **Done** button on a dashboard by the door.
