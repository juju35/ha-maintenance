"""Tracker: consumables found, statuses, tasks, done, reminders, calendar, panel commands, config flow."""

from __future__ import annotations

import asyncio
from datetime import date, timedelta

import pytest
from homeassistant import config_entries
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.maintenance.const import DOMAIN
from custom_components.maintenance.tracker import ResetError, _short, add_interval

NOW = "2026-11-20 10:00:00+01:00"


def _device(hass: HomeAssistant, entry: MockConfigEntry, name: str) -> str:
    return (
        dr.async_get(hass)
        .async_get_or_create(config_entry_id=entry.entry_id, identifiers={("test", name)}, name=name)
        .id
    )


def _entity(hass: HomeAssistant, entry, device_id, domain, object_id, state, attributes=None, platform="roborock"):
    er.async_get(hass).async_get_or_create(
        domain, platform, object_id, suggested_object_id=object_id, device_id=device_id, config_entry=entry
    )
    hass.states.async_set(f"{domain}.{object_id}", state, attributes or {})


@pytest.fixture
async def devices(hass: HomeAssistant):
    """A vacuum (brush hours, reset button), a purifier (filter %), a printer (ink %), a phone battery."""
    other = MockConfigEntry(domain="test")
    other.add_to_hass(hass)
    vacuum = _device(hass, other, "Robot")
    _entity(hass, other, vacuum, "vacuum", "robot", "docked")
    _entity(hass, other, vacuum, "sensor", "robot_main_brush_time_left", "100", {"unit_of_measurement": "h"})
    _entity(hass, other, vacuum, "button", "robot_reset_main_brush_consumable", "unknown")
    purifier = _device(hass, other, "Purifier")
    _entity(hass, other, purifier, "fan", "purifier", "on", platform="homekit_controller")
    _entity(
        hass,
        other,
        purifier,
        "sensor",
        "purifier_filter_life_level",
        "12",
        {"unit_of_measurement": "%"},
        "homekit_controller",
    )
    printer = _device(hass, other, "Printer")
    _entity(hass, other, printer, "sensor", "printer_black_ink", "0", {"unit_of_measurement": "%"}, "ipp")
    phone = _device(hass, other, "Phone")
    _entity(
        hass, other, phone, "sensor", "phone_battery_level", "8",
        {"unit_of_measurement": "%", "device_class": "battery"}, "mobile_app",
    )  # fmt: skip


@pytest.fixture
async def tracker(hass: HomeAssistant, devices, freezer):
    freezer.move_to(NOW)
    assert await async_setup_component(hass, "button", {})
    entry = MockConfigEntry(domain=DOMAIN, title="Maintenance", options={"soon_days": 14, "soon_percent": 15})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry.runtime_data


def _item(tracker, item_id):
    return next(i for i in tracker.items() if i["id"] == item_id)


async def test_consumables_found(tracker):
    found = {f["entity_id"]: f for f in tracker.found()}
    assert set(found) == {
        "sensor.robot_main_brush_time_left",
        "sensor.purifier_filter_life_level",
        "sensor.printer_black_ink",
    }
    assert found["sensor.robot_main_brush_time_left"]["category"] == "vacuum"
    assert found["sensor.robot_main_brush_time_left"]["reset"] == "button.robot_reset_main_brush_consumable"
    assert found["sensor.purifier_filter_life_level"]["category"] == "purifier"
    assert found["sensor.printer_black_ink"]["category"] == "printer"


async def test_statuses(tracker):
    brush = _item(tracker, "sensor.robot_main_brush_time_left")
    assert (brush["status"], brush["percent"], brush["hours"]) == ("ok", 33, 100)
    assert _item(tracker, "sensor.purifier_filter_life_level")["status"] == "soon"
    assert _item(tracker, "sensor.printer_black_ink")["status"] == "overdue"
    assert tracker.items()[0]["status"] == "overdue"
    counts = tracker.counts()
    assert (counts["overdue"], counts["soon"], counts["ok"], counts["tracked"]) == (1, 1, 1, 3)


async def test_done_consumable_presses_reset(hass: HomeAssistant, tracker):
    presses = async_mock_service(hass, "button", "press")
    await hass.services.async_call(DOMAIN, "done", {"item": "sensor.robot_main_brush_time_left"}, blocking=True)
    assert presses[0].data["entity_id"] == "button.robot_reset_main_brush_consumable"
    assert tracker.history[0]["item"] == "sensor.robot_main_brush_time_left"


async def test_done_consumable_reset_button_fails(hass: HomeAssistant, tracker):
    """The device's reset button failing: nothing recorded, the error told."""

    async def broken(call):
        raise HomeAssistantError("device offline")

    hass.services.async_register("button", "press", broken)
    with pytest.raises(HomeAssistantError, match="device offline"):
        await hass.services.async_call(DOMAIN, "done", {"item": "sensor.robot_main_brush_time_left"}, blocking=True)
    assert not tracker.history


async def test_task_cycle(hass: HomeAssistant, tracker):
    last = (dt_util.now().date() - timedelta(days=40)).isoformat()
    response = await hass.services.async_call(
        DOMAIN, "add_task", {"name": "Smoke detectors", "every": 1, "unit": "months", "last_done": last},
        blocking=True, return_response=True,
    )  # fmt: skip
    item_id = response["item"]
    assert _item(tracker, item_id)["status"] == "overdue"
    await hass.services.async_call(DOMAIN, "done", {"item": item_id}, blocking=True)
    task = _item(tracker, item_id)
    assert task["status"] == "ok"
    assert task["due"] == "2026-12-20"
    await hass.services.async_call(DOMAIN, "remove_task", {"item": item_id}, blocking=True)
    assert not [i for i in tracker.items() if i["id"] == item_id]


async def test_days_left_from_samples(tracker):
    today = dt_util.now().date()
    tracker._data["samples"]["sensor.purifier_filter_life_level"] = [
        [(today - timedelta(days=10)).isoformat(), 22.0],
        [today.isoformat(), 12.0],
    ]
    assert _item(tracker, "sensor.purifier_filter_life_level")["days_left"] == 12


def test_add_interval():
    assert add_interval(date(2026, 1, 31), 1, "months") == date(2026, 2, 28)
    assert add_interval(date(2026, 11, 20), 2, "weeks") == date(2026, 12, 4)
    assert add_interval(date(2026, 12, 15), 3, "months") == date(2027, 3, 15)


async def test_reminder_once_per_status(hass: HomeAssistant, tracker):
    calls: list[ServiceCall] = async_mock_service(hass, "notify", "phone")
    hass.config_entries.async_update_entry(
        tracker.entry, options={**tracker.entry.options, "notify_service": "notify.phone"}
    )
    await hass.async_block_till_done()
    assert await tracker.async_remind_now() == 2
    assert "purifier filter — soon" in calls[0].data["message"]
    assert await tracker.async_remind_now() == 0


async def test_calendar(hass: HomeAssistant, tracker):
    await hass.services.async_call(
        DOMAIN, "add_task", {"name": "Boiler", "every": 2, "unit": "weeks", "last_done": "2026-11-13"}, blocking=True
    )
    await hass.async_block_till_done()
    response = await hass.services.async_call(
        "calendar", "get_events",
        {
            "entity_id": "calendar.maintenance_due_dates",
            "start_date_time": "2026-11-20 00:00:00",
            "duration": {"days": 30},
        },
        blocking=True, return_response=True,
    )  # fmt: skip
    starts = [e["start"] for e in response["calendar.maintenance_due_dates"]["events"] if e["summary"] == "Boiler"]
    assert starts == ["2026-11-27", "2026-12-11"]


