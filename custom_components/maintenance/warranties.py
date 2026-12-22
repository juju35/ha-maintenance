"""Warranties of the home's equipment: when each one ends, its invoice, its manual and the after-sales contact.

Kept with the tasks in the tracker's store. The invoice and the manual are a web address, or a file kept in
`.storage/maintenance_files` (so in Home Assistant's backups), served to administrators only.
"""

from __future__ import annotations

import logging
import re
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import voluptuous as vol
from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.util import dt as dt_util

from .const import (
    DEFAULT_WARRANTY_REMIND,
    DOMAIN,
    MAX_WARRANTY_FILE,
    MAX_WARRANTY_MONTHS,
    STATUS_OK,
    STATUS_SOON,
    WARRANTY_DOCUMENTS,
    WARRANTY_EXPIRED,
    WARRANTY_TYPES,
)

_LOGGER = logging.getLogger(__name__)

FILES_DIR = "maintenance_files"
# The kinds of file kept, by their first bytes: what the browser says is not trusted, and nothing that runs (HTML,
# SVG) is ever served.
FILE_KINDS = (
    (b"%PDF-", "application/pdf", "pdf"),
    (b"\x89PNG\r\n\x1a\n", "image/png", "png"),
    (b"\xff\xd8\xff", "image/jpeg", "jpg"),
)
FILE_TYPES = {suffix: mime for _, mime, suffix in FILE_KINDS}
_PHONE = re.compile(r"^\+?[\d\s().\-/]{3,30}$")


def web_address(value: Any) -> str:
    """An http(s) address, or nothing."""
    text = cv.string(value).strip()
    return "" if not text else vol.All(cv.url, vol.Length(max=1000))(text)


def support_contact(value: Any) -> str:
    """A phone number or an http(s) address, or nothing."""
    text = cv.string(value).strip()
    return text if _PHONE.match(text) else web_address(text)


WARRANTY_SCHEMA = vol.Schema(
    {
        vol.Optional("id"): str,
        vol.Required("name"): vol.All(str, vol.Strip, vol.Length(min=1, max=80)),
        vol.Optional("device_id"): vol.Any(None, str),
        vol.Optional("type", default="other"): vol.In(WARRANTY_TYPES),
        vol.Required("bought"): vol.All(cv.date, lambda d: d.isoformat()),
        vol.Required("months"): vol.All(vol.Coerce(int), vol.Range(min=1, max=MAX_WARRANTY_MONTHS)),
        vol.Optional("remind", default=DEFAULT_WARRANTY_REMIND): vol.All(vol.Coerce(int), vol.Range(min=0, max=365)),
        vol.Optional("support", default=""): support_contact,
        vol.Optional("invoice", default=""): web_address,
        vol.Optional("manual", default=""): web_address,
    }
)


def warranty_item(warranty: dict[str, Any], end: date, today: date) -> dict[str, Any]:
    """A warranty as the panel shows it: its end, the days left, the share left and its status."""
    bought = date.fromisoformat(warranty["bought"])
    left = (end - today).days
    status = WARRANTY_EXPIRED if left < 0 else STATUS_SOON if left <= warranty["remind"] else STATUS_OK
    snoozed = warranty.get("snoozed")
    return {
        **warranty,
        "end": end.isoformat(),
        "days_left": left,
        "percent": max(0, min(100, round(left / max(1, (end - bought).days) * 100))),
        "status": status,
        "files": sorted(warranty.get("files", {})),
        "snoozed": snoozed if snoozed and snoozed > today.isoformat() else None,
    }


def file_kind(content: bytes) -> str | None:
    """The suffix a file is kept with, from its first bytes; None when it is not a PDF, a PNG or a JPEG."""
    return next((suffix for magic, _, suffix in FILE_KINDS if content.startswith(magic)), None)


def file_path(hass: HomeAssistant, warranty_id: str, document: str, suffix: str) -> Path:
    return Path(hass.config.path(".storage", FILES_DIR, f"{warranty_id}_{document}.{suffix}"))


def write_file(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)


def remove_files(paths: list[Path]) -> None:
    for path in paths:
        try:
            path.unlink(missing_ok=True)
        except OSError as err:
            _LOGGER.warning("Maintenance: %s could not be deleted: %s", path.name, err)


def snooze_day(days: int) -> str:
    return (dt_util.now().date() + timedelta(days=days)).isoformat()


class WarrantyFileView(HomeAssistantView):
    """The invoice or the manual kept with a warranty: GET it, POST a new one, DELETE it. Administrators only."""

    url = f"/api/{DOMAIN}/warranty/{{warranty_id}}/{{document}}"
    name = f"api:{DOMAIN}:warranty"

    def _target(self, request: web.Request, warranty_id: str, document: str):
        """The tracker and the warranty asked for, once the user and the names are checked."""
        if not request["hass_user"].is_admin:
            raise web.HTTPForbidden
        hass: HomeAssistant = request.app["hass"]
        entries = hass.config_entries.async_loaded_entries(DOMAIN)
        tracker = entries[0].runtime_data if entries else None
        warranty = tracker.warranty(warranty_id) if tracker else None
        if warranty is None or document not in WARRANTY_DOCUMENTS:
            raise web.HTTPNotFound
        return tracker, warranty

    async def get(self, request: web.Request, warranty_id: str, document: str) -> web.StreamResponse:
        tracker, warranty = self._target(request, warranty_id, document)
        suffix = warranty.get("files", {}).get(document)
        if suffix not in FILE_TYPES:
            raise web.HTTPNotFound
        path = file_path(tracker.hass, warranty["id"], document, suffix)
        if not await tracker.hass.async_add_executor_job(path.is_file):
            raise web.HTTPNotFound
        return web.FileResponse(
            path,
            headers={
                "Content-Type": FILE_TYPES[suffix],
                "Content-Disposition": f'inline; filename="{document}.{suffix}"',
                "X-Content-Type-Options": "nosniff",
                "Cache-Control": "private, no-store",
            },
        )

    async def post(self, request: web.Request, warranty_id: str, document: str) -> web.Response:
        tracker, warranty = self._target(request, warranty_id, document)
        # Home Assistant caps a request at 16 MB; the file is read no further than its own limit.
        content = await request.content.read(MAX_WARRANTY_FILE + 1) if request.can_read_body else b""
        while len(content) <= MAX_WARRANTY_FILE and (more := await request.content.read(MAX_WARRANTY_FILE)):
            content += more
        if len(content) > MAX_WARRANTY_FILE:
            return self.json_message("The file is larger than 10 MB", 413, "too_large")
        if (suffix := file_kind(content)) is None:
            return self.json_message("Not a PDF, a PNG or a JPEG", 415, "bad_type")
        await tracker.async_keep_file(warranty["id"], document, suffix, content)
        return self.json({"document": document})

    async def delete(self, request: web.Request, warranty_id: str, document: str) -> web.Response:
        tracker, warranty = self._target(request, warranty_id, document)
        await tracker.async_drop_files(warranty["id"], [document])
        return self.json({"document": document})
