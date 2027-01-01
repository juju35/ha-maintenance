"""The maintenance tracker: consumables found among the device sensors, manual tasks, their due dates and history.

Consumables are found by themselves: a numeric sensor whose name says what it is (filter, brush, ink, toner, mop…)
and whose unit says how much is left (a percentage, or a time left such as Roborock's brush hours), or a problem
binary sensor that says a tank or a liquid needs seeing to (clean water empty, dirty water full, cleaning fluid…).
The words come from the entity's ID, its name and its translation key: the key stays English when Home Assistant
runs in another language and the entity IDs are made from the translated names. One sample a day
gives how fast it wears, hence an estimated number of days left. Marking it done presses the device's own reset
button when it has one (Roborock, Xiaomi…), and keeps a line in the history.

Manual tasks repeat every N days, weeks or months from the last time they were done.
"""

from __future__ import annotations

import asyncio
import logging
import math
import re
import unicodedata
import uuid
from collections.abc import Callable
from datetime import date, datetime, time, timedelta
from typing import Any

import voluptuous as vol
from homeassistant.components.sensor import UNIT_CONVERTERS
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED, UnitOfTime
from homeassistant.core import CALLBACK_TYPE, CoreState, Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
    async_track_time_change,
    async_track_time_interval,
)
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    CONF_IGNORED,
    CONF_NOTIFY_SERVICE,
    CONF_REMINDER_TIME,
    CONF_SMARTTUB_MAIN,
    CONF_SOON_DAYS,
    CONF_SOON_PERCENT,
    DEFAULT_REMINDER_TIME,
    DEFAULT_SOON_DAYS,
    DEFAULT_SOON_PERCENT,
    DIRECTION_ABOVE,
    DIRECTION_BELOW,
    DOMAIN,
    EVENT_DONE,
    EVENT_DUE,
    KIND_CONSUMABLE,
    KIND_TASK,
    MAX_HISTORY,
    MAX_SAMPLES,
    MEASURE_DAYS,
    MIN_SAMPLE_DAYS,
    PANEL_URL,
    REPEAT_AFTER_DONE,
    REPEAT_EVERY,
    RESET_CONFIRMED,
    RESET_IN_APP,
    RESET_UNCONFIRMED,
    SENSOR_UNITS,
    SETTLE_DAYS,
    SMARTTUB_CONFIRM_TIMEOUT,
    SMARTTUB_DEFAULT_DAYS,
    SMARTTUB_RESET_MAX,
    SMARTTUB_RESET_MIN,
    SMARTTUB_SNOOZE_MAX,
    SMARTTUB_SNOOZE_MIN,
    STATUS_OK,
    STATUS_OVERDUE,
    STATUS_SOON,
    STATUS_UNAVAILABLE,
    STATUSES,
    STORAGE_VERSION,
    UNIT_LEVEL,
    UNIT_USAGE,
)
from .strings import text
from .warranties import file_path, remove_files, snooze_day, warranty_item, write_file

_LOGGER = logging.getLogger(__name__)


async def _reported(event: asyncio.Event, timeout: float) -> bool:
    """Whether ``event`` is set within ``timeout`` seconds."""
    try:
        async with asyncio.timeout(timeout):
            await event.wait()
    except TimeoutError:
        return False
    return True


class ResetError(Exception):
    """A device could not be reset (SmartTub reminder reset or snooze, reset button).

    ``key``: the exception's translation key; ``error``, when set, what the device said (the key's placeholder).
    """

    def __init__(self, key: str, error: str = "") -> None:
        super().__init__(error or key)
        self.key = key
        self.error = error


SAVE_DELAY = 10
# A `told` entry for an item just done: the status it had, not a new due while the device catches up.
DONE_MARK = "done:"
# Seconds between two refreshes driven by a counter alone (its remaining moves, its status does not).
COUNTER_REFRESH = 60

# What a consumable sensor is called, its category when the device does not tell, its icon and, for a time left,
# its usual lifetime in hours (to show a percentage).
CONSUMABLES: tuple[tuple[str, str, str, float | None], ...] = (
    ("main_brush", "vacuum", "mdi:brush", 300),
    ("side_brush", "vacuum", "mdi:brush-variant", 200),
    ("brush", "vacuum", "mdi:brush", 300),
    # Dutch and German (accents dropped: Bürste is burste).
    ("borstel", "vacuum", "mdi:brush", 300),
    ("burste", "vacuum", "mdi:brush", 300),
    ("mop", "vacuum", "mdi:water", 180),
    ("dust_bag", "vacuum", "mdi:delete-variant", None),
    ("sensor_dirty", "vacuum", "mdi:eye-outline", 30),
    ("sensor", "vacuum", "mdi:eye-outline", 30),
    ("strainer", "vacuum", "mdi:filter-variant", 150),
    ("toner", "printer", "mdi:printer-3d-nozzle", None),
    ("ink", "printer", "mdi:water-outline", None),
    ("cartridge", "printer", "mdi:water-outline", None),
    ("drum", "printer", "mdi:printer", None),
    ("filter", "home", "mdi:air-filter", 150),
)
_STRONG = ("filter", "brush", "mop", "toner", "ink", "cartridge", "drum", "dust_bag", "sensor_dirty")
# Home Connect event sensors: need, priority within the need (1 soon, 2 due, 3 blocked), icon.
_HOME_CONNECT = {
    "rinse_aid_nearly_empty": ("rinse_aid", 1, "mdi:water"),
    "rinse_aid_lack": ("rinse_aid", 2, "mdi:water"),
    "salt_nearly_empty": ("salt", 1, "mdi:shaker-outline"),
    "salt_lack": ("salt", 2, "mdi:shaker-outline"),
    "program_blocked_salt_lack": ("salt", 3, "mdi:shaker-outline"),
    "machine_care_reminder": ("care", 2, "mdi:dishwasher"),
    "smart_filter_cleaning_reminder": ("filter", 2, "mdi:air-filter"),
    "machine_care_and_filter_cleaning_reminder": ("combined", 2, "mdi:dishwasher"),
    "machine_care_and_low_maintenance_filter_cleaning_reminder": ("combined", 2, "mdi:dishwasher"),
    "poor_i_dos_1_fill_level": ("idos_1", 1, "mdi:water"),
    "poor_i_dos_2_fill_level": ("idos_2", 1, "mdi:water"),
}

# A problem binary sensor that says a tank or a liquid needs seeing to: what it is called and its icon.
STATUS_CONSUMABLES: tuple[tuple[str, str], ...] = (
    ("clean_water_box", "mdi:cup-water"),
    ("clean_box", "mdi:cup-water"),
    ("dirty_water_box", "mdi:water-opacity"),
    ("dirty_box", "mdi:water-opacity"),
    ("cleaning_fluid", "mdi:bottle-tonic-outline"),
    ("clean_fluid", "mdi:bottle-tonic-outline"),
    ("detergent", "mdi:bottle-tonic-outline"),
    ("softener", "mdi:bottle-tonic-outline"),
    ("water_shortage", "mdi:water-alert"),
    ("dust_bin", "mdi:delete-variant"),
    ("dust_bag", "mdi:delete-variant"),
    # A device that says itself it wants seeing to (a cooker hood, a coffee machine, a boiler…): on means due.
    ("maintenance", "mdi:wrench-clock"),
    ("wartung", "mdi:wrench-clock"),
    ("onderhoud", "mdi:wrench-clock"),
    ("entretien", "mdi:wrench-clock"),
    ("descale", "mdi:kettle-alert-outline"),
    ("descaling", "mdi:kettle-alert-outline"),
    ("decalcification", "mdi:kettle-alert-outline"),
    ("entkalken", "mdi:kettle-alert-outline"),
    ("ontkalken", "mdi:kettle-alert-outline"),
    ("detartrage", "mdi:kettle-alert-outline"),
    ("filter", "mdi:air-filter"),
    ("filters", "mdi:air-filter"),
    ("filtre", "mdi:air-filter"),
)
# The status words above that are too common alone (a pool's filter pump running is not a filter to change): with no
# problem device class, the name also has to say that something is needed.
_GENERIC_STATUS = {"filter", "filters", "filtre", "maintenance", "wartung", "onderhoud", "entretien"}
_NEEDED = (
    "needed", "required", "due", "replace", "replacement", "change", "clean", "dirty", "alert", "warning", "reminder",
    "nodig",
    "erforderlich", "faellig", "fallig", "necessaire", "requis", "remplacer",
)  # fmt: skip
# A duration that counts up (time used, run time) is not a time left.
_COUNTS_UP = (
    "used", "runtime", "run_time", "elapsed", "total", "working", "operating", "uptime", "cycle", "duration", "since",
    "last", "period", "interval",
)  # fmt: skip
# Sensors the words alone get wrong, known by their integration and translation key: what they are, their category,
# their icon and whether they count wear up (0 % on a new part, 100 % when it is due) rather than what is left.
KNOWN_CONSUMABLES: dict[tuple[str, str], tuple[str, str, str, bool]] = {
    # Philips Sonicare BLE: on its own "Brush Head" device; its key has no "_brush_" word, nor its German entity ID.
    ("philips_sonicare_ble", "brushhead_wear"): ("brush_head", "home", "mdi:toothbrush", True),
    # Philips Shaver: counts down, no consumable word in it.
    ("philips_shaver", "head_remaining"): ("shaver_head", "home", "mdi:razor-double-edge", False),
    # Samsung appliances, by SmartThings or locally: "Filter usage" is 0 % on a new filter, 100 % when it is due (#63).
    ("smartthings", "water_filter_usage"): ("filter", "home", "mdi:water-check", True),
    ("smartthings", "hood_filter_usage"): ("filter", "home", "mdi:air-filter", True),
    ("localthings", "filter_usage"): ("filter", "home", "mdi:water-check", True),
    **{
        ("localthings", key): ("filter", "home", "mdi:air-filter", True)
        for key in (
            "air_filter_usage", "air_filter_pm1_usage", "deodor_filter_usage", "deodorization_filter_usage",
            "dust_collector_filter_usage", "filter_progress", "hepa_filter_usage", "hood_filter_usage",
        )
    },
}  # fmt: skip
# The button that puts each of them back to zero, by its translation key: an appliance may have several filters.
KNOWN_RESETS: dict[tuple[str, str], str] = {
    ("smartthings", "water_filter_usage"): "reset_water_filter",
    ("smartthings", "hood_filter_usage"): "reset_hood_filter",
    ("localthings", "filter_usage"): "filter_reset",
    ("localthings", "air_filter_usage"): "air_filter_reset",
    ("localthings", "air_filter_pm1_usage"): "air_filter_pm1_reset",
    ("localthings", "deodor_filter_usage"): "deodor_filter_reset",
    ("localthings", "hepa_filter_usage"): "hepa_filter_reset",
    ("localthings", "hood_filter_usage"): "hood_filter_reset",
}
# Hours a filter has run, that their names pass off as a time left.
_KNOWN_COUNTERS = {
    ("localthings", "air_filter_usage_hours"),
    ("localthings", "air_filter_pm1_usage_hours"),
    ("localthings", "filter_time"),
}
_LEFT = (
    "left", "remaining", "life", "lifespan", "level", "time", "usage", "consumable",
    # Dutch, German and French, when no translation key says it in English.
    "resterend", "resterende", "levensduur", "verbleibend", "restzeit", "lebensdauer", "restant", "restante",
)  # fmt: skip
_NEVER = (
    "battery", "signal", "humidity", "temperature", "rssi", "pm2", "pm10", "voc", "co2", "water_level", "moisture",
    "illuminance", "noise", "drying", "attached",
)  # fmt: skip
_TIME_UNITS = {
    UnitOfTime.SECONDS: 1 / 3600,
    UnitOfTime.MINUTES: 1 / 60,
    UnitOfTime.HOURS: 1.0,
    UnitOfTime.DAYS: 24.0,
}
_WORD = re.compile(r"[^a-z0-9]+")
_SUFFIX = re.compile(
    r"\s+(time left|remaining time|remaining|life left|life level|life|level|left|usage|wear)$", re.IGNORECASE
)


