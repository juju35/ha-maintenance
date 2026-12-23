"""Who may change the tasks: administrators and automations; everyone may mark one done."""

from __future__ import annotations

import pytest
from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import Unauthorized
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.maintenance.const import DOMAIN


async def test_tasks_are_changed_by_administrators(hass: HomeAssistant, hass_read_only_user, hass_admin_user) -> None:
    entry = MockConfigEntry(domain=DOMAIN, data={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    user = Context(user_id=hass_read_only_user.id)
    admin = Context(user_id=hass_admin_user.id)
    task = {"name": "Gutters", "every": 6}

    async def add(context: Context) -> str:
        answer = await hass.services.async_call(
            DOMAIN, "add_task", task, blocking=True, context=context, return_response=True
        )
        return answer["item"]

    with pytest.raises(Unauthorized):
        await add(user)
    item = await add(admin)
    assert await add(Context())
    with pytest.raises(Unauthorized):
        await hass.services.async_call(DOMAIN, "remove_task", {"item": item}, blocking=True, context=user)
    await hass.services.async_call(DOMAIN, "done", {"item": item}, blocking=True, context=user)
    await hass.services.async_call(DOMAIN, "remove_task", {"item": item}, blocking=True, context=admin)
