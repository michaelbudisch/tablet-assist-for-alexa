"""Authenticated, per-tablet HA WebSocket push for native microphone settings.

Only the owner of an enrolled tablet (or an HA administrator) can subscribe.
No tokens, audio, room assignments or personal data are pushed. On
disconnect the Android client falls back to authenticated REST polling.
"""
import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .const import DOMAIN
from .relay.relay_wake_devices import KEY, SETTINGS_SIGNAL

COMMAND = DOMAIN + "/device_settings_subscribe"


def settings_payload(device, revision=0):
    return {
        "device_id": device["device_id"],
        "tablet_name": device.get("room", "TAFA Tablet"),
        "revision": revision,
        "muted": device.get("muted", False),
        "voice_mode": device.get("voice_mode", "wake"),
        "audio_output_mode": device.get("audio_output_mode", "auto"),
        "followup_limit": device.get("followup_limit", 3),
        "followup_wait_ms": device.get("followup_wait_ms", 6000),
        "keepalive_enabled": device.get("keepalive_enabled", False),
        "camera_refresh_seconds": device.get("camera_refresh_seconds", 2),
        "camera_motion": device.get("camera_motion", False),
        "camera_approach": device.get("camera_approach", False),
        "approach_threshold": device.get("approach_threshold", 25),
        "approach_hold": device.get("approach_hold", 4),
        "camera_lens": device.get("camera_lens", "auto"),
        "voice_diagnostics_enabled": device.get("voice_diagnostics_enabled", True),
        "ui_language": device.get("ui_language", "system"),
        "brightness": device.get("brightness", 80),
        "screen_awake": device.get("screen_awake", True),
        "display_control_enabled": device.get("display_control_enabled", False),
        "word": device.get("word", "Hey Jarvis"),
        "mic_gain": device.get("mic_gain", 100),
        "strict": device.get("strict", 1),
        "cooldown": device.get("cooldown", 12),
        "hold": device.get("hold", 50),
        "pause_ms": device.get("pause_ms", 1700),
    }


@websocket_api.websocket_command({
    vol.Required("type"): COMMAND,
    vol.Required("device_id"): vol.Match(r"^[a-f0-9]{32}$"),
})
@websocket_api.async_response
async def device_settings_subscribe(hass, connection, msg):
    controller = hass.data.get(DOMAIN, {}).get(KEY)
    if controller is None:
        connection.send_error(msg["id"], "not_ready", "TAFA device service unavailable")
        return
    user = connection.user
    identifier = msg["device_id"]
    device = controller.devices.get(identifier)
    if (not user or not user.is_active or not device
            or not controller.allowed(user, device)):
        connection.send_error(msg["id"], "unauthorized", "Unknown or unauthorized device")
        return

    def on_device_change(changed_id):
        if changed_id != identifier:
            return
        current = controller.devices.get(identifier)
        if not current or not controller.allowed(user, current):
            return
        connection.send_event(msg["id"], settings_payload(current, controller.revisions.get(identifier, 0)))

    unsubscribe = async_dispatcher_connect(hass, SETTINGS_SIGNAL, on_device_change)
    connection.subscriptions[msg["id"]] = unsubscribe
    connection.send_result(msg["id"], {"subscribed": True})
    on_device_change(identifier)
