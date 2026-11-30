"""Scoped TAFA infobox notifications for paired dashboard tablets.

The bus remains private to Home Assistant. Unprivileged clients receive
only bounded presentation fields for their paired TAFA devices, with camera
access checked against Home Assistant's normal entity permissions.
"""
import re
import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import callback
from homeassistant.auth.permissions.const import POLICY_READ
from .const import DOMAIN
from .visual_ws import _paired_devices

COMMAND = DOMAIN + "/notice_subscribe"
CAMERA_ID = re.compile(r"^camera\.[a-z0-9_]+$")
SWITCH_ENTITY = re.compile(r"^(?:light|switch|input_boolean)\.[a-z0-9_]+$")
HEATING_SENSOR = re.compile(r"^sensor\.[a-z0-9_]+$")
HEATING_KEYS = frozenset(("oil_volume", "oil_days", "oil_daily", "oil_reserve",
                         "flow", "return", "outside", "spread"))
WASTE_KEYS = frozenset(("restmuell", "bioabfall", "papier", "wertstoff"))


@websocket_api.websocket_command({vol.Required("type"): COMMAND})
@websocket_api.async_response
async def notice_subscribe(hass, connection, msg):
    user = connection.user
    data = hass.data.get(DOMAIN, {})
    controller = data.get("wake_devices_dynamic")
    transport = data.get("room_audio")
    if not user or not user.is_active or controller is None or transport is None:
        connection.send_error(msg["id"], "not_ready", "TAFA device registry unavailable")
        return
    devices = _paired_devices(hass, user, controller, transport)
    if not devices:
        connection.send_error(msg["id"], "unauthorized", "No paired TAFA device")
        return

    @callback
    def on_notice(event):
        current = _paired_devices(hass, user, controller, transport)
        if not current:
            return
        raw = event.data
        if not isinstance(raw, dict):
            return
        title, message = raw.get("title"), raw.get("message")
        if not isinstance(title, str) or not isinstance(message, str):
            return
        if not (0 < len(title) <= 100 and len(message) <= 2000):
            return
        target_id = raw.get("device_id")
        target_room = raw.get("room")
        if target_id and target_id not in {d["device_id"] for d in current}:
            return
        rooms = {d["room"].casefold() for d in current} | {
            d["label"].casefold() for d in current
        }
        if target_room and (not isinstance(target_room, str)
                            or target_room.casefold() not in rooms):
            return
        camera = raw.get("camera") or ""
        if camera:
            if not isinstance(camera, str) or not CAMERA_ID.fullmatch(camera):
                return
            if not user.is_admin and not user.permissions.check_entity(camera, POLICY_READ):
                return
        try:
            seconds = max(5, min(180, int(raw.get("seconds", 30))))
        except (TypeError, ValueError):
            seconds = 30
        request_id = str(raw.get("request_id") or "")[:100]
        presentation = {
            "title": title, "message": message, "camera": camera,
            "seconds": seconds, "request_id": request_id,
            "device_id": target_id or "", "room": target_room or "",
        }
        if raw.get("template") == "switch":
            entity_id = raw.get("entity_id")
            expected = raw.get("requested_state")
            previous = raw.get("previous_state") or ""
            if not isinstance(entity_id, str) or not SWITCH_ENTITY.fullmatch(entity_id):
                return
            if expected not in ("on", "off") or previous not in ("on", "off", ""):
                return
            if hass.states.get(entity_id) is None:
                return
            if not user.is_admin and not user.permissions.check_entity(entity_id, POLICY_READ):
                return
            presentation.update({
                "template": "switch", "entity_id": entity_id,
                "requested_state": expected, "previous_state": previous,
                "demo": raw.get("demo") is True,
            })
        elif raw.get("template") == "heating":
            topic, sources = raw.get("topic"), raw.get("sources", {})
            if topic not in ("heizoel", "heizung") or not isinstance(sources, dict):
                return
            if len(sources) > len(HEATING_KEYS):
                return
            visible = {}
            for key, entity_id in sources.items():
                if (key not in HEATING_KEYS or not isinstance(entity_id, str)
                        or not HEATING_SENSOR.fullmatch(entity_id)):
                    return
                if (hass.states.get(entity_id) is not None and
                        (user.is_admin or user.permissions.check_entity(entity_id, POLICY_READ))):
                    visible[key] = entity_id
            presentation.update({"template": "heating", "topic": topic, "sources": visible})
        elif raw.get("template") == "waste":
            sources = raw.get("sources", {})
            if not isinstance(sources, dict) or len(sources) > len(WASTE_KEYS):
                return
            visible = {}
            for key, entity_id in sources.items():
                if (key not in WASTE_KEYS or not isinstance(entity_id, str)
                        or not HEATING_SENSOR.fullmatch(entity_id)):
                    return
                if (hass.states.get(entity_id) is not None and
                        (user.is_admin or user.permissions.check_entity(entity_id, POLICY_READ))):
                    visible[key] = entity_id
            presentation.update({"template": "waste", "sources": visible})
        profiles = hass.data.get(DOMAIN, {}).get("infobox_profiles")
        if profiles is not None:
            template_id = raw.get("template")
            if template_id not in ("switch", "heating", "waste"):
                template_id = "camera" if camera else "standard"
            presentation = profiles.decorate(presentation, template_id)
        connection.send_event(msg["id"], presentation)

    unsub = hass.bus.async_listen("tafa_infobox_show", on_notice)
    connection.subscriptions[msg["id"]] = unsub
    connection.send_result(msg["id"], {"subscribed": True})
