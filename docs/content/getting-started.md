---
title: Getting started
order: 2
icon: mdiRocketLaunchOutline
subtitle: Install Maintenance and see your first list.
---

> [!SUMMARY]
> Install, add the integration — there is nothing to fill in — and your devices' consumables are already listed. Add one or two chores of your own, choose where the reminder goes. Five minutes.

## 1. Install

<p><a href="https://my.home-assistant.io/redirect/marketplace_repository/?owner=juju35&amp;repository=ha-maintenance&amp;category=integration"><img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Add to the Marketplace" width="230" height="40"></a></p>

Click the button, then **Install**, and **restart Home Assistant**. Without the button: **Settings → Marketplace → Add from link**, add `https://github.com/juju35/ha-maintenance` as an **Integration**. You need Home Assistant 2024.12 or newer.

## 2. Add the integration

<p><a href="https://my.home-assistant.io/redirect/config_flow_start/?domain=maintenance"><img src="https://my.home-assistant.io/badges/config_flow_start.svg" alt="Add integration" width="230" height="40"></a></p>

Or **Settings → Devices & services → Add integration → Maintenance**. Nothing to fill in: a **Maintenance** entry appears in the sidebar.

## 3. Look at what was found

Open **Maintenance → Due**. The consumables of your devices are already there, the most urgent first. Something you don't want to follow? Uncheck it in **Settings → Consumables found**.

## 4. Add a chore

**Due → Add a task**: give it a name, how often (**Every** + **Unit**), a category and when you **last did** it. For a chore that follows use rather than the calendar (the car's oil, a filter every 500 hours), pick the unit **counter** and the sensor that counts. See [Tasks](tasks.md) for ideas.

## 5. Choose where the reminder goes

In **Settings → Reminders**, pick your phone in **Send through** (or [Notify Hub](https://github.com/juju35/ha-notify-hub)). At 09:00 every day, you'll get what became overdue or soon. **Send the reminder now** tests it.

That's it: from now on, Maintenance remembers for you.
