---
title: Warranties
order: 6
icon: mdiShieldCheckOutline
subtitle: When each warranty ends, with the invoice, the manual and the after-sales contact at hand.
---

> [!SUMMARY]
> Add your equipment in the **Warranties** tab: when you bought it and how long it is covered. Maintenance shows the time left, warns you **60 days before the end**, and keeps the invoice where you will find it.

## Add a warranty

Open the **Warranties** tab and tap **+** (or **Add a warranty**):

- **Device**: one of Home Assistant's, suggested as you type, or any name;
- **Type**: it picks the drawing and the filter;
- **Bought** and **Length** (years or months);
- **Reminder, days before the end**: 60 by default;
- **Support**: a phone number, or a web address;
- **Invoice** and **Manual**: a web address, or a file.

> [!EXAMPLE]
> A washing machine bought on 14 January 2025 with a 2-year warranty: covered until 14 January 2027. From 15 November 2026 it is **Ending soon**, with an alert at the top of the tab — and one line in the daily reminder.

![Warranty form](shot:panel-warranty-form|700)

## Before it ends

An alert at the top of the tab gives you the support contact and the invoice in one tap: the right moment to report a defect. **Remind me in a week** hides it, and the daily reminder tells you again that day.

![Warranties tab](shot:panel-warranties|700)

> [!NOTE]
> The files (PDF, PNG or JPEG, 10 MB at most) stay on your Home Assistant, in its backups. Only administrators can open them. Deleting a warranty, once confirmed, deletes its files.

> [!TIP]
> The end of each warranty is also in the **Due dates** calendar, and the **Warranties ending soon** sensor counts them for your automations.
