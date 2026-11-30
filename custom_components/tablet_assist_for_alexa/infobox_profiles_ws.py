"""Home Assistant administrator-only infobox presentation editor API."""
import voluptuous as vol
from homeassistant.components import websocket_api

from .const import DOMAIN

COMMAND = DOMAIN + "/infobox_profiles"


@websocket_api.require_admin
@websocket_api.websocket_command({
    vol.Required("type"): COMMAND,
    vol.Required("action"): vol.In(("list", "save", "reset")),
    vol.Optional("template_id", default=""): vol.All(str, vol.Length(max=32)),
    vol.Optional("settings", default={}): dict,
})
@websocket_api.async_response
async def infobox_profiles_command(hass, connection, msg):
    profiles = hass.data.get(DOMAIN, {}).get("infobox_profiles")
    if profiles is None:
        connection.send_error(msg["id"], "not_ready", "Infobox-Einstellungen nicht verfügbar")
        return
    try:
        if msg["action"] == "list":
            result = profiles.snapshot()
        else:
            result = await profiles.edit(msg["action"], msg["template_id"], msg["settings"])
    except (ValueError, TypeError) as exc:
        connection.send_error(msg["id"], "invalid_input", str(exc)[:160])
        return
    connection.send_result(msg["id"], result)
