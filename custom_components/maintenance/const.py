"""Constants of Maintenance."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "maintenance"
TITLE: Final = "Maintenance"
VERSION: Final = "1.14.0"

# Status of an item, most urgent first.
STATUS_OVERDUE: Final = "overdue"
STATUS_SOON: Final = "soon"
STATUS_OK: Final = "ok"
# A consumable whose sensor is unavailable: shown greyed out, last, never counted nor reminded.
STATUS_UNAVAILABLE: Final = "unavailable"
STATUSES: Final = (STATUS_OVERDUE, STATUS_SOON, STATUS_OK)

KIND_TASK: Final = "task"
KIND_CONSUMABLE: Final = "consumable"

CATEGORIES: Final = ("vacuum", "purifier", "printer", "safety", "home", "garden", "vehicle", "other")
UNITS: Final = ("days", "weeks", "months")
# A task counted by a sensor that counts up (hours run, km driven, cycles) instead of days on the calendar.
UNIT_USAGE: Final = "usage"
# A task due when a sensor reaches a level (the dirt on the solar panels, a filter's pressure): ``every`` is the level.
UNIT_LEVEL: Final = "level"
TASK_UNITS: Final = (*UNITS, UNIT_USAGE, UNIT_LEVEL)
# The units that follow a sensor, not the calendar.
SENSOR_UNITS: Final = (UNIT_USAGE, UNIT_LEVEL)
DIRECTION_ABOVE: Final = "above"
DIRECTION_BELOW: Final = "below"
DIRECTIONS: Final = (DIRECTION_ABOVE, DIRECTION_BELOW)
# Done, a sensor can take a while to show it: not due again for these days unless it went back to normal meanwhile.
SETTLE_DAYS: Final = 14
# What the sensor reads this many days later goes beside what it read when done, in the history.
MEASURE_DAYS: Final = 7
# How the next time is counted: from the day it was done, or on a steady rhythm (done late, the next time stays
# where it would have been: bins out every Tuesday stays on Tuesday).
REPEAT_AFTER_DONE: Final = "after_done"
REPEAT_EVERY: Final = "every"
REPEATS: Final = (REPEAT_AFTER_DONE, REPEAT_EVERY)
# The largest interval: days, weeks and months up to 999, a counter up to a million (km, hours, cycles…).
MAX_EVERY: Final = 999
MAX_EVERY_USAGE: Final = 1_000_000

# Options (all have a default: nothing to fill in at setup).
CONF_SOON_DAYS: Final = "soon_days"
CONF_SOON_PERCENT: Final = "soon_percent"
CONF_REMINDER_TIME: Final = "reminder_time"
CONF_NOTIFY_SERVICE: Final = "notify_service"
CONF_IGNORED: Final = "ignored"
# Who the panel's illustrated top bar is hidden for (the tabs stay), as on the other ha-* panels.
CONF_HIDE_HEADER: Final = "hide_header"
HIDE_HEADER_OFF: Final = "off"
HIDE_HEADER_CHOICES: Final = (HIDE_HEADER_OFF, "all", "non_admin")
# The header on phones: "normal" (90 px) or "tall" (118 px, the scene under the title)
CONF_PHONE_HEADER: Final = "phone_header"
PHONE_HEADERS: Final = ("normal", "tall")
# The main button of a SmartTub reminder marked done: the one that also resets SmartTub, or the one that sends nothing.
CONF_SMARTTUB_MAIN: Final = "smarttub_main"
SMARTTUB_MAINS: Final = ("reset", "here")

DEFAULT_SOON_DAYS: Final = 14
DEFAULT_SOON_PERCENT: Final = 15
DEFAULT_REMINDER_TIME: Final = "09:00"

# Warranties: the equipment's kinds (each has its drawing in the panel) and the documents kept with it.
WARRANTY_TYPES: Final = (
    "washer", "dishwasher", "fridge", "oven", "vacuum", "heater", "tv", "computer", "garden", "other",
)  # fmt: skip
WARRANTY_DOCUMENTS: Final = ("invoice", "manual")
WARRANTY_EXPIRED: Final = "expired"
MAX_WARRANTY_MONTHS: Final = 600
MAX_WARRANTY_FILE: Final = 10 * 1024 * 1024
# Days before its end a warranty counts as ending soon, and is reminded.
DEFAULT_WARRANTY_REMIND: Final = 60

# Actions.
SERVICE_DONE: Final = "done"
SERVICE_ADD_TASK: Final = "add_task"
SERVICE_REMOVE_TASK: Final = "remove_task"
ATTR_ITEM: Final = "item"
ATTR_NAME: Final = "name"
ATTR_EVERY: Final = "every"
ATTR_UNIT: Final = "unit"
ATTR_LAST_DONE: Final = "last_done"
ATTR_CATEGORY: Final = "category"
ATTR_ICON: Final = "icon"
ATTR_REPEAT: Final = "repeat"
ATTR_SOURCE: Final = "source"
ATTR_DIRECTION: Final = "direction"
# The day it was done, when not today (forgot to press Done).
ATTR_DATE: Final = "date"
# A SmartTub reminder done: also reset it in SmartTub to this many days (its reset_reminder accepts 30 to 365).
ATTR_DAYS: Final = "days"
SMARTTUB_RESET_MIN: Final = 30
SMARTTUB_RESET_MAX: Final = 365
# Snoozing a SmartTub reminder (its snooze_reminder accepts 10 to 120 days): due again then, nothing recorded as done.
SERVICE_SNOOZE: Final = "snooze"
SMARTTUB_SNOOZE_MIN: Final = 10
SMARTTUB_SNOOZE_MAX: Final = 120
# The days offered for a reset when the reminder has not been seen starting a cycle yet, from its name or id.
# Only the documented ones: a CLEARRAY UV bulb lasts a year, a water refresh is set in days up to 180.
SMARTTUB_DEFAULT_DAYS: Final = {"clearray": 365, "refresh_water": 180}
# Seconds to wait for the spa to report the new day count before telling it is not confirmed yet.
SMARTTUB_CONFIRM_TIMEOUT: Final = 30
# What became of the SmartTub reminder when it was marked done.
RESET_CONFIRMED: Final = "confirmed"
RESET_UNCONFIRMED: Final = "unconfirmed"
RESET_IN_APP: Final = "app"

EVENT_DONE: Final = f"{DOMAIN}_done"
# An item that became due soon or overdue.
EVENT_DUE: Final = f"{DOMAIN}_due"

# Not "maintenance": Home Assistant already serves a panel at that path.
PANEL_URL: Final = "home-maintenance"
PANEL_ICON: Final = "mdi:wrench-clock"

STORAGE_VERSION: Final = 1
MAX_HISTORY: Final = 300
# Samples kept per consumable, one a day, to estimate how fast it wears.
MAX_SAMPLES: Final = 60
# Days of samples needed before an estimate is shown.
MIN_SAMPLE_DAYS: Final = 3