async def test_panel_commands(hass: HomeAssistant, tracker, hass_ws_client):
    client = await hass_ws_client(hass)
    await client.send_json_auto_id(
        {"type": f"{DOMAIN}/task", "task": {"name": "Gutters", "every": 6, "unit": "months"}}
    )
    task = (await client.receive_json())["result"]
    await client.send_json_auto_id({"type": f"{DOMAIN}/save", "options": {"ignored": ["sensor.printer_black_ink"]}})
    assert (await client.receive_json())["success"]
    await hass.async_block_till_done()
    await client.send_json_auto_id({"type": f"{DOMAIN}/state"})
    state = (await client.receive_json())["result"]
    ids = {i["id"] for i in state["items"]}
    assert f"task:{task['id']}" in ids
    assert "sensor.printer_black_ink" not in ids
    assert state["counts"]["overdue"] == 0
    await client.send_json_auto_id({"type": f"{DOMAIN}/save", "options": {"phone_header": "tall"}})
    assert (await client.receive_json())["result"]["options"]["phone_header"] == "tall"
    await client.send_json_auto_id({"type": f"{DOMAIN}/save", "options": {"phone_header": "huge"}})
    assert not (await client.receive_json())["success"]
    await client.send_json_auto_id({"type": f"{DOMAIN}/save", "options": {"smarttub_main": "here"}})
    assert (await client.receive_json())["result"]["options"]["smarttub_main"] == "here"
    await client.send_json_auto_id({"type": f"{DOMAIN}/save", "options": {"smarttub_main": "both"}})
    assert not (await client.receive_json())["success"]
    await client.send_json_auto_id({"type": f"{DOMAIN}/delete_task", "task": task["id"]})
    assert (await client.receive_json())["result"] == {"removed": True}


async def test_sensors(hass: HomeAssistant, tracker):
    state = hass.states.get("sensor.maintenance_overdue")
    assert state.state == "1"
    assert state.attributes["maintenance"] is True
    assert state.attributes["items"][0]["id"] == "sensor.printer_black_ink"


async def test_config_flow(hass: HomeAssistant):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    await hass.async_block_till_done()
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"soon_days": 7, "soon_percent": 10, "reminder_time": "08:30:00", "notify_service": ""}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {"soon_days": 7, "soon_percent": 10, "reminder_time": "08:30", "hide_header": "off"}
    again = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert again["type"] is FlowResultType.ABORT


async def test_not_consumables(hass: HomeAssistant, tracker):
    """Words that look like a consumable on sensors that are not one."""
    hass.states.async_set("sensor.garden_soil_sensor_level", "40", {"unit_of_measurement": "%"})
    hass.states.async_set("sensor.fridge_filter_status", "ok", {})
    hass.states.async_set("sensor.vacuum_brush_lifespan", "80", {"unit_of_measurement": "%"})
    tracker.async_discover()
    found = {f["entity_id"] for f in tracker.found()}
    assert "sensor.garden_soil_sensor_level" not in found
    assert "sensor.fridge_filter_status" not in found
    assert "sensor.vacuum_brush_lifespan" in found


async def test_options_change_after_startup_logs_nothing(hass: HomeAssistant, devices, freezer, caplog):
    """Set up before Home Assistant has started: the start listener, once fired, is not removed again later."""
    from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
    from homeassistant.core import CoreState

    freezer.move_to(NOW)
    hass.set_state(CoreState.starting)
    entry = MockConfigEntry(domain=DOMAIN, title="Maintenance", options={"soon_days": 14, "soon_percent": 15})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    hass.set_state(CoreState.running)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    await hass.async_block_till_done()
    assert entry.runtime_data.found()
    hass.config_entries.async_update_entry(entry, options={**entry.options, "soon_days": 7})
    await hass.async_block_till_done()
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert "Unable to remove unknown job listener" not in caplog.text


async def test_panel_task_validation(hass: HomeAssistant, tracker, hass_ws_client):
    """An impossible date or icon is refused, so a stored task can never break every due date."""
    client = await hass_ws_client(hass)
    for task in (
        {"name": "Gutters", "every": 6, "unit": "months", "last_done": "2026-13-45"},
        {"name": "Gutters", "every": 6, "unit": "months", "icon": "not an icon"},
        {"name": "   ", "every": 6, "unit": "months"},
    ):
        await client.send_json_auto_id({"type": f"{DOMAIN}/task", "task": task})
        response = await client.receive_json()
        assert not response["success"]
        assert response["error"]["code"] == "invalid"
    await client.send_json_auto_id(
        {"type": f"{DOMAIN}/task", "task": {"name": " Gutters ", "every": 6, "unit": "months", "icon": "mdi:leaf",
                                            "last_done": "2026-05-01"}}
    )  # fmt: skip
    task = (await client.receive_json())["result"]
    assert (task["name"], task["icon"], task["last_done"]) == ("Gutters", "mdi:leaf", "2026-05-01")
    assert _item(tracker, f"task:{task['id']}")["due"] == "2026-11-01"


async def test_reminder_failure_is_retried(hass: HomeAssistant, tracker):
    from homeassistant.exceptions import HomeAssistantError

    async def broken(call: ServiceCall) -> None:
        raise HomeAssistantError("offline")

    hass.services.async_register("notify", "broken", broken)
    hass.config_entries.async_update_entry(
        tracker.entry, options={**tracker.entry.options, "notify_service": "notify.broken"}
    )
    await hass.async_block_till_done()
    assert await tracker.async_remind_now() == 0
    calls = async_mock_service(hass, "notify", "broken")
    assert await tracker.async_remind_now() == 2
    assert len(calls) == 1


async def test_diagnostics_leave_names_out(hass: HomeAssistant, tracker):
    from custom_components.maintenance.diagnostics import async_get_config_entry_diagnostics

    tracker.save_task({"name": "Secret chore", "every": 1, "unit": "weeks"})
    data = await async_get_config_entry_diagnostics(hass, tracker.entry)
    assert "Secret chore" not in str(data)
    assert data["counts"]["tracked"] == 4


class _Resources:
    """A dashboard resources collection in storage mode."""

    def __init__(self, items):
        self.items = [dict(i) for i in items]

    async def async_get_info(self):
        return {}

    def async_items(self):
        return self.items

    async def async_create_item(self, data):
        self.items.append({"id": str(len(self.items) + 1), **data})

    async def async_update_item(self, item_id, data):
        next(i for i in self.items if i["id"] == item_id).update(data)

    async def async_delete_item(self, item_id):
        self.items = [i for i in self.items if i["id"] != item_id]


async def test_card_resource(hass: HomeAssistant):
    from custom_components.maintenance import panel

    url = "/maintenance_static/maintenance-card.js"
    resources = _Resources(
        [{"id": "1", "url": f"{url}?v=0.1.0", "res_type": "module"}, {"id": "2", "url": url, "res_type": "module"}]
    )
    hass.data["lovelace"] = {"resource_mode": "storage", "resources": resources}
    assert await panel._async_register_resource(hass, f"{url}?v=9.9.9")
    assert [i["url"] for i in resources.items] == [f"{url}?v=9.9.9"]
    await panel.async_remove_card(hass)
    assert resources.items == []
    assert await panel._async_register_resource(hass, f"{url}?v=9.9.9")
    assert len(resources.items) == 1
    hass.data["lovelace"] = {"resource_mode": "yaml", "resources": resources}
    assert not await panel._async_register_resource(hass, f"{url}?v=9.9.9")


async def test_unavailable_consumable_greyed(hass: HomeAssistant, tracker):
    """An unavailable consumable stays listed, last, with no due date, never counted nor reminded."""
    calls = async_mock_service(hass, "notify", "phone")
    hass.config_entries.async_update_entry(
        tracker.entry, options={**tracker.entry.options, "notify_service": "notify.phone"}
    )
    await hass.async_block_till_done()
    hass.states.async_set("sensor.purifier_filter_life_level", "unavailable", {"unit_of_measurement": "%"})
    await hass.async_block_till_done()
    item = _item(tracker, "sensor.purifier_filter_life_level")
    assert (item["status"], item["percent"], item["due"]) == ("unavailable", None, None)
    # What was read last, for the panel: no reading is not an empty filter (#72)
    assert item["seen"] == {"date": dt_util.now().date().isoformat(), "percent": 12}
    # One in hours read at 0 was empty: told, not left out
    info = {"category": "brush", "icon": "", "source": "", "unit": "h", "lifetime": 300, "ignored": False}
    tracker._data["samples"]["sensor.brush"] = [["2026-01-01", 0.0]]
    assert tracker._unavailable_item("sensor.brush", info, None)["seen"] == {"date": "2026-01-01", "percent": 0}
    assert tracker.items()[-1]["id"] == "sensor.purifier_filter_life_level"
    counts = tracker.counts()
    assert (counts["soon"], counts["unavailable"], counts["tracked"]) == (0, 1, 3)
    assert await tracker.async_remind_now() == 1
    assert "purifier" not in calls[0].data["message"].lower()


async def test_hide_header_option(hass: HomeAssistant, tracker, hass_ws_client):
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/save", "options": {"hide_header": "all"}})
    assert (await client.receive_json())["result"]["options"]["hide_header"] == "all"
    await client.send_json_auto_id({"type": f"{DOMAIN}/save", "options": {"hide_header": "sometimes"}})
    assert not (await client.receive_json())["success"]