# "Utilisation du filtre" on what is left of it would say the opposite: the words for "usage" that come first.
_USAGE_FIRST = re.compile(
    r"\b(?:utilisation (?:du |de la |des |de l['’])|uso (?:del |de la |do |da )|utilizzo (?:del |della )?)(\w)",
    re.IGNORECASE,
)


def parse_time(value: str | None, default: str) -> time:
    for raw in (value, default):
        try:
            hour, minute = str(raw).split(":")[:2]
            return time(int(hour), int(minute))
        except (TypeError, ValueError):
            continue
    return time(9, 0)


def add_interval(start: date, every: int, unit: str) -> date:
    """start + every days, weeks or months (the day clamped to the month's last)."""
    if unit == "days":
        return start + timedelta(days=every)
    if unit == "weeks":
        return start + timedelta(weeks=every)
    month = start.month - 1 + every
    year, month = start.year + month // 12, month % 12 + 1
    for day in range(start.day, 27, -1):
        try:
            return date(year, month, day)
        except ValueError:
            continue
    return date(year, month, min(start.day, 28))


def task_device_id(entry_id: str, task_id: str) -> str:
    """The identifier of a task's own device (its due, next due, remaining and done entities)."""
    return f"{entry_id}_task_{task_id}"


def task_due(task: dict[str, Any]) -> date | None:
    """A task on the calendar: the day it is due again; None if it was never done (due right away)."""
    if not task.get("last_done"):
        return None
    if task.get("due"):
        return date.fromisoformat(task["due"])
    return add_interval(date.fromisoformat(task["last_done"]), int(task["every"]), task["unit"])


def next_round(due: date, every: int, unit: str, day: date) -> date:
    """The next due date of a task on a steady rhythm, done on ``day`` for the round due on ``due``.

    Done far ahead of a round (before the one before it was due), that round stays. Otherwise the next round, and
    rounds missed altogether are skipped, not piled up. Counted from ``due`` each time, so the 31st stays the 31st.
    """
    if day < add_interval(due, -every, unit):
        return due
    rounds = 1
    while add_interval(due, rounds * every, unit) <= day:
        rounds += 1
    return add_interval(due, rounds * every, unit)


def _reached(position: float, target: float) -> bool:
    """Whether a counter at ``position`` reached ``target`` (rounded: 0.1 + 0.2 reaches 0.3)."""
    return round(position - target, 6) >= 0


def next_reading(due: float, every: float, reading: float) -> float:
    """The next due reading of a counted task on a steady rhythm, done at ``reading`` for the round due at ``due``."""
    if not _reached(reading, due - every):
        return due
    rounds = max(1, math.floor((reading - due) / every) + 1)
    while _reached(reading, due + rounds * every):
        rounds += 1
    while rounds > 1 and not _reached(reading, due + (rounds - 1) * every):
        rounds -= 1
    return round(due + rounds * every, 6)


def _words(*parts: str | None) -> str:
    """The words of every part (accents dropped: « latérale » is latérale, not lat_rale) between underscores."""
    plain = (unicodedata.normalize("NFKD", p).encode("ascii", "ignore").decode() for p in parts if p)
    return "_" + "_".join(_WORD.sub("_", p.lower()).strip("_") for p in plain) + "_"


def _short(name: str, device: str | None) -> str:
    """The name without its device's name in front (« Roborock Saros 20 Filter » on the Saros 20 is « Filter »)."""
    # Only a whole word: « Saros 20 Filter » on a device named « Saros 2 » keeps its name.
    if device and name.lower().startswith(device.lower()) and name[len(device) : len(device) + 1] in " -·:":
        rest = name[len(device) :].strip(" -·:")
        if rest:
            return rest[0].upper() + rest[1:]
    return name


def _device_of(name: str, info: dict[str, Any]) -> dict[str, Any]:
    """A consumable's device (its name and id, to group by) and its name without the device's."""
    device = info.get("device")
    return {"device": device, "device_id": info.get("device_id"), "short": _short(name, device)}


