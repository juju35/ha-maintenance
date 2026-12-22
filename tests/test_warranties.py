"""Warranties: their end, the reminder, the calendar, the panel's commands and the files kept."""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.maintenance.const import DOMAIN, MAX_WARRANTY_FILE
from custom_components.maintenance.warranties import WARRANTY_SCHEMA

NOW = "2026-12-22 10:00:00+01:00"
WASHER = {"name": "Washing machine", "type": "washer", "bought": "2025-01-14", "months": 24}
PDF = b"%PDF-1.7 an invoice"


@pytest.fixture
async def tracker(hass: HomeAssistant, freezer):
    freezer.move_to(NOW)
    await hass.config.async_set_time_zone("Europe/Paris")
    assert await async_setup_component(hass, "http", {})
    entry = MockConfigEntry(domain=DOMAIN, options={"notify_service": "notify.phone"})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry.runtime_data


def _save(tracker, **fields):
    return tracker.save_warranty(WARRANTY_SCHEMA({**WASHER, **fields}))


async def test_end_and_status(hass: HomeAssistant, tracker):
    """The end is the purchase plus the length; soon within its own reminder, expired the day after."""
    _save(tracker)
    _save(tracker, name="Fridge", bought="2025-06-20")
    _save(tracker, name="TV", bought="2024-12-21")
    _save(tracker, name="Oven", bought="2024-12-22")
    found = {w["name"]: (w["end"], w["days_left"], w["status"]) for w in tracker.warranties()}
    assert found == {
        "Washing machine": ("2027-01-14", 23, "soon"),
        "Fridge": ("2027-06-20", 180, "ok"),
        "TV": ("2026-12-21", -1, "expired"),
        "Oven": ("2026-12-22", 0, "soon"),
    }
    assert [w["name"] for w in tracker.warranties()] == ["Oven", "Washing machine", "Fridge", "TV"]
    state = hass.states.get("sensor.maintenance_warranties_ending_soon")
    assert state.state == "2"


async def test_reminded_once_then_after_a_snooze(hass: HomeAssistant, tracker, freezer):
    calls = async_mock_service(hass, "notify", "phone")
    warranty = _save(tracker)
    assert await tracker.async_remind_now() == 1
    assert "Washing machine — warranty until 2027-01-14" in calls[0].data["message"]
    assert await tracker.async_remind_now() == 0
    assert tracker.snooze_warranty(warranty["id"], 7) == "2026-12-29"
    assert tracker.warranties()[0]["snoozed"] == "2026-12-29"
    assert await tracker.async_remind_now() == 0
    freezer.move_to("2026-12-29 10:00:00+01:00")
    assert tracker.warranties()[0]["snoozed"] is None
    assert await tracker.async_remind_now() == 1
    # A longer warranty: told again before its new end only.
    _save(tracker, id=warranty["id"], months=36)
    assert await tracker.async_remind_now() == 0


async def test_calendar(hass: HomeAssistant, tracker):
    _save(tracker)
    start = dt_util.now()
    answer = await hass.services.async_call(
        "calendar",
        "get_events",
        {
            "entity_id": "calendar.maintenance_due_dates",
            "start_date_time": start,
            "end_date_time": start + timedelta(days=40),
        },
        blocking=True,
        return_response=True,
    )
    events = answer["calendar.maintenance_due_dates"]["events"]
    assert [(e["start"], e["summary"]) for e in events] == [
        ("2027-01-14", "Washing machine — warranty until 2027-01-14")
    ]


async def test_commands(hass: HomeAssistant, tracker, hass_ws_client):
    client = await hass_ws_client(hass)

    async def send(kind, **fields):
        await client.send_json_auto_id({"type": f"{DOMAIN}/{kind}", **fields})
        return await client.receive_json()

    saved = await send(
        "warranty", warranty={**WASHER, "support": "+33 1 23 45 67 89", "invoice": "https://a.example/i"}
    )
    warranty_id = saved["result"]["id"]
    state = (await send("state"))["result"]["warranties"]
    assert [(w["id"], w["percent"], w["files"]) for w in state] == [(warranty_id, 3, [])]
    # Nothing but a phone number or a web address is ever turned into a link.
    for field in ("support", "invoice", "manual"):
        bad = await send("warranty", warranty={**WASHER, field: "javascript:alert(1)"})
        assert (bad["error"]["code"], bad["error"]["message"]) == ("invalid", field)
    assert (await send("warranty", warranty={**WASHER, "bought": "2026-13-45"}))["error"]["message"] == "bought"
    assert (await send("snooze_warranty", warranty="nope"))["error"]["code"] == "not_found"
    assert (await send("delete_warranty", warranty=warranty_id))["result"] == {"removed": True}
    assert (await send("state"))["result"]["warranties"] == []


async def test_files(hass: HomeAssistant, tracker, hass_client, hass_client_no_auth, hass_read_only_access_token):
    warranty = _save(tracker)
    url = f"/api/{DOMAIN}/warranty/{warranty['id']}/invoice"
    folder = Path(hass.config.path(".storage", "maintenance_files"))
    client = await hass_client()
    try:
        assert (await client.get(url)).status == 404
        assert (await client.post(url, data=b"<html><script>1</script>")).status == 415
        assert (await client.post(url, data=b"%PDF-" + b"0" * MAX_WARRANTY_FILE)).status == 413
        assert (await client.post(url.replace("invoice", "other"), data=PDF)).status == 404
        assert (await client.post(url, data=PDF)).status == 200
        answer = await client.get(url)
        assert (answer.status, await answer.read()) == (200, PDF)
        assert answer.headers["Content-Type"] == "application/pdf"
        assert answer.headers["X-Content-Type-Options"] == "nosniff"
        assert tracker.warranties()[0]["files"] == ["invoice"]
        # Another kind of file takes its place, and the old one goes.
        assert (await client.post(url, data=b"\xff\xd8\xff a photo")).status == 200
        assert [p.suffix for p in folder.iterdir()] == [".jpg"]
        # Administrators only.
        other = await hass_client_no_auth()
        assert (await other.get(url)).status == 401
        headers = {"Authorization": f"Bearer {hass_read_only_access_token}"}
        assert (await other.get(url, headers=headers)).status == 403
        assert await tracker.async_remove_warranty(warranty["id"])
        assert list(folder.iterdir()) == []
    finally:
        for left in folder.glob("*") if folder.is_dir() else []:
            left.unlink()