async def test_translated_vacuum(hass: HomeAssistant, tracker):
    """Home Assistant in French: entity IDs from the translated names, the translation keys stay English."""
    other = MockConfigEntry(domain="test")
    other.add_to_hass(hass)
    saros = _device(hass, other, "Saros")
    registry = er.async_get(hass)

    def add(domain, object_id, key, state, attributes=None):
        registry.async_get_or_create(
            domain, "roborock", f"saros_{key}", suggested_object_id=object_id, device_id=saros,
            config_entry=other, translation_key=key,
        )  # fmt: skip
        hass.states.async_set(f"{domain}.{object_id}", state, attributes or {})

    hours = {"unit_of_measurement": "h", "device_class": "duration"}
    problem = {"device_class": "problem"}
    add("vacuum", "saros", None, "docked")
    add(
        "sensor",
        "saros_temps_restant_brosse_laterale",
        "side_brush_time_left",
        "185",
        {**hours, "friendly_name": "Saros Temps restant brosse laterale"},
    )
    add("sensor", "saros_temps_restant_filtre", "filter_time_left", "143", hours)
    add("sensor", "saros_temps_restant_capteurs", "sensor_time_left", "15", hours)
    add("sensor", "saros_dock_duree_restante_crepine", "strainer_time_left", "39", hours)
    add(
        "sensor",
        "saros_dock_temps_de_sechage_restant",
        "mop_drying_remaining_time",
        "6600",
        {"unit_of_measurement": "s"},
    )
    add("button", "saros_reinitialiser_le_consommable_de_la_brosse_laterale", "reset_side_brush_consumable", "unknown")
    add("binary_sensor", "saros_dock_reservoir_d_eau_propre", "clean_box_empty", "off", problem)
    add("binary_sensor", "saros_dock_reservoir_d_eau_sale", "dirty_box_full", "on", problem)
    add("binary_sensor", "saros_dock_liquide_de_nettoyage", "clean_fluid_empty", "off", problem)
    add("binary_sensor", "saros_reservoir_d_eau_fixe", "water_box_attached", "on", {"device_class": "connectivity"})
    tracker.async_discover()
    found = {f["entity_id"]: f for f in tracker.found()}
    for entity_id in (
        "sensor.saros_temps_restant_brosse_laterale",
        "sensor.saros_temps_restant_filtre",
        "sensor.saros_temps_restant_capteurs",
        "sensor.saros_dock_duree_restante_crepine",
        "binary_sensor.saros_dock_reservoir_d_eau_propre",
        "binary_sensor.saros_dock_reservoir_d_eau_sale",
        "binary_sensor.saros_dock_liquide_de_nettoyage",
    ):
        assert found[entity_id]["category"] == "vacuum", entity_id
    assert "sensor.saros_dock_temps_de_sechage_restant" not in found
    assert "binary_sensor.saros_reservoir_d_eau_fixe" not in found
    side = found["sensor.saros_temps_restant_brosse_laterale"]
    assert side["key"] == "side_brush"
    assert side["reset"] == "button.saros_reinitialiser_le_consommable_de_la_brosse_laterale"
    dirty = _item(tracker, "binary_sensor.saros_dock_reservoir_d_eau_sale")
    assert (dirty["status"], dirty["state"]) == ("overdue", "problem")
    clean = _item(tracker, "binary_sensor.saros_dock_reservoir_d_eau_propre")
    assert (clean["status"], clean["state"]) == ("ok", "ok")
    await tracker.async_done("binary_sensor.saros_dock_reservoir_d_eau_sale")
    assert tracker.history[0]["item"] == "binary_sensor.saros_dock_reservoir_d_eau_sale"
    hass.states.async_set("binary_sensor.saros_dock_reservoir_d_eau_propre", "unavailable", {"device_class": "problem"})
    assert _item(tracker, "binary_sensor.saros_dock_reservoir_d_eau_propre")["status"] == "unavailable"
    side_item = _item(tracker, "sensor.saros_temps_restant_brosse_laterale")
    assert (side_item["device"], side_item["short"]) == ("Saros", "Temps restant brosse laterale")
    assert side_item["device_id"]


def test_short_name():
    """The device's name is cut only when it is a whole word in front."""
    assert _short("Saros Filter", "Saros") == "Filter"
    assert _short("Saros - main brush", "Saros") == "Main brush"
    assert _short("Saros 20 Filter", "Saros 2") == "Saros 20 Filter"
    assert _short("Sarosfilter", "Saros") == "Sarosfilter"
    assert _short("Saros", "Saros") == "Saros"
    assert _short("Filter", None) == "Filter"


async def test_philips_consumables(hass: HomeAssistant, tracker):
    """Sonicare's brush head wear counts up (and its German ID has no consumable word); the shaver head counts down."""
    other = MockConfigEntry(domain="test")
    other.add_to_hass(hass)
    registry = er.async_get(hass)
    percent = {"unit_of_measurement": "%"}

    def add(platform, device, object_id, key, state, attributes):
        registry.async_get_or_create(
            "sensor", platform, f"{object_id}_{key}", suggested_object_id=object_id, device_id=device,
            config_entry=other, translation_key=key,
        )  # fmt: skip
        hass.states.async_set(f"sensor.{object_id}", state, attributes)

    head = _device(hass, other, "Sonicare Brush Head")
    add("philips_sonicare_ble", head, "sonicare_burstenkopf_verschleiss", "brushhead_wear", "10", percent)
    add(
        "philips_sonicare_ble", head, "sonicare_brush_head_wear", "brushhead_wear", "95",
        {**percent, "friendly_name": "Sonicare Brush Head Wear"},
    )  # fmt: skip
    add("philips_sonicare_ble", head, "sonicare_brush_head_usage", "brushhead_usage", "1200", {})
    shaver = _device(hass, other, "Shaver")
    add("philips_shaver", shaver, "shaver_shaver_head_remaining", "head_remaining", "80", percent)
    tracker.async_discover()
    found = {f["entity_id"]: f for f in tracker.found()}
    assert "sensor.sonicare_brush_head_usage" not in found
    german = _item(tracker, "sensor.sonicare_burstenkopf_verschleiss")
    assert (german["percent"], german["status"], german["icon"]) == (90, "ok", "mdi:toothbrush")
    worn = _item(tracker, "sensor.sonicare_brush_head_wear")
    assert (worn["percent"], worn["status"], worn["name"]) == (5, "soon", "Sonicare Brush Head")
    hass.states.async_set("sensor.sonicare_brush_head_wear", "100", percent)
    assert _item(tracker, "sensor.sonicare_brush_head_wear")["status"] == "overdue"
    head_item = _item(tracker, "sensor.shaver_shaver_head_remaining")
    assert (head_item["percent"], head_item["status"], found["sensor.shaver_shaver_head_remaining"]["key"]) == (
        80, "ok", "shaver_head",
    )  # fmt: skip


async def test_samsung_filters(hass: HomeAssistant, tracker):
    """Their "Filter usage" counts up: 0 % is a new filter, 100 % one to replace (#63)."""
    other = MockConfigEntry(domain="test")
    other.add_to_hass(hass)
    registry = er.async_get(hass)
    fridge = _device(hass, other, "Fridge")

    def add(platform, object_id, key, state, unit="%", domain="sensor", **attributes):
        entity_id = registry.async_get_or_create(
            domain, platform, f"{platform}_{key}", suggested_object_id=object_id, device_id=fridge,
            config_entry=other, translation_key=key,
        ).entity_id  # fmt: skip
        hass.states.async_set(entity_id, state, {"unit_of_measurement": unit, **attributes} if unit else attributes)
        return entity_id

    water = add("localthings", "f_utilisation", "filter_usage", "0", friendly_name="Fridge Utilisation du filtre")
    air = add("localthings", "f_air", "air_filter_usage", "92", friendly_name="Fridge Filter usage")
    deodor = add("localthings", "f_deodor", "deodor_filter_usage", "-1")
    add("localthings", "f_air_hours", "air_filter_usage_hours", "300", "h", device_class="duration")
    add("localthings", "f_filter_time", "filter_time", "171.5", "h", device_class="duration")
    cloud = add("smartthings", "f_water_cloud", "water_filter_usage", "100")
    # The air filter's button comes first: each filter has its own
    air_reset = add("localthings", "f_reset_air", "air_filter_reset", "unknown", None, "button")
    water_reset = add("localthings", "f_reset_water", "filter_reset", "unknown", None, "button")
    add("smartthings", "f_reset_cloud", "reset_hood_filter", "unknown", None, "button")
    tracker.async_discover()
    assert {f["entity_id"] for f in tracker.found()} >= {water, air, deodor, cloud}
    assert not {f["entity_id"] for f in tracker.found()} & {"sensor.f_air_hours", "sensor.f_filter_time"}
    new = _item(tracker, water)
    assert (new["percent"], new["status"], new["short"], new["can_reset"]) == (100, "ok", "Filtre", True)
    worn = _item(tracker, air)
    assert (worn["percent"], worn["status"], worn["short"]) == (8, "soon", "Filter")
    assert _item(tracker, deodor)["status"] == "unavailable"
    due = _item(tracker, cloud)
    assert (due["percent"], due["status"], due["can_reset"]) == (0, "overdue", False)
    pressed = async_mock_service(hass, "button", "press")
    await tracker.async_done(water)
    await tracker.async_done(air)
    assert [call.data["entity_id"] for call in pressed] == [water_reset, air_reset]