class MaintenanceTracker:
    """Everything the entities, the panel and the card show."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}")
        # last: each item's last known status (unavailable keeps the one before); told: the due status last told
        # by a `maintenance_due` event. Kept on disk, so a change while Home Assistant restarted is still told.
        self._data: dict[str, Any] = {
            "tasks": [], "history": [], "samples": {}, "notified": {}, "last": {}, "told": {},
            "home_connect": {}, "smarttub": {}, "warranties": [],
        }  # fmt: skip
        # A first off can be Home Connect's startup default. Wait for another report before
        # clearing an outstanding event restored from disk or seen before a disconnect.
        self._first_off: dict[str, datetime] = {}
        self._synced: set[str] = set()
        # The SmartTub reminders with a request on its way, from the panel, a card or an action: one at a time each.
        self._asking: set[str] = set()
        self._found: dict[str, dict[str, Any]] = {}
        self._listeners: list[CALLBACK_TYPE] = []
        self._unsubs: list[Callable[[], None]] = []
        self._unsub_states: Callable[[], None] | None = None
        self._unsub_started: Callable[[], None] | None = None
        self._unsub_counter: Callable[[], None] | None = None
        # The Maintenance device's id (set up before the platforms): the tasks' own devices hang from it.
        self.device_id: str | None = None
        # No event before the consumables are found: until then they look gone, and would be forgotten.
        self._discovered = False

    # ── Life cycle ──────────────────────────────────────────────────────────

    async def async_load(self) -> None:
        stored = await self._store.async_load()
        if stored:
            for key in self._data:
                self._data[key] = stored.get(key, self._data[key])
        self._start_timers()
        if self.hass.state is CoreState.running:
            self.async_discover()
        else:
            # A @callback, so it runs in the event loop: a plain lambda is run in an executor thread, from where
            # the entities' state writes are refused.
            # Kept apart from the timers: once fired, a one-time listener must not be removed again (Home Assistant
            # logs an error), and the timers are removed at every options change.
            @callback
            def _started(_event: Event) -> None:
                self._unsub_started = None
                self.async_discover()

            self._unsub_started = self.hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, _started)

    async def async_unload(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        if self._unsub_started:
            self._unsub_started()
            self._unsub_started = None
        if self._unsub_states:
            self._unsub_states()
            self._unsub_states = None
        if self._unsub_counter:
            self._unsub_counter()
            self._unsub_counter = None
        await self._store.async_save(self._data)

    def _start_timers(self) -> None:
        """Every hour a new look for consumables, at midnight the new day's statuses, and the daily reminder."""
        when = parse_time(self.options.get(CONF_REMINDER_TIME), DEFAULT_REMINDER_TIME)
        self._unsubs = [
            async_track_time_interval(self.hass, self._async_hourly, timedelta(hours=1)),
            async_track_time_change(self.hass, self._async_midnight, hour=0, minute=0, second=1),
            async_track_time_change(self.hass, self._async_remind, hour=when.hour, minute=when.minute, second=0),
        ]

    @callback
    def _async_midnight(self, _now: datetime) -> None:
        """A task due today is due from midnight on, not at the next hourly look."""
        self._follow_levels()
        self._sample()
        self._changed(save=False)

    @callback
    def async_options_changed(self) -> None:
        """New options: the reminder time may have moved, ignored sensors changed."""
        for unsub in self._unsubs:
            unsub()
        self._start_timers()
        self.async_discover()

    @property
    def options(self) -> dict[str, Any]:
        return dict(self.entry.options)

    @property
    def soon_days(self) -> int:
        return int(self.options.get(CONF_SOON_DAYS, DEFAULT_SOON_DAYS))

    @property
    def soon_percent(self) -> int:
        return int(self.options.get(CONF_SOON_PERCENT, DEFAULT_SOON_PERCENT))

    @callback
    def async_add_listener(self, update: CALLBACK_TYPE) -> Callable[[], None]:
        self._listeners.append(update)
        return lambda: self._listeners.remove(update)

    def _changed(self, save: bool = True) -> None:
        if save:
            self._store.async_delay_save(lambda: self._data, SAVE_DELAY)
        self._fire_due()
        for listener in list(self._listeners):
            listener()

    def _fire_due(self) -> None:
        """A `maintenance_due` event for each item that became due soon or overdue.

        Once per item until it is done: soon is told once, overdue once (a consumable whose pace wavers around the
        threshold is not told again each time it comes back to soon). A tank or a liquid, which has no Done, can be
        told again once it is fine. An item seen for the first time is not one that became due: noted, not told.
        """
        if not self._discovered:
            return
        last: dict[str, str] = self._data["last"]
        told: dict[str, str] = self._data["told"]
        items = self.items(include_ignored=True)
        changed = False
        for item in items:
            status, key = item["status"], item["id"]
            if status == STATUS_UNAVAILABLE:
                continue  # Keeps the status it had: a device that drops off and comes back has not become due.
            previous = last.get(key)
            if previous != status:
                last[key] = status
                changed = True
            if status == STATUS_SOON and self._data["smarttub"].get(key, {}).get("snoozed"):
                # A snoozed SmartTub reminder coming up: snoozed on purpose, not news (overdue still is).
                for table in (told, self._data["notified"]):
                    if table.get(key) != status:
                        table[key] = status
                        changed = True
                continue
            if item.get("state") == "confirmed":
                if self._data["notified"].get(key) != status:
                    self._data["notified"][key] = status
                    changed = True
            elif item.get("home_connect") and status == STATUS_OK and self._data["notified"].pop(key, None):
                changed = True
            if previous is None or item.get("ignored") or item.get("state") == "confirmed":
                # New, or not tracked: noted as already told, so it is not told when it comes (back) in.
                if status in (STATUS_OVERDUE, STATUS_SOON) and told.get(key) != status:
                    told[key] = status
                    changed = True
                continue
            if told.get(key, "").startswith(DONE_MARK):
                if status == told[key].removeprefix(DONE_MARK):
                    continue  # Done, the device not updated yet (its reset is on the way): not due again.
                del told[key]
                changed = True
            if status == STATUS_OK:
                # Without a Done too, a level can come back to normal (the rain washed the panels): told the next time.
                if (item.get("state") is not None or item.get("unit") == UNIT_LEVEL) and told.pop(key, None):
                    changed = True
                continue
            if told.get(key) == STATUS_OVERDUE or (status == STATUS_SOON and told.get(key) == STATUS_SOON):
                continue
            told[key] = status
            changed = True
            self.hass.bus.async_fire(
                EVENT_DUE,
                {"item": key, "name": item["name"], "kind": item["kind"], "status": status, "previous": previous,
                 "due": item.get("due")},
            )  # fmt: skip
        present = {i["id"] for i in items}
        for table in (last, told):
            for key in [k for k in table if k not in present]:
                del table[key]
                changed = True
        if changed:
            self._store.async_delay_save(lambda: self._data, SAVE_DELAY)

    def _forget_told(self, key: str) -> None:
        """Done (or replaced): the next time it becomes due is told again.

        Marked with the status it had, not dropped: until the item shows another status (the device's sensor can take
        a moment to show its reset), that status is not a new due.
        """
        self._data["told"].pop(key, None)
        if (status := self._data["last"].get(key)) in (STATUS_OVERDUE, STATUS_SOON):
            self._data["told"][key] = DONE_MARK + status

    # ── Consumables ─────────────────────────────────────────────────────────

    @callback
    def async_discover(self) -> None:
        """Find the consumable sensors (again: devices come and go), sample them, follow their changes."""
        ignored = set(self.options.get(CONF_IGNORED) or [])
        entities, devices = er.async_get(self.hass), dr.async_get(self.hass)
        found: dict[str, dict[str, Any]] = {}
        for state in self.hass.states.async_all(("sensor", "binary_sensor")):
            info = self._consumable(state, entities, devices)
            if info is not None:
                info["ignored"] = state.entity_id in ignored
                found[state.entity_id] = info
        self._found = found
        for entity_id, info in found.items():
            if info.get("smarttub"):
                self._sync_reminder(entity_id)
            if "priority" in info:
                self._sync_event(entity_id)
        self._discovered = True
        self._follow_levels()
        self._sample()
        if self._unsub_states:
            self._unsub_states()
        # The sensors of the tasks too: what is left moves with them.
        sources = {t["source"] for t in self.tasks if t.get("unit") in SENSOR_UNITS and t.get("source")}
        self._unsub_states = async_track_state_change_event(
            self.hass, sorted(set(found) | sources), self._async_state_changed
        )
        self._changed(save=False)

    def _consumable(self, state, entities: er.EntityRegistry, devices: dr.DeviceRegistry) -> dict[str, Any] | None:
        unit = state.attributes.get("unit_of_measurement")
        if state.attributes.get("device_class") in ("battery", "signal_strength", "humidity", "temperature"):
            return None
        entry = entities.async_get(state.entity_id)
        if entry is not None and entry.platform == DOMAIN:
            return None
        if (
            entry
            and entry.platform == "smarttub"
            and entry.translation_key == "reminder"
            and state.domain == "binary_sensor"
        ):
            device = devices.async_get(entry.device_id) if entry.device_id else None
            words = _words(entry.unique_id, entry.original_name, state.attributes.get("friendly_name"))
            return {
                "smarttub": True,
                "default_days": next((d for k, d in SMARTTUB_DEFAULT_DAYS.items() if k in words), None),
                "category": "home",
                "icon": "mdi:hot-tub",
                "unit": "days",
                "source": self._source(entry),
                "device_id": entry.device_id,
                "device": (device.name_by_user or device.name) if device else None,
                "reset": None,
            }
        if (
            entry
            and entry.platform == "home_connect"
            and entry.device_id
            and state.domain == "sensor"
            and state.attributes.get("device_class") == "enum"
            and entry.translation_key in _HOME_CONNECT
        ):
            key, priority, icon = _HOME_CONNECT[entry.translation_key]
            device = devices.async_get(entry.device_id)
            return {
                "key": key,
                "priority": priority,
                "category": "home",
                "icon": icon,
                "unit": None,
                "lifetime": None,
                "source": self._source(entry),
                "device_id": entry.device_id,
                "device": (device.name_by_user or device.name) if device else None,
                "reset": None,
            }
        known = (entry.platform, entry.translation_key) if entry else None
        if known in _KNOWN_COUNTERS:
            return None
        if known in KNOWN_CONSUMABLES:
            return self._known_consumable(entry, entities, devices, unit) if unit == "%" else None
        words = _words(
            state.entity_id.split(".", 1)[1],
            state.attributes.get("friendly_name"),
            entry.translation_key if entry else None,
        )
        if any(f"_{w}" in words for w in _NEVER):
            return None
        if state.domain == "binary_sensor":
            return self._status_consumable(state, entry, entities, devices, words)
        match = next((c for c in CONSUMABLES if f"_{c[0]}_" in words or f"_{c[0]}s_" in words), None)
        if match is None:
            return None
        key, category, icon, lifetime = match
        strong = any(f"_{w}" in words for w in _STRONG)
        left = any(f"_{w}" in words for w in _LEFT)
        if key in ("sensor", "sensor_dirty") and unit not in _TIME_UNITS:
            return None  # "sensor" alone is too common a word: only a vacuum's sensors time left.
        if unit == "%":
            if not (strong or left):
                return None
        elif unit in _TIME_UNITS:
            # A duration about a consumable counts down to it, unless its name says it counts up.
            duration = state.attributes.get("device_class") == "duration" and not any(
                f"_{w}" in words for w in _COUNTS_UP
            )
            if not (left or duration):
                return None
        else:
            return None
        device = devices.async_get(entry.device_id) if entry and entry.device_id else None
        category = self._device_category(entry, entities, category, key)
        return {
            "key": key,
            "category": category,
            "icon": icon,
            "unit": unit,
            "lifetime": lifetime,
            "source": self._source(entry),
            "device": (device.name_by_user or device.name) if device else None,
            "device_id": device.id if device else None,
            "reset": self._reset_button(entry, entities, key),
        }

    def _known_consumable(
        self, entry: er.RegistryEntry, entities: er.EntityRegistry, devices: dr.DeviceRegistry, unit: str
    ) -> dict[str, Any]:
        known = (entry.platform, entry.translation_key)
        key, category, icon, wear = KNOWN_CONSUMABLES[known]
        others = er.async_entries_for_device(entities, entry.device_id) if entry.device_id else []
        reset = next(
            (
                other.entity_id
                for other in others
                if other.domain == "button"
                and other.platform == entry.platform
                and other.translation_key == KNOWN_RESETS.get(known, "")
            ),
            None,
        )
        device = devices.async_get(entry.device_id) if entry.device_id else None
        return {
            "key": key,
            "category": category,
            "icon": icon,
            "unit": unit,
            "lifetime": None,
            "wear": wear,
            "source": self._source(entry),
            "device": (device.name_by_user or device.name) if device else None,
            "device_id": device.id if device else None,
            "reset": reset,
        }

    def _status_consumable(self, state, entry, entities, devices, words: str) -> dict[str, Any] | None:
        """A tank or a liquid that only says whether it needs seeing to (on: a problem), on a device."""
        if state.attributes.get("device_class") not in ("problem", None) or entry is None or not entry.device_id:
            return None
        match = next((c for c in STATUS_CONSUMABLES if f"_{c[0]}_" in words), None)
        if match is None:
            return None
        key, icon = match
        generic = key in _GENERIC_STATUS and state.attributes.get("device_class") != "problem"
        if generic and not any(f"_{w}_" in words for w in _NEEDED):
            return None
        device = devices.async_get(entry.device_id)
        return {
            "key": key,
            "category": self._device_category(entry, entities, "home", key),
            "icon": icon,
            "unit": None,
            "lifetime": None,
            "binary": True,
            "source": self._source(entry),
            "device": (device.name_by_user or device.name) if device else None,
            "device_id": device.id if device else None,
            "reset": None,
        }

    @staticmethod
    def _device_category(entry: er.RegistryEntry | None, entities: er.EntityRegistry, default: str, key: str) -> str:
        if key in ("toner", "ink", "cartridge", "drum"):
            return "printer"
        if entry is None or entry.device_id is None:
            return default
        domains = {e.domain for e in er.async_entries_for_device(entities, entry.device_id)}
        if "vacuum" in domains:
            return "vacuum"
        if "fan" in domains or "humidifier" in domains:
            return "purifier"
        return default

    @staticmethod
    def _reset_button(entry: er.RegistryEntry | None, entities: er.EntityRegistry, key: str) -> str | None:
        """The device's own reset button for this consumable (Roborock, Xiaomi…), if any."""
        if entry is None or entry.device_id is None:
            return None
        for other in er.async_entries_for_device(entities, entry.device_id):
            words = _words(other.entity_id.split(".", 1)[1], other.original_name, other.translation_key)
            if other.domain == "button" and "_reset_" in words and f"_{key}" in words:
                return other.entity_id
        return None

    def _source(self, entry: er.RegistryEntry | None) -> str:
        if entry is None:
            return ""
        try:
            from homeassistant.loader import async_get_loaded_integration

            return async_get_loaded_integration(self.hass, entry.platform).name
        except Exception:  # noqa: BLE001 — an unknown platform only loses its pretty name
            return entry.platform.replace("_", " ").title()

    def _value(self, entity_id: str) -> float | None:
        state = self.hass.states.get(entity_id)
        try:
            return float(state.state) if state else None
        except ValueError:
            return None

    def _left(self, entity_id: str, info: dict[str, Any]) -> float | None:
        """How much is left: a wear sensor (0 % new, 100 % due) turned the other way round."""
        value = self._value(entity_id)
        if value is None or not info.get("wear"):
            return value
        # Below zero, the appliance does not follow that filter.
        return max(0.0, 100.0 - value) if value >= 0 else None

    @staticmethod
    def _name(entity_id: str, info: dict[str, Any], state) -> str:
        """The consumable's name without the words for how much is left, or used, of it."""
        name = _SUFFIX.sub("", state.name if state else entity_id).strip()
        return _USAGE_FIRST.sub(lambda m: m[1].upper(), name) if info.get("wear") else name

    def _sample(self) -> None:
        """One value a day per consumable; an increase (replaced) starts the samples again."""
        today = dt_util.now().date().isoformat()
        samples: dict[str, list[list[Any]]] = self._data["samples"]
        changed = False
        for entity_id, info in self._found.items():
            value = self._left(entity_id, info)
            if value is None:
                continue
            series = samples.setdefault(entity_id, [])
            if series and value > series[-1][1] + 0.5:
                series.clear()
                self._forget_told(entity_id)  # Replaced without Done: due again later is told again.
            if series and series[-1][0] == today:
                if series[-1][1] != value:
                    series[-1][1] = value
                    changed = True
                continue
            series.append([today, value])
            del series[:-MAX_SAMPLES]
            changed = True
        tasks = {f"task:{t['id']}": t for t in self.tasks if t.get("unit") == UNIT_USAGE}
        for key, task in tasks.items():
            changed |= self._adopt_reading(task)
            reading = self._reading(task)
            if reading is None:
                continue
            series = samples.setdefault(key, [])
            if series and reading < series[-1][1] - 0.5:
                series.clear()  # The counter went back (reset, replaced): start again.
            if series and series[-1][0] == today:
                if series[-1][1] != reading:
                    series[-1][1] = reading
                    changed = True
                continue
            series.append([today, reading])
            del series[:-MAX_SAMPLES]
            changed = True
        for entity_id in [e for e in samples if e not in self._found and e not in tasks]:
            del samples[entity_id]
            changed = True
        if changed:
            self._store.async_delay_save(lambda: self._data, SAVE_DELAY)

    def _pace(self, key: str) -> float | None:
        """How much the samples moved a day (down for a consumable, up for a counter); None until enough days."""
        series = self._data["samples"].get(key) or []
        if len(series) < 2:
            return None
        first, last = series[0], series[-1]
        days = (date.fromisoformat(last[0]) - date.fromisoformat(first[0])).days
        return (last[1] - first[1]) / days if days >= MIN_SAMPLE_DAYS else None

    def _days_left(self, entity_id: str, value: float) -> int | None:
        """Days until it runs out at the pace of the samples; None until there are enough."""
        pace = self._pace(entity_id)
        if pace is None or pace >= 0:
            return None
        return max(0, round(value / -pace))

    @callback
    def _async_state_changed(self, event: Event) -> None:
        if event.data["entity_id"] in self._found:
            if self._found[event.data["entity_id"]].get("smarttub"):
                self._sync_reminder(event.data["entity_id"])
            if "priority" in self._found[event.data["entity_id"]]:
                self._sync_event(event.data["entity_id"])
            self._changed(save=False)
            return
        self._follow_levels()
        # A counter (mileage, energy, hours run) can change every few seconds: what follows from it is worked out
        # again at most once a minute, unless that crosses a due (a status changes), which is told at once.
        if self._counter_statuses_changed():
            self._changed(save=False)
        elif self._unsub_counter is None:
            self._unsub_counter = async_call_later(self.hass, COUNTER_REFRESH, self._async_counter_refresh)

    @callback
    def _async_counter_refresh(self, _now: datetime) -> None:
        self._unsub_counter = None
        self._changed(save=False)

    def _counter_statuses_changed(self) -> bool:
        """Whether the status of a task that follows a sensor is no longer the one last told."""
        today = dt_util.now().date()
        for task in self.tasks:
            if task.get("unit") in SENSOR_UNITS:
                status = self._task_item(task, today)["status"]
                if status != STATUS_UNAVAILABLE and status != self._data["last"].get(f"task:{task['id']}"):
                    return True
        return False

    async def _async_hourly(self, _now: datetime) -> None:
        self.async_discover()

    # ── Manual tasks ────────────────────────────────────────────────────────

    @property
    def tasks(self) -> list[dict[str, Any]]:
        return self._data["tasks"]

    def save_task(self, fields: dict[str, Any]) -> dict[str, Any]:
        """Create a task, or change one (fields with its id).

        ``last_done`` None (given, not left out) is a task never done: due right away. A change of the interval,
        the last time it was done or the counter counts again from the last time it was done.
        """
        task = next((t for t in self.tasks if t["id"] == fields.get("id")), None)
        if task is None:
            task = {"id": uuid.uuid4().hex[:10], "last_done": dt_util.now().date().isoformat()}
            self.tasks.append(task)
        before = {k: task.get(k) for k in ("every", "unit", "last_done", "repeat", "source", "direction")}
        for key in ("name", "every", "unit", "category", "icon", "repeat", "source", "direction"):
            if fields.get(key) is not None:
                task[key] = fields[key]
        if "last_done" in fields:
            task["last_done"] = str(fields["last_done"]) if fields["last_done"] else None
        task.setdefault("category", "home")
        task.setdefault("icon", "mdi:wrench")
        task.setdefault("repeat", REPEAT_AFTER_DONE)
        if task.get("unit") in SENSOR_UNITS:
            task["every"] = float(task["every"]) if float(task["every"]) % 1 else int(task["every"])
        else:
            task["every"] = int(task["every"])
            for key in ("source", "counter_unit", "done_reading", "due_reading"):
                task.pop(key, None)
        if task.get("unit") == UNIT_LEVEL:
            task.setdefault("direction", DIRECTION_ABOVE)
        else:
            task.pop("direction", None)
        after = {k: task.get(k) for k in before}
        if after != before:
            self._forget_told(f"task:{task['id']}")
            self._recount(task, source_changed=after["source"] != before["source"] or after["unit"] != before["unit"])
        self._rename_device(task)
        self._store.async_delay_save(lambda: self._data, SAVE_DELAY)
        # Looks again (a counted task's counter is followed from now on) and tells everyone once.
        self.async_discover()
        return task

    def _recount(self, task: dict[str, Any], source_changed: bool) -> None:
        """Work out the next due again, from the last time it was done, with the task as it is now."""
        for key in ("due", "settling", "measure"):
            task.pop(key, None)
        if task.get("unit") == UNIT_LEVEL:
            for key in ("done_reading", "due_reading", *(("counter_unit",) if source_changed else ())):
                task.pop(key, None)
            self._adopt_unit(task)
            return
        if task.get("unit") != UNIT_USAGE:
            if task.get("last_done"):
                task["due"] = add_interval(date.fromisoformat(task["last_done"]), int(task["every"]), task["unit"])
                task["due"] = task["due"].isoformat()
            return
        if source_changed:
            # Another counter: what the old one read means nothing to it. Counted from its reading now.
            task.pop("counter_unit", None)
            task["done_reading"] = self._reading(task) if task.get("last_done") else None
        if task.get("done_reading") is not None:
            task["due_reading"] = round(task["done_reading"] + task["every"], 6)
        else:
            task.pop("due_reading", None)

    def _task_device(self, devices: dr.DeviceRegistry, task_id: str) -> dr.DeviceEntry | None:
        """A task's own device: looked up within this entry where Home Assistant can (2026.9+), by identifier before."""
        identifier = (DOMAIN, task_device_id(self.entry.entry_id, task_id))
        if hasattr(devices, "async_get_device_by_identifier"):
            return devices.async_get_device_by_identifier(identifier, self.entry.entry_id)
        return devices.async_get_device(identifiers={identifier})

    def _rename_device(self, task: dict[str, Any]) -> None:
        devices = dr.async_get(self.hass)
        device = self._task_device(devices, task["id"])
        if device is not None and device.name != task["name"]:
            devices.async_update_device(device.id, name=task["name"])

    def remove_task(self, task_id: str) -> bool:
        before = len(self.tasks)
        self._data["tasks"] = [t for t in self.tasks if t["id"] != task_id]
        self._data["notified"].pop(f"task:{task_id}", None)
        self._data["samples"].pop(f"task:{task_id}", None)
        devices = dr.async_get(self.hass)
        device = self._task_device(devices, task_id)
        if device is not None:
            # Its entities (due, next due, remaining, done) go with it.
            devices.async_remove_device(device.id)
        self._changed()
        return len(self.tasks) < before

    def task(self, task_id: str) -> dict[str, Any] | None:
        return next((t for t in self.tasks if t["id"] == task_id), None)

    # ── Counted tasks ───────────────────────────────────────────────────────

    def _reading(self, task: dict[str, Any]) -> float | None:
        """What a counted task's counter reads now, in the unit the task counts in (converted when it changed)."""
        state = self.hass.states.get(task.get("source") or "")
        if state is None:
            return None
        try:
            value = float(state.state)
        except ValueError:
            return None
        if not math.isfinite(value):
            return None
        unit, wanted = state.attributes.get("unit_of_measurement"), task.get("counter_unit")
        if wanted is None or unit == wanted:
            return value
        converter = UNIT_CONVERTERS.get(state.attributes.get("device_class"))
        if converter is None or unit not in converter.VALID_UNITS or wanted not in converter.VALID_UNITS:
            return None
        return converter.convert(value, unit, wanted)

    def _adopt_unit(self, task: dict[str, Any]) -> bool:
        """The unit a task counts in: its sensor's, the first time it answers."""
        state = self.hass.states.get(task.get("source") or "")
        unit = state.attributes.get("unit_of_measurement") if state is not None else None
        if task.get("counter_unit") is not None or not unit or self._reading(task) is None:
            return False
        task["counter_unit"] = unit
        return True

    # ── Tasks due at a level ────────────────────────────────────────────────

    @staticmethod
    def _level_left(task: dict[str, Any], reading: float) -> float:
        """How far the reading is from the level; 0 or less once reached."""
        gap = reading - task["every"] if task.get("direction") == DIRECTION_BELOW else task["every"] - reading
        return round(gap, 6)

    def _follow_levels(self) -> None:
        """The sensor of a task done went back to normal, or it is time to read it again for the history."""
        today = dt_util.now().date()
        changed = False
        for task in self.tasks:
            if task.get("unit") != UNIT_LEVEL:
                continue
            changed |= self._adopt_unit(task)
            if (reading := self._reading(task)) is None:
                continue
            if task.get("settling") and self._level_left(task, reading) > 0:
                del task["settling"]
                changed = True
            measure = task.get("measure")
            if measure and today >= date.fromisoformat(measure["on"]):
                record = next((r for r in self.history if r["time"] == measure["time"]), None)
                if record is not None and record["item"] == f"task:{task['id']}":
                    record["after"] = reading
                del task["measure"]
                changed = True
        if changed:
            self._store.async_delay_save(lambda: self._data, SAVE_DELAY)

    def _at_level(self, task: dict[str, Any], today: date) -> dict[str, Any]:
        """A task due when its sensor reaches a level: soon when it comes close, a share of the level away."""
        reading = self._reading(task)
        out: dict[str, Any] = {"counter": task.get("source"), "counter_unit": task.get("counter_unit"),
                               "reading": reading, "direction": task.get("direction", DIRECTION_ABOVE),
                               "never": False, "due": None, "days_left": None}  # fmt: skip
        if reading is None:
            return out | {"status": STATUS_UNAVAILABLE}
        left = self._level_left(task, reading)
        settling = task.get("settling")
        if settling and (today - date.fromisoformat(settling)).days < SETTLE_DAYS:
            return out | {"status": STATUS_OK}
        if left <= 0:
            return out | {"status": STATUS_OVERDUE, "due": today.isoformat(), "days_left": 0}
        close = left <= abs(task["every"]) * self.soon_percent / 100
        return out | {"status": STATUS_SOON if close else STATUS_OK}

    def _adopt_reading(self, task: dict[str, Any]) -> bool:
        """Keep the counter's unit at its first reading, and count from the first reading a task done got."""
        changed = self._adopt_unit(task)
        if task.get("last_done") and task.get("done_reading") is None and (reading := self._reading(task)) is not None:
            task["done_reading"] = reading
            task["due_reading"] = round(reading + task["every"], 6)
            changed = True
        return changed

    def counters(self) -> list[dict[str, Any]]:
        """The sensors a task can count with: those that count up (hours run, km driven, cycles…), for the panel."""
        out = []
        for state in self.hass.states.async_all("sensor"):
            counts_up = state.attributes.get("state_class") in ("total", "total_increasing")
            if not (counts_up or state.attributes.get("device_class") in ("distance", "duration")):
                continue
            try:
                float(state.state)
            except ValueError:
                continue
            out.append({"entity_id": state.entity_id, "name": state.name,
                        "unit": state.attributes.get("unit_of_measurement")})  # fmt: skip
        return sorted(out, key=lambda c: c["name"].lower())

    # ── Items ───────────────────────────────────────────────────────────────

    def _sync_event(self, entity_id: str) -> None:
        """Remember outstanding events, including acknowledgements, across integration restarts."""
        active = self._data["home_connect"]
        state = self.hass.states.get(entity_id)
        if not state or state.state not in ("present", "confirmed", "off"):
            self._synced.discard(entity_id)
            self._first_off.pop(entity_id, None)
            return
        if (
            state.state == "off"
            and entity_id in active
            and entity_id not in self._synced
            and self._first_off.setdefault(entity_id, state.last_reported) == state.last_reported
        ):
            return
        self._first_off.pop(entity_id, None)
        self._synced.add(entity_id)
        if state.state == "off":
            if not active.pop(entity_id, None):
                return
        elif active.get(entity_id) == state.state:
            return
        else:
            active[entity_id] = state.state
        self._store.async_delay_save(lambda: self._data, SAVE_DELAY)

    def _event_items(self, groups: dict[tuple[str, str], list[str]]) -> list[dict[str, Any]]:
        """Keep a stable item id per need, with the most urgent sensor's name and entity."""
        rows = {}
        for group, ids in groups.items():
            enabled = [e for e in ids if not self._found[e]["ignored"]] or ids
            candidates = []
            for entity_id in enabled:
                state = self.hass.states.get(entity_id)
                value = state.state if state else None
                if entity_id in self._first_off or value not in ("off", "confirmed", "present"):
                    value = "unavailable"
                priority = self._found[entity_id]["priority"]
                rank = priority if value in ("present", "confirmed") else 0 if value == "unavailable" else -1
                candidates.append((rank, value == "present", entity_id, value))
            rank, _, source, value = max(candidates)
            info = self._found[source]
            state = self.hass.states.get(source)
            item = self._unavailable_item(source, info, state)
            item.update(id=min(ids), home_connect=True, state=value)
            if value != "unavailable":
                item["status"] = STATUS_OK if rank < 0 else STATUS_SOON if rank == 1 else STATUS_OVERDUE
                if state:
                    item.update(name=state.name, **_device_of(state.name, info))
                if value == "present":
                    item["state"] = "problem"
            rows[group] = item
        # A combined reminder covers both jobs. Otherwise keep independent care and filter needs.
        for device, key in list(rows):
            if key != "combined":
                continue
            combined = rows[device, key]
            if not combined["ignored"] and combined["status"] == STATUS_OVERDUE:
                rows.pop((device, "care"), None)
                rows.pop((device, "filter"), None)
            elif (device, "care") in rows or (device, "filter") in rows:
                del rows[device, key]
        return list(rows.values())

    def items(self, include_ignored: bool = False) -> list[dict[str, Any]]:
        """Every tracked item, most urgent first."""
        today = dt_util.now().date()
        out = [self._task_item(t, today) for t in self.tasks]
        groups: dict[tuple[str, str], list[str]] = {}
        for entity_id, info in self._found.items():
            if "priority" in info:
                groups.setdefault((info["device_id"], info["key"]), []).append(entity_id)
                continue
            if info["ignored"] and not include_ignored:
                continue
            item = self._consumable_item(entity_id, info, today)
            if item is not None:
                out.append(item)
        out.extend(i for i in self._event_items(groups) if include_ignored or not i["ignored"])
        rank = {s: i for i, s in enumerate((*STATUSES, STATUS_UNAVAILABLE))}
        return sorted(out, key=lambda i: (rank[i["status"]], i["days_left"] if i["days_left"] is not None else 10**6))

    def item(self, item_id: str) -> dict[str, Any] | None:
        """One item (a task's entities ask for theirs at each change)."""
        if item_id.startswith("task:"):
            task = self.task(item_id.removeprefix("task:"))
            return self._task_item(task, dt_util.now().date()) if task else None
        return next((i for i in self.items(include_ignored=True) if i["id"] == item_id), None)

    def _task_item(self, task: dict[str, Any], today: date) -> dict[str, Any]:
        item = {
            "id": f"task:{task['id']}",
            "kind": KIND_TASK,
            "name": task["name"],
            "category": task.get("category", "home"),
            "icon": task.get("icon", "mdi:wrench"),
            "source": "",
            "every": task["every"],
            "unit": task["unit"],
            "repeat": task.get("repeat", REPEAT_AFTER_DONE),
            "last_done": task.get("last_done"),
            "never": not task.get("last_done"),
            "percent": None,
            "value": None,
            "can_reset": False,
        }
        if task["unit"] == UNIT_USAGE:
            return item | self._counted(task, today)
        if task["unit"] == UNIT_LEVEL:
            return item | self._at_level(task, today)
        due = task_due(task) or today
        days = (due - today).days
        never = item["never"]
        status = STATUS_OVERDUE if days < 0 or never else STATUS_SOON if days <= self.soon_days else STATUS_OK
        return item | {"due": due.isoformat(), "days_left": days, "status": status}

    def _counted(self, task: dict[str, Any], today: date) -> dict[str, Any]:
        """A task counted by a sensor: what is left to count, and when it should be reached at the current pace."""
        reading = self._reading(task)
        out: dict[str, Any] = {"counter": task.get("source"), "counter_unit": task.get("counter_unit"),
                               "reading": reading, "remaining": None, "due": None, "days_left": None}  # fmt: skip
        if reading is None:
            return out | {"status": STATUS_UNAVAILABLE}
        if not task.get("last_done"):
            return out | {"status": STATUS_OVERDUE, "due": today.isoformat(), "days_left": 0}
        due = task.get("due_reading")
        if due is None:
            due = round(
                (task.get("done_reading") if task.get("done_reading") is not None else reading) + task["every"], 6
            )
        remaining = round(due - reading, 6)
        percent = max(0.0, min(100.0, remaining / task["every"] * 100)) if task["every"] else 0.0
        days = self._days_to(f"task:{task['id']}", remaining)
        low = percent <= self.soon_percent or (days is not None and days <= self.soon_days)
        status = STATUS_OVERDUE if remaining <= 0 else STATUS_SOON if low else STATUS_OK
        return out | {
            "remaining": int(remaining) if remaining == int(remaining) else remaining,
            "percent": round(percent),
            "days_left": days,
            "due": (today + timedelta(days=days)).isoformat() if days is not None else None,
            "status": status,
        }

    def _days_to(self, key: str, remaining: float) -> int | None:
        """Days until a counter has counted ``remaining`` more, at the pace of its samples; None until enough."""
        if remaining <= 0:
            return 0
        pace = self._pace(key)
        return math.ceil(remaining / pace) if pace is not None and pace > 0 else None

    def _consumable_item(self, entity_id: str, info: dict[str, Any], today: date) -> dict[str, Any] | None:
        if info.get("smarttub"):
            return self._reminder_item(entity_id, info, today)
        if info.get("binary"):
            return self._status_item(entity_id, info)
        value = self._left(entity_id, info)
        state = self.hass.states.get(entity_id)
        if value is None:
            return self._unavailable_item(entity_id, info, state)
        unit = info["unit"]
        if unit == "%":
            percent: float | None = value
            hours = None
        else:
            hours = value * _TIME_UNITS[unit]
            percent = min(100.0, hours / info["lifetime"] * 100) if info["lifetime"] else None
        days = self._days_left(entity_id, value)
        empty = value <= 0
        low = (percent is not None and percent <= self.soon_percent) or (days is not None and days <= self.soon_days)
        status = STATUS_OVERDUE if empty else STATUS_SOON if low else STATUS_OK
        name = self._name(entity_id, info, state)
        return {
            "id": entity_id,
            "kind": KIND_CONSUMABLE,
            "name": name,
            **_device_of(name, info),
            "category": info["category"],
            "icon": info["icon"],
            "source": info["source"],
            "entity_id": entity_id,
            "unit": unit,
            "value": value,
            "hours": round(hours) if hours is not None else None,
            "percent": round(percent) if percent is not None else None,
            "days_left": days,
            "due": (today + timedelta(days=days)).isoformat() if days is not None else None,
            "status": status,
            "can_reset": info["reset"] is not None,
            "ignored": info["ignored"],
        }

    def _unavailable_item(self, entity_id: str, info: dict[str, Any], state) -> dict[str, Any]:
        """A consumable whose sensor is unavailable (or not a number for now): kept in the list, greyed out."""
        name = self._name(entity_id, info, state)
        # The last reading kept: no reading is not an empty consumable.
        seen = None
        if series := self._data["samples"].get(entity_id):
            day, value = series[-1]
            unit = info.get("unit")
            hours = value * _TIME_UNITS[unit] if unit in _TIME_UNITS else None
            lifetime = info.get("lifetime")
            percent = (
                value if unit == "%" else min(100.0, hours / lifetime * 100) if hours is not None and lifetime else None
            )
            seen = {"date": day, "percent": round(percent) if percent is not None else None}
        return {
            "id": entity_id, "kind": KIND_CONSUMABLE, "category": info["category"], "icon": info["icon"],
            "name": name, "source": info["source"], "entity_id": entity_id, "unit": info.get("unit"),
            "value": None, "hours": None, "percent": None,
            "days_left": None, "due": None, "status": STATUS_UNAVAILABLE, "can_reset": info.get("reset") is not None,
            "ignored": info["ignored"], "seen": seen, **_device_of(name, info),
        }  # fmt: skip

    @staticmethod
    def _reminder_days(state) -> tuple[int | None, str | None]:
        """Only a measured whole day count can establish a date. Zero means due today."""
        if state is None or state.state not in ("on", "off"):
            return None, "unavailable"
        if "days" not in state.attributes:
            return None, "missing"
        raw = state.attributes["days"]
        try:
            days = float(raw)
        except (ValueError, TypeError, OverflowError):
            return None, "invalid"
        if isinstance(raw, bool) or not days.is_integer() or not 0 <= days <= 36500:
            return None, "invalid"
        return int(days), None

    def _sync_reminder(self, entity_id: str) -> None:
        """Keep the original deadline on rediscovery, restart or unrelated attribute changes."""
        state = self.hass.states.get(entity_id)
        days, _ = self._reminder_days(state)
        anchors = self._data["smarttub"]
        previous = anchors.get(entity_id, {})
        if days is None or state is None or previous.get("days") == days:
            return
        due = dt_util.as_local(state.last_updated).date() + timedelta(days=days)
        # The count it starts a new cycle from (it went up: reset in SmartTub or here): offered for the next reset.
        # A snooze also sends the count up, without a new cycle: the one asked here, or one SmartTub says is snoozed.
        period = previous.get("period")
        snoozed = previous.get("snoozed_to") == days or state.attributes.get("snoozed") is True
        went_up = previous.get("days") is not None and days > previous["days"]
        if went_up and not snoozed:
            period = days
        anchors[entity_id] = {"days": days, "due": due.isoformat(), "period": period}
        # Snoozed: until a new cycle, the countdown is one asked for — its "soon" is no news (see _fire_due).
        if snoozed or (previous.get("snoozed") and not went_up):
            anchors[entity_id]["snoozed"] = True
        if previous.get("snoozed_to") is not None and previous["snoozed_to"] != days:
            anchors[entity_id]["snoozed_to"] = previous["snoozed_to"]  # Still on its way.
        if went_up and not snoozed and entity_id not in self._asking:
            # A reset that was not confirmed in time, then a new cycle: added to its record, which keeps what it said.
            record = self._last_reset(entity_id)
            if record and record["reset"] == RESET_UNCONFIRMED and "seen" not in record:
                record["seen"] = {"time": dt_util.now().isoformat(), "days": days}
        if went_up:
            # A new countdown (reset or snoozed, here or in the SmartTub app): its next due is told again.
            self._data["told"].pop(entity_id, None)
            self._data["notified"].pop(entity_id, None)
        self._store.async_delay_save(lambda: self._data, SAVE_DELAY)

    def _last_reset(self, entity_id: str) -> dict[str, Any] | None:
        """The last record of a SmartTub reminder, with what became of its reset."""
        return next((h for h in self.history if h["item"] == entity_id and h.get("reset")), None)

    def _asked(self, entity_id: str, days: int | None, today: date) -> dict[str, Any] | None:
        """The reset sent and never confirmed, while the count is lower than it would have left it; else None."""
        record = self._last_reset(entity_id)
        if not record or record["reset"] != RESET_UNCONFIRMED or "seen" in record:
            return None
        sent = dt_util.as_local(datetime.fromisoformat(record["time"])).date()
        if days is not None and days >= record["reset_days"] - (today - sent).days - 1:
            return None  # Taken after all: a day of margin for the spa's own clock.
        return {"days": record["reset_days"], "time": record["time"]}

    def _reminder_item(self, entity_id: str, info: dict[str, Any], today: date) -> dict[str, Any]:
        state = self.hass.states.get(entity_id)
        days, reason = self._reminder_days(state)
        anchor = self._data["smarttub"].get(entity_id)
        period = (anchor or {}).get("period")
        item = self._unavailable_item(entity_id, info, state) | {
            # Done here does not reset the spa's own reminder: SmartTub's action does (when it is there), or its app.
            "reset_service": self.hass.services.has_service("smarttub", "reset_reminder"),
            "snooze_service": self.hass.services.has_service("smarttub", "snooze_reminder"),
            "reset_days": period
            if period and SMARTTUB_RESET_MIN <= period <= SMARTTUB_RESET_MAX
            else info.get("default_days"),
            # Asked for already, without an answer: the panel and the card say so before sending another one.
            "asked": self._asked(entity_id, days, today),
            # The main button, chosen in the panel: done here only, or (None) the one that also resets SmartTub.
            "reset_main": "here" if self.options.get(CONF_SMARTTUB_MAIN) == "here" else None,
        }
        if reason or not anchor or anchor.get("days") != days:
            return item | {"reading_error": reason or "unavailable"}
        left = (date.fromisoformat(anchor["due"]) - today).days
        return item | {
            "value": days,
            "days_left": left,
            "due": anchor["due"],
            "status": STATUS_OVERDUE if left <= 0 else STATUS_SOON if left <= self.soon_days else STATUS_OK,
        }

    def _status_item(self, entity_id: str, info: dict[str, Any]) -> dict[str, Any] | None:
        """A tank or a liquid: overdue while its problem sensor is on, up to date otherwise."""
        state = self.hass.states.get(entity_id)
        if state is None or state.state not in ("on", "off"):
            return self._unavailable_item(entity_id, info, state)
        problem = state.state == "on"
        return {
            "id": entity_id,
            "kind": KIND_CONSUMABLE,
            "name": state.name,
            **_device_of(state.name, info),
            "category": info["category"],
            "icon": info["icon"],
            "source": info["source"],
            "entity_id": entity_id,
            "unit": None,
            "value": None,
            "hours": None,
            "percent": None,
            "days_left": None,
            "due": None,
            "state": "problem" if problem else "ok",
            "status": STATUS_OVERDUE if problem else STATUS_OK,
            "can_reset": False,
            "ignored": info["ignored"],
        }

    def counts(self, items: list[dict[str, Any]] | None = None) -> dict[str, int]:
        items = self.items() if items is None else items
        month = dt_util.now().strftime("%Y-%m")
        counts = {s: sum(i["status"] == s for i in items) for s in STATUSES}
        counts[STATUS_UNAVAILABLE] = sum(i["status"] == STATUS_UNAVAILABLE for i in items)
        counts["tracked"] = len(items)
        counts["done_month"] = sum(h["time"][:7] == month for h in self._data["history"])
        return counts

    def summary(self, limit: int = 20) -> dict[str, Any]:
        """What the card shows (and the sensors' attributes carry)."""
        items = self.items()
        keep = ("id", "kind", "name", "category", "icon", "source", "percent", "hours", "days_left", "due", "status")
        keep += ("every", "unit", "can_reset", "state", "never", "remaining", "counter_unit")
        keep += ("reset_service", "snooze_service", "reset_days", "asked", "reset_main")
        return {"counts": self.counts(items), "items": [{k: i.get(k) for k in keep} for i in items[:limit]]}

    @property
    def history(self) -> list[dict[str, Any]]:
        return self._data["history"]

    # ── Done ────────────────────────────────────────────────────────────────

    async def async_done(
        self, item_id: str, by: str | None = None, day: date | None = None, reset_days: int | None = None
    ) -> dict[str, Any]:
        """A task done, or a consumable replaced (the device's reset button pressed when it has one).

        ``day``: done on a day gone by (forgot to press Done). The task counts from that day, whatever its rhythm.
        ``reset_days``: a SmartTub reminder, also reset in SmartTub to that many days; recorded once SmartTub took
        it (the record's ``reset`` says whether the spa confirmed it in time), nothing recorded if it refused.
        """
        now = dt_util.now()
        if day is not None and day > now.date():
            raise ValueError("future")
        when = now if day is None or day == now.date() else dt_util.start_of_local_day(day)
        reset = None
        if reset_days is not None and not self._found.get(item_id, {}).get("smarttub"):
            known = item_id in self._found or (item_id.startswith("task:") and self.task(item_id[5:]) is not None)
            if not known:
                raise KeyError(item_id)
            raise ResetError("reset_not_supported")
        if item_id.startswith("task:"):
            task = self.task(item_id.removeprefix("task:"))
            if task is None:
                raise KeyError(item_id)
            self._task_done(task, when.date(), late=day is not None and day != now.date())
            name, kind = task["name"], KIND_TASK
        else:
            info = self._found.get(item_id)
            if info is None:
                raise KeyError(item_id)
            if item_id in self._asking:
                raise ResetError("reset_in_progress")
            if info["reset"]:
                try:
                    await self.hass.services.async_call("button", "press", {"entity_id": info["reset"]}, blocking=True)
                except (HomeAssistantError, vol.Invalid) as err:
                    # Not replaced as far as the device knows: nothing recorded, the error said.
                    raise ResetError("reset_button_failed", str(err)) from err
            if info.get("smarttub"):
                reset = RESET_IN_APP
                if reset_days is not None:
                    confirmed = await self._async_reset_reminder(item_id, reset_days)
                    reset = RESET_CONFIRMED if confirmed else RESET_UNCONFIRMED
            self._data["samples"].pop(item_id, None)
            state = self.hass.states.get(item_id)
            name, kind = _SUFFIX.sub("", state.name if state else item_id).strip(), KIND_CONSUMABLE
        info = self._found.get(item_id, {})
        # Done here alone leaves the device's own alert on (a SmartTub reminder to confirm in its app, a status sensor,
        # a Home Connect alert): not reminded again while it stays so — once fine, a new alert is reminded.
        if reset != RESET_IN_APP and not info.get("binary") and "priority" not in info:
            self._data["notified"].pop(item_id, None)
        self._forget_told(item_id)
        record = {"time": when.isoformat(), "item": item_id, "name": name, "kind": kind, "by": by}
        if reset:
            record["reset"] = reset
            if reset_days is not None:
                record["reset_days"] = reset_days
        if kind == KIND_TASK:
            self._measure(self.task(item_id.removeprefix("task:")), record, when.date() == now.date())
        self.history.insert(0, record)
        # By the moment, not the text: times on either side of a clock change carry another UTC offset.
        self.history.sort(key=lambda r: datetime.fromisoformat(r["time"]), reverse=True)
        del self.history[MAX_HISTORY:]
        self.hass.bus.async_fire(EVENT_DONE, record)
        self._changed()
        return record

    async def async_snooze(self, item_id: str, days: int) -> dict[str, Any]:
        """Snooze a SmartTub reminder for ``days``: due again then; not done, so nothing goes into the history.

        ``confirmed``: whether the spa reported the new count in time.
        """
        info = self._found.get(item_id)
        if info is None:
            raise KeyError(item_id)
        if not info.get("smarttub") or not SMARTTUB_SNOOZE_MIN <= days <= SMARTTUB_SNOOZE_MAX:
            raise ResetError("snooze_not_supported")
        if item_id in self._asking:
            raise ResetError("reset_in_progress")
        anchor = self._data["smarttub"].setdefault(item_id, {})
        anchor["snoozed_to"] = days
        try:
            confirmed = await self._async_reset_reminder(item_id, days, "snooze")
        except ResetError:
            anchor.pop("snoozed_to", None)
            raise
        # Its new count, whenever the spa reports it, is a snooze (see _sync_reminder and _fire_due): a short one lands
        # in soon without telling it; it is told again once overdue.
        self._changed()
        return {"item": item_id, "days": days, "confirmed": confirmed}

    async def _async_reset_reminder(self, entity_id: str, days: int, action: str = "reset") -> bool:
        """Reset (or snooze) a SmartTub reminder to ``days``: True once the spa reports that count, else False.

        SmartTub's reset and snooze both set the days left (a reset also starts a new cycle).
        """
        if action == "reset" and not SMARTTUB_RESET_MIN <= days <= SMARTTUB_RESET_MAX:
            raise ResetError("reset_not_supported")
        if not self.hass.services.has_service("smarttub", f"{action}_reminder"):
            raise ResetError(f"{action}_unavailable")
        reported = asyncio.Event()
        before = self.hass.states.get(entity_id)

        def check() -> bool:
            # A state written after the call (a new one: an unchanged report keeps the same): a count that was
            # already there before proves nothing.
            state = self.hass.states.get(entity_id)
            return state is not before and self._reminder_days(state)[0] == days

        @callback
        def changed(_event: Event) -> None:
            if check():
                reported.set()

        unsub = async_track_state_change_event(self.hass, [entity_id], changed)
        self._asking.add(entity_id)
        try:
            try:
                await self.hass.services.async_call(
                    "smarttub", f"{action}_reminder", {"entity_id": entity_id, "days": days}, blocking=True
                )
            except (HomeAssistantError, vol.Invalid) as err:
                raise ResetError(f"{action}_failed", str(err)) from err
            if check():
                return True
            return await _reported(reported, SMARTTUB_CONFIRM_TIMEOUT)
        finally:
            unsub()
            self._asking.discard(entity_id)

    def _measure(self, task: dict[str, Any], record: dict[str, Any], now: bool) -> None:
        """What the sensor of a level read when done, in its record; read again some days later (_follow_levels)."""
        task.pop("measure", None)
        if task["unit"] != UNIT_LEVEL or not now or (reading := self._reading(task)) is None:
            return
        record["before"], record["unit"] = reading, task.get("counter_unit")
        later = dt_util.now().date() + timedelta(days=MEASURE_DAYS)
        task["measure"] = {"time": record["time"], "on": later.isoformat()}

    def _task_done(self, task: dict[str, Any], day: date, late: bool) -> None:
        """The next due of a task done on ``day``: from that day, or the next round on a steady rhythm."""
        steady = task.get("repeat") == REPEAT_EVERY and task.get("last_done") and not late
        # A second press the same day (a counter: at the same reading) changes nothing.
        again = steady and task.get("last_done") == day.isoformat()
        if task["unit"] == UNIT_LEVEL:
            reading = self._reading(task)
            if reading is None or self._level_left(task, reading) <= 0:
                task["settling"] = day.isoformat()
        elif task["unit"] == UNIT_USAGE:
            self._adopt_reading(task)
            reading = self._reading(task)
            due = task.get("due_reading")
            again = steady and reading is not None and task.get("done_reading") == reading
            if again:
                pass
            elif reading is None:
                task["done_reading"] = task["due_reading"] = None  # Counted from its next reading.
            elif steady and due is not None:
                task["due_reading"] = next_reading(due, task["every"], reading)
                task["done_reading"] = reading
            else:
                task["done_reading"] = reading
                task["due_reading"] = round(reading + task["every"], 6)
        elif not again:
            due = task_due(task)
            if steady and due is not None:
                task["due"] = next_round(due, int(task["every"]), task["unit"], day).isoformat()
            else:
                task["due"] = add_interval(day, int(task["every"]), task["unit"]).isoformat()
        task["last_done"] = day.isoformat()

    # ── Warranties ──────────────────────────────────────────────────────────

    def warranties(self) -> list[dict[str, Any]]:
        """Every warranty: ending soon first, then under warranty by end date, then the ones over, the latest first."""
        today = dt_util.now().date()
        out = [
            warranty_item(w, add_interval(date.fromisoformat(w["bought"]), w["months"], "months"), today)
            for w in self._data["warranties"]
        ]
        return sorted(out, key=lambda w: (w["days_left"] < 0, abs(w["days_left"]), w["name"].casefold()))

    def warranty(self, warranty_id: str) -> dict[str, Any] | None:
        return next((w for w in self._data["warranties"] if w["id"] == warranty_id), None)

    def save_warranty(self, fields: dict[str, Any]) -> dict[str, Any]:
        """Add a warranty, or change the one with the same id (its files are kept)."""
        known = self.warranty(fields["id"]) if fields.get("id") else None
        if known is None:
            warranty = {**fields, "id": uuid.uuid4().hex[:12]}
            self._data["warranties"].append(warranty)
        else:
            warranty = known
            # A new end: reminded again in its time.
            if any(known[k] != fields[k] for k in ("bought", "months", "remind")):
                known.pop("snoozed", None)
                self._data["notified"].pop(f"warranty:{known['id']}", None)
            known.update({k: v for k, v in fields.items() if k != "id"})
        self._changed()
        return warranty

    async def async_remove_warranty(self, warranty_id: str) -> bool:
        warranty = self.warranty(warranty_id)
        if warranty is None:
            return False
        await self.async_drop_files(warranty_id, list(warranty.get("files", {})))
        self._data["warranties"].remove(warranty)
        self._data["notified"].pop(f"warranty:{warranty_id}", None)
        self._changed()
        return True

    def snooze_warranty(self, warranty_id: str, days: int) -> str | None:
        """Out of the way until then, and reminded again that day."""
        if (warranty := self.warranty(warranty_id)) is None:
            return None
        warranty["snoozed"] = snooze_day(days)
        self._data["notified"].pop(f"warranty:{warranty_id}", None)
        self._changed()
        return warranty["snoozed"]

    async def async_keep_file(self, warranty_id: str, document: str, suffix: str, content: bytes) -> None:
        """Keep an invoice or a manual, in place of the one before."""
        warranty = self.warranty(warranty_id)
        if warranty is None:
            return
        before = warranty.get("files", {}).get(document)
        await self.hass.async_add_executor_job(write_file, file_path(self.hass, warranty_id, document, suffix), content)
        if before and before != suffix:
            await self.hass.async_add_executor_job(remove_files, [file_path(self.hass, warranty_id, document, before)])
        warranty.setdefault("files", {})[document] = suffix
        self._changed()

    async def async_drop_files(self, warranty_id: str, documents: list[str]) -> None:
        files = (self.warranty(warranty_id) or {}).get("files", {})
        paths = [file_path(self.hass, warranty_id, d, files.pop(d)) for d in documents if d in files]
        if paths:
            await self.hass.async_add_executor_job(remove_files, paths)
            self._changed()

    async def async_remove_storage(self) -> None:
        """The integration removed: the files kept with the warranties go, and the stored data with them."""
        stored = await self._store.async_load() or {}
        paths = [
            file_path(self.hass, w["id"], document, suffix)
            for w in stored.get("warranties", [])
            for document, suffix in w.get("files", {}).items()
        ]
        if paths:
            await self.hass.async_add_executor_job(remove_files, paths)
        await self._store.async_remove()

    # ── Reminders ───────────────────────────────────────────────────────────

    async def _async_remind(self, _now: datetime | None = None) -> int:
        """Once a day: tell about what became overdue or soon since the last time (each item once per status)."""
        service = self.options.get(CONF_NOTIFY_SERVICE)
        notified: dict[str, str] = self._data["notified"]
        items = self.items()
        fresh = [
            i
            for i in items
            if i["status"] in (STATUS_OVERDUE, STATUS_SOON)
            and i.get("state") != "confirmed"
            and notified.get(i["id"]) != i["status"]
        ]
        for item in items:
            if item["status"] == STATUS_OK:
                notified.pop(item["id"], None)
        ending = [w for w in self.warranties() if w["status"] == STATUS_SOON and not w["snoozed"]]
        ending = [w for w in ending if notified.get(f"warranty:{w['id']}") != w["end"]]
        if not (fresh or ending) or not service:
            return 0
        lines = [f"• {i['name']} — {text(self.hass, i['status'])}" for i in fresh[:8]]
        lines += [f"• {w['name']} — {text(self.hass, 'warranty', day=w['end'])}" for w in ending[:8]]
        message = "\n".join(lines)
        title = text(self.hass, "title", n=len(fresh) + len(ending))
        domain, _, name = str(service).partition(".")
        if not self.hass.services.has_service(domain, name):
            _LOGGER.warning("Maintenance: %s is not an action", service)
            return 0
        payload: dict[str, Any] = {"message": message, "title": title}
        if domain == "notify_hub":
            payload |= {"priority": "info", "topic": "maintenance", "source": "Maintenance"}
        else:
            payload["data"] = {"url": f"/{PANEL_URL}", "clickAction": f"/{PANEL_URL}", "tag": "maintenance"}
        try:
            await self.hass.services.async_call(domain, name, payload, blocking=True)
        except (HomeAssistantError, vol.Invalid) as err:
            # Not marked as sent: tried again at the next reminder.
            _LOGGER.warning("Maintenance: the reminder through %s failed: %s", service, err)
            return 0
        for item in fresh:
            notified[item["id"]] = item["status"]
        for warranty in ending:
            notified[f"warranty:{warranty['id']}"] = warranty["end"]
        self._store.async_delay_save(lambda: self._data, SAVE_DELAY)
        return len(fresh) + len(ending)

    async def async_remind_now(self) -> int:
        return await self._async_remind()

    def notify_services(self) -> list[str]:
        services = self.hass.services.async_services()
        out = [f"notify.{n}" for n in services.get("notify", {})]
        if "send" in services.get("notify_hub", {}):
            out.insert(0, "notify_hub.send")
        return sorted(out, key=lambda s: (not s.startswith("notify_hub"), s))

    def found(self) -> list[dict[str, Any]]:
        """Every consumable sensor found, ignored or not, for the settings."""
        return [
            {"entity_id": e, "name": self.hass.states.get(e).name if self.hass.states.get(e) else e, **i}
            for e, i in self._found.items()
        ]
