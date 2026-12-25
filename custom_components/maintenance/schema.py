"""What a task may hold, checked the same way by the actions and the panel."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from .const import MAX_EVERY, MAX_EVERY_USAGE, UNIT_LEVEL, UNIT_USAGE


def valid_task(task: dict[str, Any]) -> dict[str, Any]:
    """Days, weeks and months up to 999 (whole); a counter needs its sensor, and goes up to a million; a level too,
    on either side of zero."""
    if task.get("unit") == UNIT_LEVEL:
        if not task.get("source"):
            raise vol.Invalid("a task due at a level needs its sensor (source)", path=["source"])
        if not abs(task["every"]) <= MAX_EVERY_USAGE:
            raise vol.Invalid(f"every: between -{MAX_EVERY_USAGE} and {MAX_EVERY_USAGE}", path=["every"])
    elif task.get("unit") == UNIT_USAGE:
        if not task.get("source"):
            raise vol.Invalid("a task counted by a sensor needs its sensor (source)", path=["source"])
        if not 0 < task["every"] <= MAX_EVERY_USAGE:
            raise vol.Invalid(f"every: between 0 and {MAX_EVERY_USAGE}", path=["every"])
    elif task.get("every") is not None and not (task["every"] % 1 == 0 and 1 <= task["every"] <= MAX_EVERY):
        raise vol.Invalid(f"every: a whole number from 1 to {MAX_EVERY}", path=["every"])
    return task