async def test_steady_rhythm(hass: HomeAssistant, tracker, freezer):
    """On a steady rhythm a task done late is due again on the day it would have been; missed rounds are skipped."""
    task = tracker.save_task(
        {"name": "Bins", "every": 1, "unit": "weeks", "repeat": "every", "last_done": "2026-11-10"}
    )
    item_id = f"task:{task['id']}"
    assert _item(tracker, item_id)["due"] == "2026-11-17"
    await tracker.async_done(item_id)  # 2026-11-20: three days late
    assert _item(tracker, item_id)["due"] == "2026-11-24"
    await tracker.async_done(item_id)  # Pressed again the same day: nothing changes.
    assert _item(tracker, item_id)["due"] == "2026-11-24"
    freezer.move_to("2026-12-10 10:00:00+01:00")
    await tracker.async_done(item_id)  # Two rounds missed.
    assert _item(tracker, item_id)["due"] == "2026-12-15"
    after = tracker.save_task({"name": "Filter", "every": 1, "unit": "weeks", "last_done": "2026-11-10"})
    await tracker.async_done(f"task:{after['id']}")
    assert _item(tracker, f"task:{after['id']}")["due"] == "2026-12-17"


async def test_done_on_a_past_day(hass: HomeAssistant, tracker):
    task = tracker.save_task({"name": "Descale", "every": 2, "unit": "months", "last_done": "2026-08-01"})
    item_id = f"task:{task['id']}"
    await hass.services.async_call(DOMAIN, "done", {"item": item_id, "date": "2026-11-05"}, blocking=True)
    item = _item(tracker, item_id)
    assert (item["last_done"], item["due"]) == ("2026-11-05", "2027-01-05")
    assert tracker.history[0]["time"].startswith("2026-11-05T00:00")
    from homeassistant.exceptions import ServiceValidationError

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "done", {"item": item_id, "date": "2026-12-25"}, blocking=True)


async def test_never_done(hass: HomeAssistant, tracker, hass_ws_client):
    client = await hass_ws_client(hass)
    await client.send_json_auto_id(
        {"type": f"{DOMAIN}/task", "task": {"name": "Gutters", "every": 6, "unit": "months", "last_done": None}}
    )
    task = (await client.receive_json())["result"]
    item = _item(tracker, f"task:{task['id']}")
    assert (item["never"], item["status"], item["due"]) == (True, "overdue", "2026-11-20")
    await tracker.async_done(f"task:{task['id']}")
    assert _item(tracker, f"task:{task['id']}")["due"] == "2027-05-20"


async def test_counted_task(hass: HomeAssistant, tracker, freezer):
    """A task counted by a sensor: what is left, the unit kept, the pace, steady rhythm on the counter."""
    hass.states.async_set("sensor.car_mileage", "10000", {"unit_of_measurement": "km", "device_class": "distance",
                                                          "state_class": "total_increasing"})  # fmt: skip
    task = tracker.save_task({"name": "Oil change", "every": 15000, "unit": "usage", "source": "sensor.car_mileage"})
    item_id = f"task:{task['id']}"
    assert {c["entity_id"] for c in tracker.counters()} == {"sensor.car_mileage"}
    item = _item(tracker, item_id)
    assert (item["remaining"], item["counter_unit"], item["status"], item["percent"]) == (15000, "km", "ok", 100)
    hass.states.async_set("sensor.car_mileage", "23500", {"unit_of_measurement": "km", "device_class": "distance"})
    await hass.async_block_till_done()
    item = _item(tracker, item_id)
    assert (item["remaining"], item["status"]) == (1500, "soon")
    # The same counter read in miles: converted back to km.
    hass.states.async_set("sensor.car_mileage", "15534.3", {"unit_of_measurement": "mi", "device_class": "distance"})
    item = _item(tracker, item_id)
    assert (round(item["remaining"]), item["status"]) == (0, "overdue")
    hass.states.async_set("sensor.car_mileage", "26000", {"unit_of_measurement": "km", "device_class": "distance"})
    assert _item(tracker, item_id)["status"] == "overdue"
    await tracker.async_done(item_id)
    assert _item(tracker, item_id)["remaining"] == 15000
    # The pace: 300 km a day for 10 days, 3000 km left → about 10 days.
    tracker._data["samples"][item_id] = [["2026-11-10", 35000.0], ["2026-11-20", 38000.0]]
    hass.states.async_set("sensor.car_mileage", "38000", {"unit_of_measurement": "km", "device_class": "distance"})
    item = _item(tracker, item_id)
    assert (item["remaining"], item["days_left"], item["due"]) == (3000, 10, "2026-11-30")
    steady = tracker.save_task(
        {"name": "Tyres", "every": 1000, "unit": "usage", "source": "sensor.car_mileage", "repeat": "every"}
    )
    steady_id = f"task:{steady['id']}"
    assert _item(tracker, steady_id)["remaining"] == 1000
    hass.states.async_set("sensor.car_mileage", "39200", {"unit_of_measurement": "km", "device_class": "distance"})
    await tracker.async_done(steady_id)  # Due at 39000, done at 39200: next at 40000, not 40200.
    assert _item(tracker, steady_id)["remaining"] == 800


async def test_counted_task_needs_its_sensor(hass: HomeAssistant, tracker):
    import voluptuous as vol

    with pytest.raises(vol.Invalid):
        await hass.services.async_call(
            DOMAIN, "add_task", {"name": "Pump", "every": 500, "unit": "usage"}, blocking=True
        )
    with pytest.raises(vol.Invalid):
        await hass.services.async_call(
            DOMAIN, "add_task", {"name": "Gutters", "every": 1.5, "unit": "months"}, blocking=True
        )


async def test_task_entities(hass: HomeAssistant, tracker):
    """Each task has its own device: Due, Next due, Done (and Remaining when counted); removed with the task."""
    response = await hass.services.async_call(
        DOMAIN, "add_task", {"name": "Smoke detectors", "every": 1, "unit": "months", "last_done": "2026-10-01"},
        blocking=True, return_response=True,
    )  # fmt: skip
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.smoke_detectors_due").state == "on"
    assert hass.states.get("sensor.smoke_detectors_next_due").state == "2026-11-01"
    assert hass.states.get("sensor.smoke_detectors_remaining") is None
    await hass.services.async_call("button", "press", {"entity_id": "button.smoke_detectors_done"}, blocking=True)
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.smoke_detectors_due").state == "off"
    assert hass.states.get("sensor.smoke_detectors_next_due").state == "2026-12-20"
    hass.states.async_set("sensor.pump_hours", "120", {"unit_of_measurement": "h", "state_class": "total_increasing"})
    task_id = response["item"].removeprefix("task:")
    tracker.save_task({"id": task_id, "every": 500, "unit": "usage", "source": "sensor.pump_hours"})
    await hass.async_block_till_done()
    assert hass.states.get("sensor.smoke_detectors_remaining").state == "500"
    tracker.save_task({"id": task_id, "name": "Heat pump", "every": 3, "unit": "months"})
    await hass.async_block_till_done()
    assert er.async_get(hass).async_get("sensor.smoke_detectors_remaining") is None
    device = tracker._task_device(dr.async_get(hass), task_id)
    assert device.name == "Heat pump"
    await hass.services.async_call(DOMAIN, "remove_task", {"item": response["item"]}, blocking=True)
    await hass.async_block_till_done()
    assert er.async_get(hass).async_get("binary_sensor.smoke_detectors_due") is None
    assert dr.async_get(hass).async_get(device.id) is None


