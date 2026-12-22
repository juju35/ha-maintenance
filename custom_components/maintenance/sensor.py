"""Sensors: items overdue (the card's and the sidebar badge's source), due soon, tracked, and warranties ending soon."""

from __future__ import annotations

from datetime import date
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, STATUS_SOON, TITLE, UNIT_USAGE
from .task_entities import TaskEntity, async_follow_tasks
from .tracker import MaintenanceTracker

KEYS = ("overdue", "soon", "tracked", "warranties")


def device_info(tracker: MaintenanceTracker) -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, tracker.entry.entry_id)},
        name=TITLE,
        manufacturer="juju35",
        entry_type=DeviceEntryType.SERVICE,
    )


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback) -> None:
    tracker: MaintenanceTracker = entry.runtime_data
    async_add_entities(MaintenanceSensor(tracker, key) for key in KEYS)
    async_follow_tasks(tracker, async_add_entities, _task_sensors)


def _task_sensors(tracker: MaintenanceTracker, task: dict[str, Any]):
    yield "next_due", lambda: TaskNextDue(tracker, task, "next_due")
    if task.get("unit") == UNIT_USAGE:
        yield "remaining", lambda: TaskRemaining(tracker, task, "remaining")


class TaskNextDue(TaskEntity, SensorEntity):
    """The day a task is due (a counted task: the day it should be, at the counter's pace; unknown until known)."""

    _attr_device_class = SensorDeviceClass.DATE

    @property
    def native_value(self) -> date | None:
        item = self.item
        return date.fromisoformat(item["due"]) if item and item.get("due") else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        item = self.item
        return {"last_done": item["last_done"], "status": item["status"]} if item else None


class TaskRemaining(TaskEntity, SensorEntity):
    """What a counted task's counter still has to count, in its unit; below 0 once overdue."""

    @property
    def native_value(self) -> float | None:
        item = self.item
        return item.get("remaining") if item else None

    @property
    def native_unit_of_measurement(self) -> str | None:
        task = self.tracker.task(self.task_id)
        return task.get("counter_unit") if task else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        task = self.tracker.task(self.task_id)
        return {"entity_id": task.get("source"), "last_done": task.get("last_done")} if task else None


class MaintenanceSensor(SensorEntity):
    """One count; the `overdue` one carries what the card shows."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, tracker: MaintenanceTracker, key: str) -> None:
        self.tracker = tracker
        self.key = key
        self._attr_translation_key = key
        self._attr_unique_id = f"{tracker.entry.entry_id}_{key}"
        self._attr_device_info = device_info(tracker)
        if key == "overdue":
            # The card's source: every change shows at once, kept out of the recorder.
            self._unrecorded_attributes = frozenset({"items", "counts"})
        elif key == "warranties":
            self._unrecorded_attributes = frozenset({"warranties"})

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.tracker.async_add_listener(self._update))

    @callback
    def _update(self) -> None:
        self.async_write_ha_state()

    @property
    def native_value(self) -> int:
        if self.key == "warranties":
            return sum(w["status"] == STATUS_SOON for w in self.tracker.warranties())
        return self.tracker.counts()[self.key]

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.key == "warranties":
            keep = ("name", "end", "days_left", "status")
            return {"warranties": [{k: w[k] for k in keep} for w in self.tracker.warranties()[:50]]}
        if self.key != "overdue":
            return None
        return {"maintenance": True, **self.tracker.summary(12)}
