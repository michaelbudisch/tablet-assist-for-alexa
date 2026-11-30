"""Scope native Home Assistant Assist light changes to the paired TAFA tablet.

Home Assistant executes local intents before the TAFA conversation entity.
Only actual, confirmed state transitions with a paired recent TAFA wake
produce scoped TAFA confirmation events. A Home Assistant automation
controls the presentation when one is configured. A guarded fallback
preserves the default infobox on fresh installs without that automation.
"""
from time import monotonic

from homeassistant.const import EVENT_STATE_CHANGED
from homeassistant.core import callback

from .const import DOMAIN
from .switch_notice_logic import (
    eligible_wake, confirmed_transition,
)

KEY = "native_switch_notice"
WAKE_EVENT = "tafa_android_wakeword_routed"
CONFIRMED_EVENT = "tafa_switch_confirmed"
FALLBACK_NOTICE_EVENT = "tafa_infobox_show"


def setup_switch_intent_bridge(hass):
    data = hass.data.setdefault(DOMAIN, {})
    if KEY in data:
        return
    wakes = {}

    @callback
    def wake(event):
        raw = event.data
        if not isinstance(raw, dict):
            return
        device_id = raw.get("device_id")
        if not isinstance(device_id, str) or len(device_id) != 32:
            return
        controller = data.get("wake_devices_dynamic")
        audio = data.get("room_audio")
        device = getattr(controller, "devices", {}).get(device_id)
        if not isinstance(device, dict):
            return
        user_id = device.get("user_id")
        if not isinstance(user_id, str) or not user_id:
            return
        room = next((
            room for room, principal in getattr(audio, "rooms", {}).items()
            if principal == user_id
            and getattr(audio, "settings", {}).get(room, {}).get("wake_device_id") == device_id
        ), None)
        if not room:
            return
        # A new wake replaces older wakes for that user, not other active rooms.
        for identifier, route in list(wakes.items()):
            if route["user_id"] == user_id or monotonic() - route["at"] > 25:
                wakes.pop(identifier, None)
        wakes[device_id] = {
            "at": monotonic(), "user_id": user_id, "room": room,
            "device_id": device_id, "context_id": None, "seen": set(),
        }

    def route_for(context):
        principal = getattr(context, "user_id", None)
        context_id = getattr(context, "id", None)
        if not principal or not context_id or getattr(context, "parent_id", None):
            return None
        routes = [
            route for route in wakes.values()
            if eligible_wake(route, principal, monotonic(), context_id)
        ]
        return routes[0] if len(routes) == 1 else None

    def notify(route, entity_id, previous, desired, context, state):
        if entity_id in route["seen"] or desired not in ("on", "off"):
            return
        route["seen"].add(entity_id)
        route["context_id"] = context.id
        # Record only *confirmed* HA state changes matched to a paired
        # authenticated TAFA wake. Never infer success from the spoken text.
        diagnostics = data.get("voice_diagnostics")
        if diagnostics is not None:
            diagnostics.record("action", backend="native_assist",
                               device_id=route["device_id"], reason="state_confirmed")
        confirmation = {
            "source": "native_assist",
            "entity_id": entity_id,
            "requested_state": desired,
            "previous_state": previous,
            "device_id": route["device_id"],
            "room": route["room"],
            "seconds": 12,
            "request_id": "native-" + context.id[:48] + "-" + entity_id[:40],
        }
        if hass.bus.async_listeners().get(CONFIRMED_EVENT, 0):
            # The registered HA automation owns presentation and wording.
            # No direct infobox event is sent on this path.
            hass.bus.async_fire(CONFIRMED_EVENT, confirmation, context=context)
        else:
            # Backward compatibility: public TAFA installations without a
            # custom HA automation must keep their confirmed switch cards.
            friendly = str(state.attributes.get("friendly_name") or entity_id)[:90]
            message = friendly + (": eingeschaltet" if desired == "on" else ": ausgeschaltet")
            hass.bus.async_fire(FALLBACK_NOTICE_EVENT, {
                **confirmation, "template": "switch",
                "title": "TAFA · Switch", "message": message,
            }, context=context)

    @callback
    def state_changed(event):
        raw = event.data
        if not isinstance(raw, dict):
            return
        entity_id = raw.get("entity_id")
        old_state = raw.get("old_state")
        new_state = raw.get("new_state")
        previous = getattr(old_state, "state", None)
        desired = getattr(new_state, "state", None)
        if not confirmed_transition(entity_id, previous, desired):
            return
        # The *new entity state's* provenance is authoritative. This can
        # differ from the wrapper event's context for native Assist intents.
        context = getattr(new_state, "context", None) or event.context
        route = route_for(context)
        if route is None:
            return
        notify(route, entity_id, previous, desired, context, new_state)

    data[KEY] = (
        hass.bus.async_listen(WAKE_EVENT, wake),
        hass.bus.async_listen(EVENT_STATE_CHANGED, state_changed),
    )


def unload_switch_intent_bridge(hass):
    for unsub in hass.data.get(DOMAIN, {}).pop(KEY, ()):
        unsub()