async def test_due_event(hass: HomeAssistant, tracker, freezer):
    from pytest_homeassistant_custom_component.common import async_capture_events, async_fire_time_changed

    events = async_capture_events(hass, "maintenance_due")
    tracker.save_task({"name": "Boiler", "every": 1, "unit": "months", "last_done": "2026-10-25"})
    assert events == []  # A new task is not one that became due.
    midnight = dt_util.start_of_local_day(date(2026, 11, 26)) + timedelta(seconds=1)
    freezer.move_to(midnight)
    async_fire_time_changed(hass, midnight)
    await hass.async_block_till_done()
    assert [(e.data["name"], e.data["status"], e.data["previous"]) for e in events] == [("Boiler", "overdue", "soon")]


async def test_maintenance_binary_sensors(hass: HomeAssistant, tracker):
    """A device that says it wants seeing to (cooker hood, coffee machine) is found; a filter pump running is not."""
    other = MockConfigEntry(domain="test")
    other.add_to_hass(hass)
    hood = _device(hass, other, "Hood")
    _entity(hass, other, hood, "binary_sensor", "hood_onderhoud_nodig", "on", platform="homeconnect")
    _entity(hass, other, hood, "binary_sensor", "hood_grease_filter_saturated", "off", {"device_class": "problem"},
            platform="homeconnect")  # fmt: skip
    coffee = _device(hass, other, "Coffee")
    _entity(hass, other, coffee, "binary_sensor", "coffee_descaling_needed", "off", platform="homeconnect")
    pool = _device(hass, other, "Pool")
    _entity(hass, other, pool, "binary_sensor", "pool_filter_pump", "on", platform="tuya")
    hours = {"unit_of_measurement": "h", "device_class": "duration"}
    _entity(hass, other, pool, "sensor", "pool_filter_cartridge", "40", hours, platform="tuya")
    _entity(hass, other, pool, "sensor", "pool_filter_runtime", "400", hours, platform="tuya")
    tracker.async_discover()
    found = {f["entity_id"] for f in tracker.found()}
    assert {"binary_sensor.hood_onderhoud_nodig", "binary_sensor.hood_grease_filter_saturated",
            "binary_sensor.coffee_descaling_needed", "sensor.pool_filter_cartridge"} <= found  # fmt: skip
    assert "binary_sensor.pool_filter_pump" not in found
    assert "sensor.pool_filter_runtime" not in found
    assert _item(tracker, "binary_sensor.hood_onderhoud_nodig")["status"] == "overdue"
    # Done leaves the hood's own alert on: not reminded again while it stays on.
    tracker._data["notified"]["binary_sensor.hood_onderhoud_nodig"] = "overdue"
    await tracker.async_done("binary_sensor.hood_onderhoud_nodig")
    assert tracker._data["notified"]["binary_sensor.hood_onderhoud_nodig"] == "overdue"


async def test_due_event_not_on_a_device_coming_back(hass: HomeAssistant, tracker):
    """A consumable that drops off and comes back with the same status is not one that became due again."""
    from pytest_homeassistant_custom_component.common import async_capture_events

    events = async_capture_events(hass, "maintenance_due")
    for _ in range(3):
        hass.states.async_set("sensor.purifier_filter_life_level", "unavailable", {"unit_of_measurement": "%"})
        await hass.async_block_till_done()
        hass.states.async_set("sensor.purifier_filter_life_level", "12", {"unit_of_measurement": "%"})
        await hass.async_block_till_done()
    assert events == []
    hass.states.async_set("sensor.purifier_filter_life_level", "unavailable", {"unit_of_measurement": "%"})
    await hass.async_block_till_done()
    hass.states.async_set("sensor.purifier_filter_life_level", "0", {"unit_of_measurement": "%"})
    await hass.async_block_till_done()
    assert [(e.data["item"], e.data["status"], e.data["previous"]) for e in events] == [
        ("sensor.purifier_filter_life_level", "overdue", "soon")
    ]


async def test_history_sorted_across_a_clock_change(hass: HomeAssistant, tracker):
    """Done on a day in summer time, logged after one in winter time: sorted by the moment, not by the text."""
    tracker.history[:] = [
        {"time": "2026-10-26T08:00:00+01:00", "item": "x", "name": "Later", "kind": "task", "by": None},
    ]
    task = tracker.save_task({"name": "Earlier", "every": 1, "unit": "months", "last_done": "2026-09-01"})
    await tracker.async_done(f"task:{task['id']}", day=date(2026, 10, 25))
    names = [r["name"] for r in tracker.history]
    assert names == ["Later", "Earlier"]


async def test_counter_refresh_throttled(hass: HomeAssistant, tracker, freezer):
    """A counter that moves often redraws at most once a minute, but a due crossed is told at once."""
    from pytest_homeassistant_custom_component.common import async_capture_events, async_fire_time_changed

    hass.states.async_set(
        "sensor.energy_total", "100", {"unit_of_measurement": "kWh", "state_class": "total_increasing"}
    )
    tracker.save_task({"name": "Clean the heat pump", "every": 50, "unit": "usage", "source": "sensor.energy_total"})
    await hass.async_block_till_done()
    calls = []
    tracker.async_add_listener(lambda: calls.append(1))
    for reading in ("101", "102", "103"):
        hass.states.async_set("sensor.energy_total", reading, {"unit_of_measurement": "kWh"})
        await hass.async_block_till_done()
    assert calls == []
    freezer.tick(61)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert len(calls) == 1
    events = async_capture_events(hass, "maintenance_due")
    hass.states.async_set("sensor.energy_total", "151", {"unit_of_measurement": "kWh"})
    await hass.async_block_till_done()
    assert len(calls) == 2
    assert [e.data["status"] for e in events] == ["overdue"]


async def test_durations_that_count_up(hass: HomeAssistant, tracker):
    other = MockConfigEntry(domain="test")
    other.add_to_hass(hass)
    pool = _device(hass, other, "Pool")
    hours = {"unit_of_measurement": "h", "device_class": "duration"}
    _entity(hass, other, pool, "sensor", "pool_filter_cycle_duration", "3", hours, platform="tuya")
    _entity(hass, other, pool, "sensor", "pool_filter_operating_hours", "900", hours, platform="tuya")
    _entity(hass, other, pool, "sensor", "pool_filter_remaining_duration", "40", hours, platform="tuya")
    tracker.async_discover()
    found = {f["entity_id"] for f in tracker.found()}
    assert "sensor.pool_filter_cycle_duration" not in found
    assert "sensor.pool_filter_operating_hours" not in found
    assert "sensor.pool_filter_remaining_duration" in found


async def test_due_event_once_until_done(hass: HomeAssistant, tracker):
    """A consumable whose pace wavers around the threshold is told soon once; done, it can be told again."""
    from pytest_homeassistant_custom_component.common import async_capture_events

    events = async_capture_events(hass, "maintenance_due")
    for value in ("40", "12", "40", "12"):
        hass.states.async_set("sensor.purifier_filter_life_level", value, {"unit_of_measurement": "%"})
        await hass.async_block_till_done()
    assert events == []  # Soon already when first seen: noted, not told.
    hass.states.async_set("sensor.purifier_filter_life_level", "0", {"unit_of_measurement": "%"})
    await hass.async_block_till_done()
    hass.states.async_set("sensor.purifier_filter_life_level", "12", {"unit_of_measurement": "%"})
    await hass.async_block_till_done()
    hass.states.async_set("sensor.purifier_filter_life_level", "0", {"unit_of_measurement": "%"})
    await hass.async_block_till_done()
    assert [e.data["status"] for e in events] == ["overdue"]
    await tracker.async_done("sensor.purifier_filter_life_level")
    hass.states.async_set("sensor.purifier_filter_life_level", "100", {"unit_of_measurement": "%"})
    await hass.async_block_till_done()
    hass.states.async_set("sensor.purifier_filter_life_level", "10", {"unit_of_measurement": "%"})
    await hass.async_block_till_done()
    assert [e.data["status"] for e in events] == ["overdue", "soon"]


