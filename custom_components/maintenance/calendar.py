"""Calendar: the due dates of the manual tasks (and their next occurrences), the estimated end of
the consumables, and the end of the warranties."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import KIND_TASK, SENSOR_UNITS
from .sensor import device_info
from .strings import text
from .tracker import MaintenanceTracker, add_interval

MAX_OCCURRENCES = 60


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([MaintenanceCalendar(entry.runtime_data)])


class MaintenanceCalendar(CalendarEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "due"

    def __init__(self, tracker: MaintenanceTracker) -> None:
        self.tracker = tracker
        self._attr_unique_id = f"{tracker.entry.entry_id}_calendar"
        self._attr_device_info = device_info(tracker)

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.tracker.async_add_listener(self._update))

    @callback
    def _update(self) -> None:
        self.async_write_ha_state()

    def _events(self, start: date, end: date) -> list[CalendarEvent]:
        events: list[CalendarEvent] = []
        for item in self.tracker.items():
            if not item.get("due"):
                continue
            first = day = date.fromisoformat(item["due"])
            for rounds in range(1, MAX_OCCURRENCES + 1):
                if day >= end:
                    break
                if day >= start:
                    events.append(
                        CalendarEvent(start=day, end=day + timedelta(days=1), summary=item["name"], uid=item["id"])
                    )
                # A consumable, or a task that follows a sensor: one estimated date, no rounds to come.
                if item["kind"] != KIND_TASK or item["unit"] in SENSOR_UNITS:
                    break
                # Counted from the first each time: due on the 31st, the next ones stay on the 31st (or the last).
                day = add_interval(first, rounds * item["every"], item["unit"])
        ends = ((w, date.fromisoformat(w["end"])) for w in self.tracker.warranties())
        events.extend(self._warranty_event(w, day) for w, day in ends if start <= day < end)
        return sorted(events, key=lambda e: e.start)

    def _warranty_event(self, warranty: dict[str, Any], day: date) -> CalendarEvent:
        summary = f"{warranty['name']} — {text(self.tracker.hass, 'warranty', day=warranty['end'])}"
        return CalendarEvent(start=day, end=day + timedelta(days=1), summary=summary, uid=f"warranty:{warranty['id']}")

    @property
    def event(self) -> CalendarEvent | None:
        today = dt_util.now().date()
        # An overdue task shows today, so the calendar's state says there is something to do.
        upcoming = []
        for item in self.tracker.items():
            if item.get("due"):
                day = max(date.fromisoformat(item["due"]), today)
                upcoming.append(CalendarEvent(start=day, end=day + timedelta(days=1), summary=item["name"]))
        return min(upcoming, key=lambda e: e.start, default=None)

    async def async_get_events(self, hass: HomeAssistant, start_date: datetime, end_date: datetime) -> list:
        return self._events(dt_util.as_local(start_date).date(), dt_util.as_local(end_date).date() + timedelta(days=1))
