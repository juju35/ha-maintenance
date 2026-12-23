"""Who may call what: automations run without a user and are always allowed."""

from __future__ import annotations

from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import Unauthorized


async def require_admin(hass: HomeAssistant, context: Context) -> None:
    """Refuse a call made by a user who is not an administrator."""
    if context.user_id is None:
        return
    user = await hass.auth.async_get_user(context.user_id)
    if user is None or not user.is_admin:
        raise Unauthorized(context=context)