async def test_due_event_across_a_restart(hass: HomeAssistant, tracker, freezer):
    """What became due while Home Assistant was down is told at the first look after."""
    from pytest_homeassistant_custom_component.common import async_capture_events

    task = tracker.save_task({"name": "Boiler", "every": 1, "unit": "months", "last_done": "2026-10-25"})
    await hass.async_block_till_done()
    entry = tracker.entry
    assert await hass.config_entries.async_unload(entry.entry_id)
    freezer.move_to("2026-11-26 12:00:00+01:00")
    events = async_capture_events(hass, "maintenance_due")
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert [(e.data["item"], e.data["status"]) for e in events] == [(f"task:{task['id']}", "overdue")]


async def test_calendar_keeps_the_day_of_the_month(hass: HomeAssistant, tracker):
    task = tracker.save_task({"name": "Rent", "every": 1, "unit": "months", "last_done": "2026-10-31"})
    assert _item(tracker, f"task:{task['id']}")["due"] == "2026-11-30"
    tracker.save_task({"id": task["id"], "last_done": "2026-12-31"})
    response = await hass.services.async_call(
        "calendar", "get_events",
        {"entity_id": "calendar.maintenance_due_dates", "start_date_time": "2027-01-01 00:00:00",
         "duration": {"days": 100}},
        blocking=True, return_response=True,
    )  # fmt: skip
    starts = [e["start"] for e in response["calendar.maintenance_due_dates"]["events"] if e["summary"] == "Rent"]
    assert starts == ["2027-01-31", "2027-02-28", "2027-03-31"]


@pytest.fixture
def home_events(hass: HomeAssistant):
    other = MockConfigEntry(domain="test")
    other.add_to_hass(hass)
    registry = er.async_get(hass)
    device = _device(hass, other, "Kitchen")
    ids = []

    def add(key, value="off", platform="home_connect", device_id=device):
        object_id = f"renamed_{len(ids)}"
        entry = registry.async_get_or_create(
            "sensor",
            platform,
            object_id,
            suggested_object_id=object_id,
            device_id=device_id,
            config_entry=other,
            translation_key=key,
        )
        ids.append(entry.entity_id)
        hass.states.async_set(entry.entity_id, value, {"device_class": "enum"})
        return entry.entity_id

    return add


def _events(tracker):
    return [i for i in tracker.items() if i.get("home_connect")]


async def test_home_connect_grouping(hass: HomeAssistant, tracker, home_events):
    """Renamed enum sensors, two dishwashers, two detergent tanks and no program events."""
    home_events("rinse_aid_nearly_empty", "present")
    rinse = home_events("rinse_aid_lack", "present")
    home_events("salt_nearly_empty", "present")
    home_events("salt_lack", "present")
    blocked = home_events("program_blocked_salt_lack", "present")
    home_events("machine_care_reminder", "present")
    home_events("smart_filter_cleaning_reminder", "present")
    combined = home_events("machine_care_and_filter_cleaning_reminder", "present")
    home_events("machine_care_and_low_maintenance_filter_cleaning_reminder")
    one = home_events("poor_i_dos_1_fill_level", "present")
    two = home_events("poor_i_dos_2_fill_level", "unavailable")
    home_events("program_finished", "present")
    home_events("salt_lack", "present", platform="other")
    second = _device(hass, tracker.entry, "Second")
    salt = home_events("salt_nearly_empty", "present", device_id=second)
    tracker.async_discover()
    assert {i["entity_id"]: i["status"] for i in _events(tracker)} == {
        rinse: "overdue",
        blocked: "overdue",
        combined: "overdue",
        one: "soon",
        two: "unavailable",
        salt: "soon",
    }
    assert len(_events(tracker)) == 6


async def test_home_connect_confirmation_and_recovery(hass: HomeAssistant, tracker, home_events, freezer):
    from pytest_homeassistant_custom_component.common import async_capture_events

    low = home_events("rinse_aid_nearly_empty")
    empty = home_events("rinse_aid_lack")
    async_mock_service(hass, "notify", "phone")
    hass.config_entries.async_update_entry(
        tracker.entry, options={**tracker.entry.options, "notify_service": "notify.phone"}
    )
    await hass.async_block_till_done()
    tracker.async_discover()
    await tracker.async_remind_now()
    events = async_capture_events(hass, "maintenance_due")

    async def report(entity_id, state):
        hass.states.async_set(entity_id, state, {"device_class": "enum"})
        await hass.async_block_till_done()

    await report(low, "present")
    assert _events(tracker)[0]["status"] == "soon"
    await report(low, "confirmed")
    assert _events(tracker)[0]["state"] == "confirmed"
    assert await tracker.async_remind_now() == 0
    await report(low, "unavailable")
    assert _events(tracker)[0]["status"] == "unavailable"
    await report(low, "off")
    tracker.async_discover()
    assert _events(tracker)[0]["status"] == "unavailable"
    await report(low, "present")
    assert await tracker.async_remind_now() == 0
    await report(empty, "present")
    assert await tracker.async_remind_now() == 1
    assert [e.data["status"] for e in events] == ["soon", "overdue"]
    await report(low, "off")
    await report(empty, "off")
    assert _events(tracker)[0]["status"] == "ok"
    assert not tracker.history
    await report(low, "present")
    assert await tracker.async_remind_now() == 1
    # Simulate the first off after reload, then a later independent off report.
    tracker._synced.clear()
    await report(low, "off")
    assert _events(tracker)[0]["status"] == "unavailable"
    freezer.tick(timedelta(seconds=10))
    await report(low, "off")
    tracker.async_discover()
    assert _events(tracker)[0]["status"] == "ok"


async def test_smarttub_reminder(hass, tracker, freezer):
    entity = er.async_get(hass).async_get_or_create("binary_sensor", "smarttub", "spa", translation_key="reminder")
    key = entity.entity_id
    hass.states.async_set(key, "off", {"days": 1})
    tracker.async_discover()
    assert _item(tracker, key)["due"] == "2026-11-21"
    assert _item(tracker, key)["status"] == "soon"
    freezer.tick(timedelta(days=1))
    tracker.async_discover()
    assert _item(tracker, key)["days_left"] == 0
    assert _item(tracker, key)["status"] == "overdue"
    for state, attrs, reason in (
        ("unavailable", {}, "unavailable"),
        ("off", {}, "missing"),
        ("off", {"days": "abc"}, "invalid"),
        ("on", {"days": False, "invalid": True}, "invalid"),
    ):
        hass.states.async_set(key, state, attrs)
        await hass.async_block_till_done()
        assert _item(tracker, key)["reading_error"] == reason
        assert _item(tracker, key)["due"] is None
    for days in (0, 1, 3, 24):
        hass.states.async_set(key, "off", {"days": days})
        await hass.async_block_till_done()
        assert _item(tracker, key)["days_left"] == days
    assert _item(tracker, key)["status"] == "ok"
    assert not _item(tracker, key)["can_reset"]
    assert not tracker.history


async def test_smarttub_done_resets_the_reminder(hass, tracker, hass_ws_client, monkeypatch):
    entity = er.async_get(hass).async_get_or_create("binary_sensor", "smarttub", "water", translation_key="reminder")
    key = entity.entity_id
    hass.states.async_set(key, "on", {"days": 0})
    tracker.async_discover()
    item = _item(tracker, key)
    assert item["status"] == "overdue" and item["reset_service"] is False and item["reset_days"] is None

    # Without SmartTub's action: recorded, the item stays due (to confirm in the app), not reminded again.
    tracker._data["notified"][key] = "overdue"
    record = await tracker.async_done(key)
    assert record["reset"] == "app" and "reset_days" not in record
    assert _item(tracker, key)["status"] == "overdue"
    assert tracker._data["notified"][key] == "overdue"
    with pytest.raises(ResetError) as err:
        await tracker.async_done(key, reset_days=180)
    assert err.value.key == "reset_unavailable"
    with pytest.raises(ResetError):
        await tracker.async_done("sensor.robot_main_brush_time_left", reset_days=180)

    calls = []

    async def reset(call):
        calls.append(dict(call.data))
        hass.states.async_set(key, "off", {"days": call.data["days"]})

    hass.services.async_register("smarttub", "reset_reminder", reset)
    assert _item(tracker, key)["reset_service"] is True
    assert _item(tracker, key)["reset_main"] is None
    hass.config_entries.async_update_entry(tracker.entry, options={**tracker.entry.options, "smarttub_main": "here"})
    assert _item(tracker, key)["reset_main"] == "here"
    record = await tracker.async_done(key, reset_days=180)
    assert calls == [{"entity_id": key, "days": 180}]
    assert record["reset"] == "confirmed" and record["reset_days"] == 180
    await hass.async_block_till_done()
    item = _item(tracker, key)
    assert item["status"] == "ok" and item["days_left"] == 180 and item["reset_days"] == 180

    # Taken by SmartTub but not reported by the spa in time: recorded, said as not confirmed yet.
    async def silent(call):
        calls.append(dict(call.data))

    hass.services.async_register("smarttub", "reset_reminder", silent)

    async def not_in_time(_event, _timeout):
        return False

    monkeypatch.setattr("custom_components.maintenance.tracker._reported", not_in_time)
    assert (await tracker.async_done(key, reset_days=90))["reset"] == "unconfirmed"

    # Refused by SmartTub: nothing recorded.
    async def refused(call):
        raise HomeAssistantError("cloud down")

    hass.services.async_register("smarttub", "reset_reminder", refused)
    count = len(tracker.history)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "maintenance/done", "item": key, "days": 120})
    msg = await client.receive_json()
    assert not msg["success"] and msg["error"]["code"] == "reset_failed"
    await client.send_json_auto_id({"type": "maintenance/done", "item": key, "days": 10})
    assert not (await client.receive_json())["success"]
    assert len(tracker.history) == count
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call("maintenance", "done", {"item": key, "days": 120}, blocking=True)


