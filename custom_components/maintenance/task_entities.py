"""Each manual task gets its own device with a few entities, for automations and dashboards.

Due (binary sensor: on while overdue), Next due (date sensor), Remaining (a task counted by a sensor: what is left to
count, in the counter's unit) and Done (button). They come and go with the tasks; a task removed takes its device,
and its entities, with it.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any

from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .tracker import MaintenanceTracker, task_device_id

# What one task gets on a platform: (key, entity factory), for the tasks it suits.
Factory = Callable[[MaintenanceTracker, dict[str, Any]], Iterable[tuple[str, Callable[[], Entity]]]]


def _via(tracker: MaintenanceTracker) -> dict[str, Any]:
    """Hang from the Maintenance device: by its id where Home Assistant takes it (2026.8+), by identifier before."""
    if "via_device_id" in getattr(DeviceInfo, "__annotations__", {}) and tracker.device_id:
        return {"via_device_id": tracker.device_id}
    return {"via_device": (DOMAIN, tracker.entry.entry_id)}


def task_unique_id(tracker: MaintenanceTracker, task_id: str, key: str) -> str:
    return f"{tracker.entry.entry_id}_task_{task_id}_{key}"


@callback
def async_follow_tasks(tracker: MaintenanceTracker, async_add_entities: AddEntitiesCallback, factory: Factory) -> None:
    """Add the entities of each task as tasks come, remove those a task no longer has (Remaining, once not counted)."""
    added: dict[str, Entity] = {}

    @callback
    def sync() -> None:
        wanted: dict[str, Callable[[], Entity]] = {}
        for task in tracker.tasks:
            for key, make in factory(tracker, task):
                wanted[task_unique_id(tracker, task["id"], key)] = make
        registry = er.async_get(tracker.hass)
        for unique_id in [u for u in added if u not in wanted]:
            entity = added.pop(unique_id)
            if entity.entity_id and registry.async_get(entity.entity_id):
                registry.async_remove(entity.entity_id)
        new = []
        for unique_id, make in wanted.items():
            if unique_id not in added:
                added[unique_id] = make()
                new.append(added[unique_id])
        if new:
            async_add_entities(new)

    sync()
    tracker.entry.async_on_unload(tracker.async_add_listener(sync))


class TaskEntity(Entity):
    """One entity of a task, on the task's own device, written again at each change of the tracker."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, tracker: MaintenanceTracker, task: dict[str, Any], key: str) -> None:
        self.tracker = tracker
        self.task_id = task["id"]
        self._attr_translation_key = f"task_{key}"
        self._attr_unique_id = task_unique_id(tracker, task["id"], key)
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, task_device_id(tracker.entry.entry_id, task["id"]))},
            name=task["name"],
            manufacturer="juju35",
            model="Maintenance task",
            entry_type=DeviceEntryType.SERVICE,
            **_via(tracker),
        )

    @property
    def item(self) -> dict[str, Any] | None:
        return self.tracker.item(f"task:{self.task_id}")

    @property
    def available(self) -> bool:
        return self.item is not None

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.tracker.async_add_listener(self._update))

    @callback
    def _update(self) -> None:
        if self.hass is not None and self.tracker.task(self.task_id) is not None:
            self.async_write_ha_state()
