"""Maintenance: consumables found among the device sensors and manual tasks, their due dates, reminders and history."""

from __future__ import annotations

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.typing import ConfigType

from .access import require_admin
from .const import (
    ATTR_CATEGORY,
    ATTR_DATE,
    ATTR_DAYS,
    ATTR_DIRECTION,
    ATTR_EVERY,
    ATTR_ICON,
    ATTR_ITEM,
    ATTR_LAST_DONE,
    ATTR_NAME,
    ATTR_REPEAT,
    ATTR_SOURCE,
    ATTR_UNIT,
    CATEGORIES,
    DIRECTIONS,
    DOMAIN,
    REPEAT_AFTER_DONE,
    REPEATS,
    SERVICE_ADD_TASK,
    SERVICE_DONE,
    SERVICE_REMOVE_TASK,
    SERVICE_SNOOZE,
    SMARTTUB_RESET_MAX,
    SMARTTUB_RESET_MIN,
    SMARTTUB_SNOOZE_MAX,
    SMARTTUB_SNOOZE_MIN,
    TASK_UNITS,
    TITLE,
)
from .panel import async_register_panel, async_remove_card, async_unregister_panel
from .schema import valid_task
from .tracker import MaintenanceTracker, ResetError
from .warranties import WarrantyFileView
from .websocket import async_register_websocket

PLATFORMS = [Platform.BINARY_SENSOR, Platform.BUTTON, Platform.CALENDAR, Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type MaintenanceConfigEntry = ConfigEntry[MaintenanceTracker]

ITEM_SCHEMA = vol.Schema({vol.Required(ATTR_ITEM): cv.string})
DONE_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_ITEM): cv.string,
        vol.Optional(ATTR_DATE): cv.date,
        vol.Optional(ATTR_DAYS): vol.All(vol.Coerce(int), vol.Range(min=SMARTTUB_RESET_MIN, max=SMARTTUB_RESET_MAX)),
    }
)

SNOOZE_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_ITEM): cv.string,
        vol.Required(ATTR_DAYS): vol.All(vol.Coerce(int), vol.Range(min=SMARTTUB_SNOOZE_MIN, max=SMARTTUB_SNOOZE_MAX)),
    }
)


def _reset_error(err: ResetError) -> HomeAssistantError:
    """What the device said (a failure) as an error, anything else as a wrong request."""
    if err.error:
        return HomeAssistantError(
            translation_domain=DOMAIN, translation_key=err.key, translation_placeholders={"error": err.error}
        )
    return ServiceValidationError(translation_domain=DOMAIN, translation_key=err.key)


def _unknown(item: str) -> ServiceValidationError:
    return ServiceValidationError(
        translation_domain=DOMAIN, translation_key="unknown_item", translation_placeholders={"item": item}
    )


TASK_FIELDS = {
    vol.Required(ATTR_NAME): vol.All(cv.string, vol.Strip, vol.Length(min=1, max=80)),
    vol.Required(ATTR_EVERY): vol.Coerce(float),
    vol.Optional(ATTR_UNIT, default="months"): vol.In(TASK_UNITS),
    vol.Optional(ATTR_REPEAT, default=REPEAT_AFTER_DONE): vol.In(REPEATS),
    vol.Optional(ATTR_SOURCE): vol.All(cv.entity_id, cv.entity_domain("sensor")),
    vol.Optional(ATTR_DIRECTION): vol.In(DIRECTIONS),
    vol.Optional(ATTR_LAST_DONE): cv.date,
    vol.Optional(ATTR_CATEGORY, default="home"): vol.In(CATEGORIES),
    vol.Optional(ATTR_ICON): cv.icon,
}
TASK_SCHEMA = vol.All(vol.Schema(TASK_FIELDS), valid_task)