async def test_smarttub_one_request_at_a_time(hass, tracker, monkeypatch, freezer):
    """A second request is refused while the first waits; an unconfirmed one is told, then the late cycle (#41)."""
    freezer.move_to("2026-12-24 10:00:00")
    entity = er.async_get(hass).async_get_or_create("binary_sensor", "smarttub", "filter", translation_key="reminder")
    key = entity.entity_id
    hass.states.async_set(key, "on", {"days": 0})
    tracker.async_discover()
    calls = []

    async def silent(call):
        calls.append(call.data["days"])

    hass.services.async_register("smarttub", "reset_reminder", silent)
    hass.services.async_register("smarttub", "snooze_reminder", silent)
    waiting, answer = asyncio.Event(), asyncio.Event()

    async def hold(_event, _timeout):
        waiting.set()
        await answer.wait()
        return False

    monkeypatch.setattr("custom_components.maintenance.tracker._reported", hold)
    first = hass.async_create_task(tracker.async_done(key, reset_days=45))
    await waiting.wait()
    for other in (
        tracker.async_done(key, reset_days=45),
        tracker.async_done(key),
        tracker.async_snooze(key, 20),
    ):
        with pytest.raises(ResetError) as err:
            await other
        assert err.value.key == "reset_in_progress"
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call("maintenance", "done", {"item": key, "days": 45}, blocking=True)
    answer.set()
    record = await first
    assert calls == [45] and len(tracker.history) == 1
    assert record["reset"] == "unconfirmed" and record["reset_days"] == 45
    assert _item(tracker, key)["asked"] == {"days": 45, "time": record["time"]}
    assert tracker.summary()["items"][0]["asked"]["days"] == 45

    # The spa reports the new cycle two days later: added to the line, which keeps saying it was not confirmed.
    freezer.move_to("2026-12-26 10:00:00")
    hass.states.async_set(key, "off", {"days": 43})
    await hass.async_block_till_done()
    late = tracker.history[0]
    assert late["reset"] == "unconfirmed" and late["time"] == record["time"]
    assert late["seen"]["days"] == 43 and late["seen"]["time"].startswith("2026-12-26")
    assert _item(tracker, key)["asked"] is None

    # The next cycles are not the answer to that request.
    hass.states.async_set(key, "off", {"days": 90})
    await hass.async_block_till_done()
    assert tracker.history[0]["seen"]["days"] == 43


async def test_smarttub_request_refused_leaves_the_way_free(hass, tracker):
    entity = er.async_get(hass).async_get_or_create("binary_sensor", "smarttub", "again", translation_key="reminder")
    hass.states.async_set(entity.entity_id, "on", {"days": 0})
    tracker.async_discover()

    async def refused(call):
        raise HomeAssistantError("cloud down")

    hass.services.async_register("smarttub", "reset_reminder", refused)
    for _ in range(2):
        with pytest.raises(ResetError) as err:
            await tracker.async_done(entity.entity_id, reset_days=45)
        assert err.value.key == "reset_failed"
    assert _item(tracker, entity.entity_id)["asked"] is None


async def test_smarttub_snooze_and_default_days(hass, tracker, hass_ws_client):
    registry = er.async_get(hass)
    clearray = registry.async_get_or_create(
        "binary_sensor",
        "smarttub",
        "spa-reminder-CLEARRAY",
        translation_key="reminder",
        original_name="Clearray Reminder",
    ).entity_id
    hass.states.async_set(clearray, "on", {"days": 0})
    tracker.async_discover()
    # Never seen starting a cycle: the documented count of a CLEARRAY bulb is offered.
    assert _item(tracker, clearray)["reset_days"] == 365
    assert _item(tracker, clearray)["snooze_service"] is False
    with pytest.raises(ResetError) as err:
        await tracker.async_snooze(clearray, 10)
    assert err.value.key == "snooze_unavailable"

    calls = []

    async def snooze(call):
        calls.append(dict(call.data))
        hass.states.async_set(clearray, "off", {"days": call.data["days"]})

    hass.services.async_register("smarttub", "snooze_reminder", snooze)
    result = await tracker.async_snooze(clearray, 20)
    assert result == {"item": clearray, "days": 20, "confirmed": True}
    assert calls == [{"entity_id": clearray, "days": 20}]
    await hass.async_block_till_done()
    assert _item(tracker, clearray)["days_left"] == 20
    assert not tracker.history  # A snooze is not a done.
    with pytest.raises(ResetError):
        await tracker.async_snooze("sensor.robot_main_brush_time_left", 20)

    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "maintenance/snooze", "item": clearray, "days": 30})
    msg = await client.receive_json()
    assert msg["success"] and msg["result"]["days"] == 30
    await client.send_json_auto_id({"type": "maintenance/snooze", "item": clearray, "days": 200})
    assert not (await client.receive_json())["success"]
    response = await hass.services.async_call(
        DOMAIN, "snooze", {"item": clearray, "days": 15}, blocking=True, return_response=True
    )
    assert response["confirmed"] is True


async def test_smarttub_snooze_keeps_the_cycle_and_is_not_news(hass, tracker, monkeypatch):
    key = (
        er.async_get(hass)
        .async_get_or_create("binary_sensor", "smarttub", "filter", translation_key="reminder")
        .entity_id
    )
    hass.states.async_set(key, "off", {"days": 3})
    tracker.async_discover()
    hass.states.async_set(key, "off", {"days": 180})  # Reset in the SmartTub app: a new 180-day cycle.
    await hass.async_block_till_done()
    hass.states.async_set(key, "on", {"days": 0})
    await hass.async_block_till_done()
    assert _item(tracker, key)["reset_days"] == 180
    tracker._data["notified"][key] = tracker._data["told"][key] = "overdue"
    events = []
    hass.bus.async_listen("maintenance_due", events.append)

    async def snooze(call):
        hass.states.async_set(key, "off", {"days": call.data["days"]})
        # The tracker sees the new count before the snooze returns (as on recent Home Assistant): not news either.
        await hass.async_block_till_done()

    hass.services.async_register("smarttub", "snooze_reminder", snooze)
    assert (await tracker.async_snooze(key, 60))["confirmed"]
    await hass.async_block_till_done()
    # A snooze is no new cycle: the reset still offers 180 days.
    assert _item(tracker, key)["reset_days"] == 180
    assert (await tracker.async_snooze(key, 10))["confirmed"]
    await hass.async_block_till_done()
    # Snoozed for 10 days: soon, but on purpose — no event, no reminder about it.
    assert _item(tracker, key)["status"] == "soon"
    assert not events
    assert tracker._data["notified"][key] == "soon"
    assert await tracker.async_remind_now() == 0

    # A count already there before the call proves nothing: not confirmed.
    async def silent(call):
        pass

    hass.services.async_register("smarttub", "snooze_reminder", silent)
    waited = []

    async def not_in_time(_event, timeout):
        waited.append(timeout)
        return False

    monkeypatch.setattr("custom_components.maintenance.tracker._reported", not_in_time)
    assert (await tracker.async_snooze(key, 10))["confirmed"] is False
    assert waited

    # With days, an unknown item is unknown (not "only a SmartTub reminder").
    with pytest.raises(KeyError):
        await tracker.async_done("sensor.nothing_here", reset_days=180)


