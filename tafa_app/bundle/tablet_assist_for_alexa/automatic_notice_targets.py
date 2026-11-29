"""Dynamic Alexa announcement discovery and per-event target selection.

The Home Assistant entity/device registries are authoritative; Alexa names,
area names and entity suffixes are NOT hardcoded. New compatible devices
appear on the next list request but are never silently opted in.
"""
import json
import re
from time import monotonic

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.helpers import area_registry as ar, device_registry as dr
from homeassistant.helpers import entity_registry as er

from .const import DOMAIN

COMMAND = DOMAIN + "/automatic_notice_targets"
EVENTS = frozenset(("abfall", "waschen", "spuelen", "solar", "wallbox", "regen"))
EVENT_KEY = re.compile(r"^[a-z][a-z0-9_]{0,47}$")
TIME = re.compile(r"^(?:[01][0-9]|2[0-3]):[0-5][0-9]$")
ENTITY = re.compile(r"^notify[.][a-z0-9_]+$")


def discover_targets(hass):
    """Describe actual Alexa Devices 'announce' entities and their siblings."""
    entries = er.async_get(hass)
    devices = dr.async_get(hass)
    areas = ar.async_get(hass)
    by_device = {}
    for entity in entries.entities.values():
        if entity.platform != "alexa_devices" or not entity.device_id or entity.disabled_by:
            continue
        by_device.setdefault(entity.device_id, []).append(entity)
    results = []
    for identifier, siblings in by_device.items():
        # Existing TAFA MP3 audio uses Alexa's "speak" notifier. Prefer
        # that playback channel; fall back to "announce" when necessary.
        speaker = next((
            row for row in siblings
            if row.domain == "notify" and row.translation_key == "speak"
        ), None)
        if speaker is None:
            speaker = next((
                row for row in siblings
                if row.domain == "notify" and row.translation_key == "announce"
            ), None)
        if speaker is None:
            continue
        device = devices.async_get(identifier)
        if device is None or device.disabled_by:
            continue
        area_id = device.area_id
        area = areas.async_get_area(area_id) if area_id else None
        dnd = next((
            row.entity_id for row in siblings
            if row.domain == "switch" and row.translation_key == "do_not_disturb"
        ), None)
        # Per-area quiet schedules are optional and derived from HA area IDs,
        # not a fixed set of rooms or a manually enumerated speaker list.
        quiet_id = "schedule.tafa_ruhe_" + area_id if area_id else ""
        if not hass.states.get(quiet_id):
            quiet_id = ""
        state = hass.states.get(speaker.entity_id)
        dnd_state = hass.states.get(dnd) if dnd else None
        quiet_state = hass.states.get(quiet_id) if quiet_id else None
        results.append({
            "entity_id": speaker.entity_id,
            "device_id": identifier,
            "name": device.name_by_user or device.name or speaker.entity_id,
            "area_id": area_id or "",
            "area_name": area.name if area else "",
            "available": bool(state and state.state not in ("unavailable",)),
            "dnd_entity": dnd or "",
            "dnd_active": bool(dnd and (dnd_state is None or dnd_state.state != "off")),
            "quiet_entity": quiet_id,
            "quiet_active": bool(quiet_id and (quiet_state is None or quiet_state.state != "off")),
        })
    return sorted(results, key=lambda x: ((x["area_name"] or "").casefold(), x["name"].casefold()))


def active_targets(hass, requested):
    """Return only live, explicitly selected and unmuted Alexa announcers."""
    if not isinstance(requested, list):
        return []
    eligible = {item["entity_id"]: item for item in discover_targets(hass)}
    seen = set()
    result = []
    for ident in requested[:32]:
        if not isinstance(ident, str) or not ENTITY.fullmatch(ident) or ident in seen:
            continue
        seen.add(ident)
        device = eligible.get(ident)
        if device and device["available"] and not device["dnd_active"] and not device["quiet_active"]:
            result.append(ident)
    return result


def saved_selections(entry):
    data = entry.options.get("automatic_notice_targets", {})
    if not isinstance(data, dict):
        return {}
    return {event: ids for event, ids in data.items()
            if EVENT_KEY.fullmatch(event) and isinstance(ids, list)}


def legacy_selections(hass, entry, speakers, event):
    """Read the old room-only setup without changing or deleting it."""
    entity = hass.states.get("input_text.tafa_hinweis_" + event)
    try:
        old = json.loads(entity.state) if entity else {}
    except (ValueError, TypeError):
        old = {}
    rooms = old.get("rooms", []) if isinstance(old, dict) else []
    mapping = {**entry.data, **entry.options}.get("rooms", {})
    allowed = {item["entity_id"] for item in speakers}
    if not isinstance(mapping, dict) or not isinstance(rooms, list):
        return []
    values = [mapping.get(room, {}).get("notify") for room in rooms
              if isinstance(room, str) and isinstance(mapping.get(room), dict)]
    return list(dict.fromkeys(x for x in values if isinstance(x, str) and x in allowed))


