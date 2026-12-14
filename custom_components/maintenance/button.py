"""Buttons: each manual task's Done (done today)."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .task_entities import TaskEntity, async_follow_tasks


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback) -> None:
    async_follow_tasks(
        entry.runtime_data,
        async_add_entities,
        lambda tracker, task: [("done", lambda: TaskDone(tracker, task, "done"))],
    )


class TaskDone(TaskEntity, ButtonEntity):
    async def async_press(self) -> None:
        user = None
        if self._context and self._context.user_id:
            user = await self.hass.auth.async_get_user(self._context.user_id)
        await self.tracker.async_done(f"task:{self.task_id}", user.name if user else None)