async def test_smarttub_actions_validate_and_tell(hass, tracker, hass_ws_client):
    """The actions refuse what SmartTub cannot do, and say why in Home Assistant's language."""
    from homeassistant.exceptions import ServiceValidationError

    key = (
        er.async_get(hass).async_get_or_create("binary_sensor", "smarttub", "tub", translation_key="reminder").entity_id
    )
    hass.states.async_set(key, "on", {"days": 0})
    tracker.async_discover()
    # days on anything but a SmartTub reminder.
    with pytest.raises(ServiceValidationError) as err:
        await hass.services.async_call(
            DOMAIN, "done", {"item": "sensor.robot_main_brush_time_left", "days": 180}, blocking=True
        )
    assert err.value.translation_key == "reset_not_supported"
    # Out of SmartTub's ranges: refused by the schema, before anything is called.
    for action, days in (("done", 29), ("done", 366), ("snooze", 9), ("snooze", 121)):
        with pytest.raises(Exception):  # noqa: B017 — vol.Invalid or its Home Assistant wrapper
            await hass.services.async_call(DOMAIN, action, {"item": key, "days": days}, blocking=True)
    with pytest.raises(ServiceValidationError) as err:
        await hass.services.async_call(DOMAIN, "snooze", {"item": "sensor.nothing", "days": 10}, blocking=True)
    assert err.value.translation_key == "unknown_item"
    with pytest.raises(ServiceValidationError) as err:
        await hass.services.async_call(DOMAIN, "snooze", {"item": key, "days": 10}, blocking=True)
    assert err.value.translation_key == "snooze_unavailable"

    async def refused(call):
        raise HomeAssistantError("cloud down")

    hass.services.async_register("smarttub", "snooze_reminder", refused)
    with pytest.raises(HomeAssistantError) as err:
        await hass.services.async_call(DOMAIN, "snooze", {"item": key, "days": 10}, blocking=True)
    assert err.value.translation_key == "snooze_failed"
    assert err.value.translation_placeholders == {"error": "cloud down"}
    # A refused snooze leaves nothing behind: the next count it sees still starts a cycle.
    assert "snoozed_to" not in tracker._data["smarttub"].get(key, {})

    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "maintenance/snooze", "item": "sensor.nothing", "days": 10})
    assert (await client.receive_json())["error"]["code"] == "not_found"
    await client.send_json_auto_id({"type": "maintenance/snooze", "item": key, "days": 10})
    msg = await client.receive_json()
    assert msg["error"]["code"] == "snooze_failed" and msg["error"]["message"] == "cloud down"


async def test_smarttub_reset_survives_a_restart(hass, tracker):
    """The count a reminder last started from is kept on disk with its due date."""
    key = (
        er.async_get(hass)
        .async_get_or_create("binary_sensor", "smarttub", "keep", translation_key="reminder")
        .entity_id
    )
    hass.states.async_set(key, "off", {"days": 2})
    tracker.async_discover()
    hass.states.async_set(key, "off", {"days": 90})
    await hass.async_block_till_done()
    anchor = tracker._data["smarttub"][key]
    assert anchor["period"] == 90 and anchor["days"] == 90
    # Rediscovered (a restart reloads the same data): the same period and due date, nothing moved.
    due = anchor["due"]
    tracker.async_discover()
    assert tracker._data["smarttub"][key] == {"days": 90, "due": due, "period": 90}
    # A count going down is the same cycle: the period stays.
    hass.states.async_set(key, "off", {"days": 89})
    await hass.async_block_till_done()
    assert tracker._data["smarttub"][key]["period"] == 90
    assert _item(tracker, key)["reset_days"] == 90


async def test_smarttub_reset_in_the_app_tells_the_next_due(hass, tracker, freezer):
    """Reset in the SmartTub app after it was told overdue: its next due is told again."""
    key = (
        er.async_get(hass).async_get_or_create("binary_sensor", "smarttub", "app", translation_key="reminder").entity_id
    )
    hass.states.async_set(key, "off", {"days": 1})
    tracker.async_discover()
    events = []
    hass.bus.async_listen("maintenance_due", events.append)
    hass.states.async_set(key, "on", {"days": 0})
    await hass.async_block_till_done()
    assert [e.data["status"] for e in events] == ["overdue"]
    hass.states.async_set(key, "off", {"days": 30})  # Reset in the app.
    await hass.async_block_till_done()
    assert key not in tracker._data["told"]
    hass.states.async_set(key, "on", {"days": 0})
    await hass.async_block_till_done()
    assert [e.data["status"] for e in events] == ["overdue", "overdue"]


async def test_task_due_at_a_level(hass: HomeAssistant, tracker, freezer):
    """Due when the sensor reaches the level, quiet while it settles after Done, what it read before and after kept."""
    from pytest_homeassistant_custom_component.common import async_capture_events, async_fire_time_changed

    async def reads(value) -> None:
        hass.states.async_set("sensor.soiling_loss", str(value), {"unit_of_measurement": "%"})
        await hass.async_block_till_done()

    async def later(days: int) -> None:
        freezer.tick(timedelta(days=days))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()

    await reads(1)
    fields = {"name": "Clean the solar panels", "every": 3, "unit": "level", "source": "sensor.soiling_loss"}
    response = await hass.services.async_call(DOMAIN, "add_task", fields, blocking=True, return_response=True)
    await hass.async_block_till_done()
    item_id = response["item"]
    item = _item(tracker, item_id)
    assert (item["status"], item["reading"], item["counter_unit"], item["direction"]) == ("ok", 1, "%", "above")
    assert hass.states.get("sensor.clean_the_solar_panels_remaining") is None
    events = async_capture_events(hass, "maintenance_due")
    await reads(2.6)
    assert _item(tracker, item_id)["status"] == "soon"
    await reads(3)
    assert _item(tracker, item_id)["status"] == "overdue"
    assert hass.states.get("binary_sensor.clean_the_solar_panels_due").state == "on"
    # The rain did it: no longer due, and told again the next time.
    await reads(1)
    assert _item(tracker, item_id)["status"] == "ok"
    await reads(5)
    assert [e.data["status"] for e in events] == ["soon", "overdue", "overdue"]

    record = await tracker.async_done(item_id)
    assert (record["before"], record["unit"]) == (5, "%")
    assert _item(tracker, item_id)["status"] == "ok", "the sensor has not shown it yet"
    await later(2)
    await reads(1.2)
    await later(6)
    assert tracker.history[0]["after"] == 1.2
    # Back up later: due again, without waiting for the end of the settling days.
    await reads(4)
    assert _item(tracker, item_id)["status"] == "overdue"

    # Done, but nothing changed: due again after the settling days.
    await tracker.async_done(item_id)
    await later(13)
    assert _item(tracker, item_id)["status"] == "ok"
    await later(1)
    assert _item(tracker, item_id)["status"] == "overdue"
    hass.states.async_set("sensor.soiling_loss", "unavailable")
    assert _item(tracker, item_id)["status"] == "unavailable"
    await tracker.async_done(item_id)
    assert "before" not in tracker.history[0]


async def test_a_level_from_above_and_changed(hass: HomeAssistant, tracker):
    import voluptuous as vol

    hass.states.async_set("sensor.softener_salt", "40", {"unit_of_measurement": "%"})
    task = tracker.save_task(
        {"name": "Salt", "every": 20, "unit": "level", "direction": "below", "source": "sensor.softener_salt"}
    )
    item_id = f"task:{task['id']}"
    assert _item(tracker, item_id)["status"] == "ok"
    hass.states.async_set("sensor.softener_salt", "20", {"unit_of_measurement": "%"})
    assert _item(tracker, item_id)["status"] == "overdue"
    tracker.save_task({"id": task["id"], "every": 10, "unit": "level"})
    assert _item(tracker, item_id)["status"] == "ok"
    # A calendar task again: nothing of the level stays.
    changed = tracker.save_task({"id": task["id"], "every": 3, "unit": "months"})
    assert not {"source", "direction", "counter_unit", "settling", "measure"} & set(changed)
    assert _item(tracker, item_id)["due"]
    for wrong in ({"every": 3}, {"every": 2_000_000, "source": "sensor.x"}):
        with pytest.raises(vol.Invalid):
            await hass.services.async_call(DOMAIN, "add_task", {"name": "x", "unit": "level", **wrong}, blocking=True)
    cold = {"name": "Frost", "every": -5, "unit": "level", "direction": "below", "source": "sensor.softener_salt"}
    await hass.services.async_call(DOMAIN, "add_task", cold, blocking=True)