@websocket_api.require_admin
@websocket_api.websocket_command({
    vol.Required("type"): COMMAND,
    vol.Required("action"): vol.In(("list", "save", "test")),
    vol.Optional("event"): vol.Match(EVENT_KEY),
    vol.Optional("targets"): [str],
    vol.Optional("settings"): dict,
})
@websocket_api.async_response
async def automatic_notice_targets_command(hass, connection, msg):
    matches = hass.config_entries.async_entries(DOMAIN)
    if len(matches) != 1:
        connection.send_error(msg["id"], "not_ready", "TAFA integration unavailable")
        return
    entry = matches[0]
    from .notice_discovery import discover_notice_automations
    speakers = discover_targets(hass)
    stored = saved_selections(entry)
    discovered = await discover_notice_automations(hass)
    valid_events = {item["event"] for item in discovered}
    options = entry.options.get("automatic_notice_settings", {})
    options = options if isinstance(options, dict) else {}
    if msg["action"] == "list":
        selected = {
            event: (list(stored[event]) if event in stored
                    else legacy_selections(hass, entry, speakers, event))
            for event in sorted(valid_events)
        }
        connection.send_result(msg["id"], {
            "targets": speakers,
            "selected": selected,
            "configured": sorted(stored),
            "notices": discovered,
            "events": sorted(valid_events),
            "settings": {event: options.get(event, {}) for event in valid_events},
            "legacy_events": sorted(EVENTS),
            "history": (hass.data.get(DOMAIN, {}).get("notice_history").snapshot()
                        if hass.data.get(DOMAIN, {}).get("notice_history") else {
                            "items": [], "delivery_receipts": False,
                            "scope": "tablet_assist_for_alexa.announce"}),
        })
        return
    if msg["action"] == "test":
        event = msg.get("event")
        if not event or event not in valid_events:
            connection.send_error(msg["id"], "unknown_event", "Notice event not linked to HA automation")
            return
        stored_preferences = options.get(event, {})
        if not isinstance(stored_preferences, dict) or stored_preferences.get("enabled") is not True:
            connection.send_error(msg["id"], "disabled", "Enable and save this notice before testing")
            return
        selected = stored.get(event, [])
        if not isinstance(selected, list) or not active_targets(hass, selected):
            connection.send_error(msg["id"], "no_targets", "No eligible saved recipient")
            return
        limiter = hass.data.setdefault(DOMAIN, {}).setdefault("notice_test_last", {})
        now = monotonic()
        if now - limiter.get(event, -10000) < 60:
            connection.send_error(msg["id"], "cooldown", "Wait before sending another test")
            return
        try:
            await hass.services.async_call(
                DOMAIN, "announce",
                {"event": event, "text": "Dies ist eine Testansage von TAFA.", "rooms": [],
                 "test": True},
                blocking=True)
        except Exception:
            connection.send_error(msg["id"], "test_failed",
                                  "Announcement service did not accept the test")
            return
        limiter[event] = now
        connection.send_result(msg["id"], {"accepted_by_ha": True,
                                            "playback_confirmed": False})
        return
    event = msg.get("event")
    ids = msg.get("targets")
    if not event or event not in valid_events or not isinstance(ids, list) or len(ids) > 32:
        connection.send_error(msg["id"], "invalid_request", "No linked TAFA notice automation for this event")
        return
    valid = {device["entity_id"] for device in speakers}
    if len(set(ids)) != len(ids) or any(
        not ENTITY.fullmatch(x) or x not in valid for x in ids
    ):
        connection.send_error(msg["id"], "invalid_target", "Alexa target no longer available")
        return
    # Persist under the integration options (not the 255-character
    # input_text helper). Preserve all TAFA App-managed settings.
    new_settings = msg.get("settings")
    if new_settings is not None:
        if (not isinstance(new_settings.get("enabled"), bool)
                or not isinstance(new_settings.get("start"), str)
                or not isinstance(new_settings.get("end"), str)
                or not TIME.fullmatch(new_settings["start"])
                or not TIME.fullmatch(new_settings["end"])
                or new_settings.get("priority") not in ("Normal", "Hoch")):
            connection.send_error(msg["id"], "invalid_settings", "Invalid notice preferences")
            return
        if new_settings["enabled"] and not ids:
            connection.send_error(msg["id"], "no_recipients", "Enabled notices require a recipient")
            return
    next_values = dict(stored)
    next_values[event] = list(ids)
    all_settings = dict(options)
    if new_settings is not None:
        all_settings[event] = {key: new_settings[key] for key in
                               ("enabled", "start", "end", "priority")}
    hass.config_entries.async_update_entry(
        entry, options={**entry.options,
                        "automatic_notice_targets": next_values,
                        "automatic_notice_settings": all_settings})
    connection.send_result(msg["id"], {"event": event, "targets": ids, "saved": True})
