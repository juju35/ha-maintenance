---
title: Reminders and calendar
order: 5
icon: mdiBellRingOutline
subtitle: A daily reminder of what's due, and the due dates in a calendar.
---

> [!SUMMARY]
> Once a day (09:00 by default), one notification lists what became **overdue** or **soon** — each item only once. The due dates are also in a calendar, to see what comes next.

## The daily reminder

In **Settings → Reminders**:

- **Daily reminder at**: the time (09:00 by default);
- **Send through**: your phone (`notify.mobile_app_…`), any notify action, or [Notify Hub](https://github.com/juju35/ha-notify-hub) — or **No reminder**;
- **Send the reminder now**, to test it.

> [!EXAMPLE]
> Monday at 09:00, one notification lists the smoke detector test (overdue) and the vacuum filter (soon, ≈ 12 days). On Tuesday you get nothing more about them: each item is reminded once, when it becomes overdue or soon.

> [!NOTE]
> An alert the device keeps on after **Done** (a cooker hood's *maintenance needed*, a Home Connect alert, a SmartTub reminder still to confirm in its app) is not reminded again while it stays on. Once the device clears it, the next alert is reminded as usual.

> [!NOTE]
> A [warranty](warranties.md) about to end has its line too, once, 60 days before by default.

## When is it soon

In **Settings → When is it soon**:

- **Days before a due date**: 14 by default;
- **Consumable low at (%)**: 15 % by default.

## The calendar

The **Due dates** calendar holds the due date of every task and consumable, the next occurrences of the tasks, and the end of the warranties. Open it in Home Assistant's **Calendar**, or in the panel's **Calendar** tab (the next 30 days).

![Calendar tab](shot:panel-calendar|700)

> [!TIP]
> The calendar works with any calendar card, or in an automation (`trigger: calendar`) — for instance to put the boiler service on the family agenda.

## Your own automations

Besides the daily reminder, an item that becomes **soon** or **overdue** fires a `maintenance_due` event (with its `item`, `name`, `status` and `previous` status), the moment it happens — for a task, at midnight on the day. Each is told once until the item is done, and what became due while Home Assistant was restarting is told when it comes back. Each task also has its own **Due** binary sensor (see [Tasks](tasks.md)).

> [!EXAMPLE]
> Say it on the kitchen speaker when something becomes overdue:
>
> ```yaml
> triggers:
>   - trigger: event
>     event_type: maintenance_due
>     event_data:
>       status: overdue
> actions:
>   - action: tts.speak
>     target:
>       entity_id: tts.home_assistant_cloud
>     data:
>       media_player_entity_id: media_player.kitchen
>       message: "{{ trigger.event.data.name }} is overdue"
> ```