def tracker_of(hass: HomeAssistant) -> MaintenanceTracker:
    """The loaded tracker (single config entry)."""
    for entry in hass.config_entries.async_loaded_entries(DOMAIN):
        return entry.runtime_data
    raise ServiceValidationError(translation_domain=DOMAIN, translation_key="not_loaded")


def _task_id(item: str) -> str:
    return item.removeprefix("task:")


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    async def done(call: ServiceCall) -> ServiceResponse:
        user = await hass.auth.async_get_user(call.context.user_id) if call.context.user_id else None
        try:
            record = await tracker_of(hass).async_done(
                call.data[ATTR_ITEM], user.name if user else None, call.data.get(ATTR_DATE), call.data.get(ATTR_DAYS)
            )
        except ResetError as err:
            raise _reset_error(err) from err
        except KeyError as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="unknown_item", translation_placeholders={"item": str(err)}
            ) from err
        except ValueError as err:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="future_date") from err
        return {k: record[k] for k in ("item", "time", "reset", "reset_days") if k in record}

    async def snooze(call: ServiceCall) -> ServiceResponse:
        try:
            return await tracker_of(hass).async_snooze(call.data[ATTR_ITEM], call.data[ATTR_DAYS])
        except ResetError as err:
            raise _reset_error(err) from err
        except KeyError as err:
            raise _unknown(call.data[ATTR_ITEM]) from err

    async def add_task(call: ServiceCall) -> ServiceResponse:
        await require_admin(hass, call.context)
        fields = dict(call.data)
        if ATTR_LAST_DONE in fields:
            fields[ATTR_LAST_DONE] = fields[ATTR_LAST_DONE].isoformat()
        task = tracker_of(hass).save_task(fields)
        return {"item": f"task:{task['id']}"}

    async def remove_task(call: ServiceCall) -> None:
        await require_admin(hass, call.context)
        if not tracker_of(hass).remove_task(_task_id(call.data[ATTR_ITEM])):
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="unknown_item",
                translation_placeholders={"item": call.data[ATTR_ITEM]},
            )

    hass.services.async_register(DOMAIN, SERVICE_DONE, done, DONE_SCHEMA, supports_response=SupportsResponse.OPTIONAL)
    hass.services.async_register(
        DOMAIN, SERVICE_ADD_TASK, add_task, TASK_SCHEMA, supports_response=SupportsResponse.OPTIONAL
    )
    hass.services.async_register(DOMAIN, SERVICE_REMOVE_TASK, remove_task, ITEM_SCHEMA)
    hass.services.async_register(
        DOMAIN, SERVICE_SNOOZE, snooze, SNOOZE_SCHEMA, supports_response=SupportsResponse.OPTIONAL
    )
    async_register_websocket(hass)
    if hass.http is not None:
        hass.http.register_view(WarrantyFileView())
    return True


async def async_setup_entry(hass: HomeAssistant, entry: MaintenanceConfigEntry) -> bool:
    tracker = MaintenanceTracker(hass, entry)
    await tracker.async_load()
    entry.runtime_data = tracker
    # The Maintenance device first: each task's own device hangs from it, whichever platform comes first.
    tracker.device_id = (
        dr.async_get(hass)
        .async_get_or_create(
            config_entry_id=entry.entry_id,
            identifiers={(DOMAIN, entry.entry_id)},
            name=TITLE,
            manufacturer="juju35",
            entry_type=dr.DeviceEntryType.SERVICE,
        )
        .id
    )
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    await async_register_panel(hass)
    return True


async def _async_options_updated(hass: HomeAssistant, entry: MaintenanceConfigEntry) -> None:
    entry.runtime_data.async_options_changed()


async def async_unload_entry(hass: HomeAssistant, entry: MaintenanceConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.async_unload()
        async_unregister_panel(hass)
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: MaintenanceConfigEntry) -> None:
    """The integration removed: its card leaves the dashboard resources, the invoices and manuals go."""
    await async_remove_card(hass)
    tracker = MaintenanceTracker(hass, entry)
    await tracker.async_remove_storage()
