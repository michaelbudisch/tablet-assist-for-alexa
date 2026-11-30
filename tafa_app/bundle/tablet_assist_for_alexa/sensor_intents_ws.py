"""Admin-only Home Assistant WebSocket API for persistent sensor intents."""
import voluptuous as vol
from homeassistant.components import websocket_api

from .const import DOMAIN

@websocket_api.websocket_command({
    vol.Required("type"): DOMAIN + "/sensor_intents",
    vol.Required("action"): vol.In(("list", "preview", "audit_legacy", "upsert", "delete", "toggle")),
    vol.Optional("intent_id", default=""): vol.All(str, vol.Length(max=32)),
    vol.Optional("entry", default={}): dict,
})
@websocket_api.require_admin
@websocket_api.async_response
async def sensor_intents_command(hass, connection, msg):
    entries = hass.data.get(DOMAIN, {})
    manager = next((value.sensor_intents for value in entries.values()
                    if getattr(value, "sensor_intents", None) is not None), None)
    if manager is None:
        connection.send_error(msg["id"], "not_ready", "TAFA Sensor-Intents nicht bereit.")
        return
    try:
        action = msg["action"]
        if action == "list":
            result = manager.snapshot()
        elif action == "preview":
            options = msg["entry"]
            if set(options) - {"pattern", "phrase", "ignore_id"}:
                raise ValueError("Unbekannte Vorschau-Eingabe.")
            result = manager.preview(**options)
        elif action == "audit_legacy":
            from .legacy_intent_audit import legacy_audit
            result = await legacy_audit(hass, manager)
        else:
            result = await manager.edit(action, msg["intent_id"], msg["entry"])
    except (TypeError, ValueError) as exc:
        # Return a short, bounded validation error to the authenticated admin.
        connection.send_error(msg["id"], "invalid_input", str(exc)[:180])
        return
    connection.send_result(msg["id"], result)
