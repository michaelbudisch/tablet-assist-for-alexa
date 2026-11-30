"""Admin-only, read-only WebSocket view of short-lived voice traces."""
import voluptuous as vol
from homeassistant.components import websocket_api
from .const import DOMAIN


@websocket_api.websocket_command({
    vol.Required("type"): DOMAIN + "/voice_diagnostics",
    vol.Optional("limit", default=20): vol.All(vol.Coerce(int), vol.Range(min=1, max=48)),
})
@websocket_api.require_admin
@websocket_api.async_response
async def voice_diagnostics_command(hass, connection, msg):
    store = hass.data.get(DOMAIN, {}).get("voice_diagnostics")
    if store is None:
        connection.send_error(msg["id"], "not_ready", "TAFA diagnostics unavailable.")
        return
    connection.send_result(msg["id"], {
        "items": store.snapshot(msg["limit"]),
        "retention_seconds": store.ttl_seconds,
        "capacity": store.capacity,
        "correlation_note": "Wakeword, STT, native state confirmation and TTS remain separate unless a shared request ID exists.",
        "transcripts_stored": False,
        "statistics": store.statistics(),
    })
