"""Opt-in dashboard tablet settings without opening admin-only Supervisor Ingress.

Normal users edit only their own enrolled tablets. Native Android REST
configuration and Ambient profile synchronization remain unchanged by the
dashboard-visibility option.
"""
import re
import voluptuous as vol
from homeassistant.components import websocket_api
from .const import DOMAIN
from .relay.relay_wake_devices import KEY

COMMAND = DOMAIN + "/tablet_settings_access"
ID = re.compile(r"^[a-f0-9]{32}$")
EDITABLE = frozenset({
    "word", "muted", "voice_mode", "audio_output_mode", "followup_limit",
    "mic_gain", "strict", "cooldown", "hold", "pause_ms", "brightness",
    "screen_awake", "display_control_enabled", "followup_wait_ms",
    "keepalive_enabled", "camera_refresh_seconds", "camera_motion",
    "camera_approach", "approach_threshold", "approach_hold", "camera_lens",
    "voice_diagnostics_enabled", "ui_language",
})

def user_tablet_settings_enabled(hass, user):
    if user is None or not user.is_active:
        return False
    if user.is_admin:
        return True
    entries = hass.config_entries.async_entries(DOMAIN)
    return len(entries) == 1 and entries[0].options.get("allow_user_tablet_settings") is True

@websocket_api.websocket_command({
    vol.Required("type"): COMMAND,
    vol.Required("action"): vol.In(("get", "configure")),
    vol.Optional("device_id"): str,
    vol.Optional("settings"): dict,
})
@websocket_api.async_response
async def tablet_settings_access(hass, connection, msg):
    user = connection.user
    allowed = user_tablet_settings_enabled(hass, user)
    if msg["action"] == "get":
        connection.send_result(msg["id"], {"allowed": allowed})
        return
    if not allowed:
        connection.send_error(msg["id"], "unauthorized", "Tablet settings not enabled")
        return
    identifier, settings = msg.get("device_id"), msg.get("settings")
    if (not isinstance(identifier, str) or not ID.fullmatch(identifier)
            or not isinstance(settings, dict) or not 1 <= len(settings) <= 12
            or set(settings) - EDITABLE):
        connection.send_error(msg["id"], "invalid_settings", "Unsupported tablet settings")
        return
    controller = hass.data.get(DOMAIN, {}).get(KEY)
    if controller is None:
        connection.send_error(msg["id"], "not_ready", "Tablet service unavailable")
        return
    try:
        # Device ownership, validation, persistence and push are checked by HA.
        result = await controller.handle(user, "configure", identifier, {"settings": settings})
    except PermissionError:
        connection.send_error(msg["id"], "unauthorized", "Tablet not owned by user")
        return
    except KeyError:
        connection.send_error(msg["id"], "not_found", "Tablet not registered")
        return
    except (ValueError, TypeError):
        connection.send_error(msg["id"], "invalid_settings", "Invalid tablet setting value")
        return
    connection.send_result(msg["id"], result)
