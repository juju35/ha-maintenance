---
title: Troubleshooting
order: 10
icon: mdiLifebuoy
subtitle: The usual questions, and what to do.
---

> [!SUMMARY]
> Most questions are about a consumable not found, a reminder not received, or a counter that doesn't reset. Below, what to check.

## My device's filter isn't listed

Maintenance looks for sensors whose name says what they are (filter, brush, ink…), whose unit says how much is left (%, or hours), or known appliance event and reminder sensors (Home Connect, SmartTub). Check in **Settings → Devices & services** that the sensor exists and is **enabled** — some integrations (including Home Connect event sensors) disable these sensors by default. If its name or unit is different, add a [task](tasks.md) instead.

## A sensor is listed that I don't care about

Uncheck it in **Settings → Consumables found**.

## A consumable is greyed out at the end of the list

Its sensor is unavailable (the device is off or unreachable, or a SmartTub reminder is missing a valid `days` count). It stays listed under *No reading*, with the date of its last reading, but is not counted nor reminded until it comes back.

## I don't get the reminder

- Check **Settings → Reminders → Send through**: is a notify action picked?
- The reminder only lists what **became** overdue or soon since the last one: an item already reminded isn't sent again.
- **Send the reminder now** tests it at once.

## Done didn't reset the device's counter

Only devices with a reset button entity (Roborock, Xiaomi…) can be reset; for the others, reset the counter in the device's own app. The date in Maintenance starts again either way.

## My counter isn't offered for a task

The **Counter** list holds the sensors that count up: a total (state class *total* or *total increasing*), a distance or a duration, with a number for a state. A sensor that is unavailable right now isn't offered; a task counted by a sensor that goes unavailable is greyed out until it comes back.

## Something else

Open an [issue](https://github.com/juju35/ha-maintenance/issues) with what you see; a screenshot of the panel helps.
