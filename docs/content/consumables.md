---
title: Consumables
order: 3
icon: mdiAirFilter
subtitle: Filters, brushes, ink and tanks, found among your devices' sensors.
---

> [!SUMMARY]
> Many devices already tell Home Assistant how much is left of their filter, brush or ink. Maintenance finds these sensors by itself, estimates how many days are left, and tells you when to change them. Nothing to set up.

## What is found

A sensor is taken as a consumable when:

- its **name** says what it is — filter, brush, mop, ink, toner, cartridge, drum…
- and its **unit** says how much is left — a percentage, or a time left in hours.

The **tanks and liquids** of a robot's dock are followed too (clean water empty, dirty water full, cleaning fluid). So are the devices that say themselves they want seeing to — a cooker hood's *maintenance needed*, a coffee machine's *descaling needed*, a purifier's *replace filter*: overdue while it's on.

- **Home Connect**: dishwasher rinse aid, salt, machine care and filter cleaning alerts, and both washing machine i-Dos reservoirs — `present` is **Soon**, missing salt or rinse aid, machine care and filter cleaning are **Overdue**, and a `confirmed` alert stays without repeating reminders.
- **SmartTub**: spa reminder binary sensors (`reminder`) automatically track their `days` attribute even while off (0 is due today, **Soon** threshold applies) without resetting the spa on a new cycle.

Battery, signal and air-quality sensors are left out. It works whatever the language of your Home Assistant.

> [!EXAMPLE]
> A Roborock vacuum brings *Main brush time left*, *Side brush time left*, *Filter time left* and *Sensor time left*, and its dock *Strainer time left*: five lines in your list, without you typing anything.

Integrations known to work include Roborock, Xiaomi Miio, Ecovacs, Home Connect, SmartTub, HomeKit Device (purifiers), IPP (printers), Brother, Philips Sonicare BLE, Philips Shaver, SmartThings and LocalThings (Samsung filters). The full list is in the [README](https://github.com/juju35/ha-maintenance#supported-integrations).

Some of them tell how much is **used** rather than left: a Samsung filter's *Filter usage* or a Sonicare head's wear is 0 % when new. Maintenance turns them round, so 100 % is always a new part.

## Days left

Maintenance takes one reading a day and estimates how long the consumable will last at that pace.

> [!EXAMPLE]
> The purifier filter was at 30 % a month ago and is at 15 % today: about half a point a day, so *≈ 30 days* left.

## When it's due

| Status | When |
|---|---|
| **Overdue** | Empty |
| **Soon** | At or below 15 %, or due within 14 days at its current pace |
| **Up to date** | The rest |

A consumable whose sensor is unavailable stays in the list, greyed out and last, under *No reading*, with the date and the level of its last one: it is never counted nor reminded.

## Done

When you change the part, tap **Done**. If the device has its own **reset button** (Roborock, Xiaomi…), Maintenance presses it, so the device's counter starts again at 100 %; either way, a line goes into the history. If the device refuses the reset (offline, say), nothing is recorded and the error is shown: tap **Done** again once it is back.

A **SmartTub** reminder is the spa's own: **Done** asks first. Check the days until the next reminder (30 to 365; the count it last started from is filled in — 365 for a CLEARRAY bulb and 180 for a water refresh until then), then tap **Done, and reset SmartTub**: Maintenance resets it in SmartTub and waits for the spa to report the new count before saying it is done. With **Done here only**, or without SmartTub's reset action, the line goes into the history but the reminder stays due until you confirm the maintenance in the SmartTub app.

> [!EXAMPLE]
> *Refresh Water* is overdue. Tap **Done**, leave 180 days, **Done, and reset SmartTub**: *Done — SmartTub reset to 180 days*, and the line moves to *Up to date*, due in 180 days. The history reads *SmartTub reset to 180 d*.

No answer from the spa within 30 seconds? The history reads *sent to SmartTub (180 d), not confirmed*. Look in the SmartTub app before you try again: the box reminds you of the request already sent, and **Done here only** becomes its main button. To have it so every time, set **SmartTub: main button** in the **Settings** tab. If the spa catches up later, the same line adds *new cycle seen*, with its date.

Not now? In the same box, **Or snooze for (days)** (10 to 120, 10 by default) and **Snooze** postpone the reminder in SmartTub itself: due again then, nothing goes into the history.

## Stop following one

In **Settings → Consumables found**, uncheck a sensor to stop tracking it.
