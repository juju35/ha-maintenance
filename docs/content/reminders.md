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

## When is it soon

In **Settings → When is it soon**:

- **Days before a due date**: 14 by default;
- **Consumable low at (%)**: 15 % by default.

## The calendar

The **Due dates** calendar holds the due date of every task and consumable, and the next occurrences of the tasks. Open it in Home Assistant's **Calendar**, or in the panel's **Calendar** tab (the next 30 days).

![Calendar tab](shot:panel-calendar|700)

> [!TIP]
> The calendar works with any calendar card, or in an automation (`trigger: calendar`) — for instance to put the boiler service on the family agenda.
