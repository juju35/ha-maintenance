"""Binary sensors: each manual task's Due, on while it is overdue (never done included)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import STATUS_OVERDUE
from .task_entities import TaskEntity, async_follow_tasks


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback) -> None:
    async_follow_tasks(
        entry.runtime_data, async_add_entities, lambda tracker, task: [("due", lambda: TaskDue(tracker, task, "due"))]
    )


class TaskDue(TaskEntity, BinarySensorEntity):
    @property
    def is_on(self) -> bool | None:
        item = self.item
        return None if item is None or item["status"] == "unavailable" else item["status"] == STATUS_OVERDUE

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        item = self.item
        if item is None:
            return None
        return {"status": item["status"], "last_done": item["last_done"], "item": item["id"]}
