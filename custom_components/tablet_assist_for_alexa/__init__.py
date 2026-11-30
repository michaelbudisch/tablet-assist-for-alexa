"""Tablet speech processing and optional Alexa announcements."""
import asyncio
import logging
from time import monotonic
from pathlib import Path

import aiohttp
import voluptuous as vol
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers import config_validation as cv
from homeassistant.components.http import StaticPathConfig
from homeassistant.components import panel_custom, frontend

from .const import DOMAIN, ROOMS, settings
from .app_settings import async_sync_from_app
from .device_admin_ws import device_admin_command
from .device_settings_ws import device_settings_subscribe
from .visual_ws import visual_subscribe, visual_identity
from .ambient_profiles_ws import ambient_profiles_command
from .ring_notice_ws import ring_notice_subscribe
from .tafa_notice_ws import notice_subscribe
from .switch_intent_bridge import setup_switch_intent_bridge, unload_switch_intent_bridge
from .vision_camera_ws import vision_camera_config
from .ha_provision import provision_manifest, resolve_manifest_entities
from .dashboard_config import async_get_dashboard, async_set_dashboard
from .announcement import audio_url, allowed_targets
from .automatic_notice_targets import (
    EVENTS as AUTOMATIC_NOTICE_EVENTS, automatic_notice_targets_command,
    active_targets, saved_selections,
)
from .reminders import Reminders
from .local_data import LocalData
from .tafa_modules import register as register_tafa_modules, unregister as unregister_tafa_modules
from .learning import Learning
from .learning_ws import learning_command
from .sensor_intents import SensorIntents
from .sensor_intents_ws import sensor_intents_command
from .voice_diagnostics import VoiceDiagnostics
from .notice_history import NoticeHistory
from .infobox_profiles import InfoboxProfiles
from .infobox_profiles_ws import infobox_profiles_command
from .voice_diagnostics_ws import voice_diagnostics_command
from .web_search import search_command
from .web_article import article_read_command
from homeassistant.components import websocket_api

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

CONTROL_PLATFORMS = [Platform.SENSOR, Platform.SWITCH, Platform.NUMBER, Platform.SELECT]
PLATFORMS = [Platform.STT, Platform.TTS, Platform.CONVERSATION, Platform.CAMERA, Platform.BINARY_SENSOR, *CONTROL_PLATFORMS]
_LOGGER = logging.getLogger(__name__)
ANNOUNCE_SCHEMA = vol.Schema({
    vol.Required("text"): vol.All(cv.string, vol.Length(min=1, max=500)),
    vol.Optional("rooms", default=[]): vol.All(cv.ensure_list, [vol.In(ROOMS)], vol.Length(max=len(ROOMS))),
    vol.Optional("event", default=""): vol.Any("", vol.Match(r"^[a-z][a-z0-9_]{0,47}$")),
    vol.Optional("test", default=False): bool,
})

async def async_setup(hass: HomeAssistant, config):
    websocket_api.async_register_command(hass, learning_command)
    websocket_api.async_register_command(hass, sensor_intents_command)
    websocket_api.async_register_command(hass, voice_diagnostics_command)
    websocket_api.async_register_command(hass, infobox_profiles_command)
    websocket_api.async_register_command(hass, search_command)
    websocket_api.async_register_command(hass, article_read_command)
    websocket_api.async_register_command(hass, async_sync_from_app)
    websocket_api.async_register_command(hass, device_admin_command)
    websocket_api.async_register_command(hass, automatic_notice_targets_command)
    websocket_api.async_register_command(hass, device_settings_subscribe)
    websocket_api.async_register_command(hass, visual_subscribe)
    websocket_api.async_register_command(hass, visual_identity)
    websocket_api.async_register_command(hass, ambient_profiles_command)
    websocket_api.async_register_command(hass, ring_notice_subscribe)
    websocket_api.async_register_command(hass, notice_subscribe)
    websocket_api.async_register_command(hass, vision_camera_config)
    websocket_api.async_register_command(hass, provision_manifest)
    websocket_api.async_register_command(hass, resolve_manifest_entities)
    websocket_api.async_register_command(hass, async_get_dashboard)
    websocket_api.async_register_command(hass, async_set_dashboard)
    # All files required at runtime are part of this integration's directory.
    await hass.http.async_register_static_paths([
        StaticPathConfig("/tablet_assist_for_alexa/keepalive.js", str(Path(__file__).parent / "frontend" / "keepalive.js"), False),
        StaticPathConfig("/tablet_assist_for_alexa/assist.js", str(Path(__file__).parent / "frontend" / "assist.js"), False),
        StaticPathConfig("/tablet_assist_for_alexa/room_assist_test.js", str(Path(__file__).parent / "frontend" / "room_assist_test.js"), False),
        StaticPathConfig("/tablet_assist_for_alexa/device_audio.js", str(Path(__file__).parent / "frontend" / "device_audio.js"), False),
        StaticPathConfig("/tablet_assist_for_alexa/panel.js", str(Path(__file__).parent / "frontend" / "panel.js"), False),
        StaticPathConfig("/tablet_assist_for_alexa/tablet_settings.js", str(Path(__file__).parent / "frontend" / "tablet_settings.js"), False),
        StaticPathConfig("/tablet_assist_for_alexa/brand.svg", str(Path(__file__).parent / "frontend" / "brand.svg"), False),
        StaticPathConfig("/tablet_assist_for_alexa/dashboard.js", str(Path(__file__).parent / "frontend" / "dashboard.js"), False),
        StaticPathConfig("/tablet_assist_for_alexa/ambient_night.js", str(Path(__file__).parent / "frontend" / "ambient_night.js"), False),
        StaticPathConfig("/tablet_assist_for_alexa/ambient_overview.js", str(Path(__file__).parent / "frontend" / "ambient_overview.js"), False),
        StaticPathConfig("/tablet_assist_for_alexa/ambient_profiles_client.js", str(Path(__file__).parent / "frontend" / "ambient_profiles_client.js"), False),
        StaticPathConfig("/tablet_assist_for_alexa/ring_ui.js", str(Path(__file__).parent / "frontend" / "ring_ui.js"), False),
        StaticPathConfig("/tablet_assist_for_alexa/response_overlay.js", str(Path(__file__).parent / "frontend" / "response_overlay.js"), False),
        StaticPathConfig("/tablet_assist_for_alexa/visual_client.js", str(Path(__file__).parent / "frontend" / "visual_client.js"), False),
        StaticPathConfig("/tablet_assist_for_alexa/dashboard_model.js", str(Path(__file__).parent / "frontend" / "dashboard_model.js"), False),
        StaticPathConfig("/tablet_assist_for_alexa/voice_tools.js", str(Path(__file__).parent / "frontend" / "voice_tools.js"), False),
    ])
    return True

async def async_setup_entry(hass, entry):
    # Migrate only the previous default label, never a user-customized title.
    if entry.title == "Tablet Assist for Alexa":
        hass.config_entries.async_update_entry(entry, title="TAFA")
    cfg = settings(entry)
    lock = asyncio.Lock()
    session = async_get_clientsession(hass)

    async def _announce_impl(call: ServiceCall, attempt):
        msg = call.data["text"].strip()
        event = call.data.get("event", "")
        if not msg or not cfg.get("mp3_base") or not cfg.get("public_audio_base"):
            raise HomeAssistantError("Configure optional Alexa announcements first.")
        # New user-authored notice types are opt-in by event. The existing six
        # German legacy notice scripts retain their prior helper-based gate.
        # This keeps new automations from sending announcements before they
        # have been configured in the TAFA dashboard.
        custom_notice = bool(event and event not in AUTOMATIC_NOTICE_EVENTS)
        if custom_notice:
            from homeassistant.util import dt as dt_util
            preferences = entry.options.get("automatic_notice_settings", {})
            preferences = preferences.get(event) if isinstance(preferences, dict) else None
            if not isinstance(preferences, dict) or preferences.get("enabled") is not True:
                raise HomeAssistantError("Automatic notice is not enabled.")
            master = hass.states.get("input_boolean.tafa_automatische_hinweise")
            if master is not None and master.state != "on":
                raise HomeAssistantError("Automatic notices are disabled.")
            clock = dt_util.now().strftime("%H:%M")
            start, end = preferences.get("start", ""), preferences.get("end", "")
            if not (isinstance(start, str) and isinstance(end, str)
                    and (start == end or
                         (start <= clock < end if start < end else
                          clock >= start or clock < end))):
                raise HomeAssistantError("Automatic notice is outside its time window.")
            cooldown = 10 if preferences.get("priority") == "Hoch" else 30
            fired = hass.data.setdefault(DOMAIN, {}).setdefault("automatic_notice_last_sent", {})
            if dt_util.utcnow().timestamp() - fired.get(event, 0) < cooldown * 60:
                raise HomeAssistantError("Automatic notice cooldown is active.")
        # Event-managed notifications resolve only explicitly opted-in Alexa
        # devices from HA's actual entity/device registry. Legacy room
        # announcements keep their existing, compatible room mapping.
        def resolve_targets():
            selections = saved_selections(entry)
            if event and event in selections:
                return active_targets(hass, selections[event])
            return allowed_targets(cfg.get("rooms") or {}, call.data["rooms"], hass.states.get)
        async with lock:
            attempt["stage"] = "select"
            targets = resolve_targets()
            attempt["target_count"] = len(targets)
            if not targets:
                raise HomeAssistantError("No enabled announcement targets.")
            attempt["stage"] = "generate"
            try:
                async with session.post(cfg["mp3_base"]+"/generate",
                    json={"text":msg, "profile":cfg["hardware_profile"], "voice_variant":cfg["voice_variant"],
                          "sound_profile":cfg["mp3_profile"], "chime":cfg["chime"]},
                    headers={},
                    timeout=aiohttp.ClientTimeout(total=120), allow_redirects=False) as response:
                    if response.status != 200:
                        raise ValueError("Generation failed")
                    body = await response.json()
                    url = audio_url(cfg["public_audio_base"], body)
            except (aiohttp.ClientError, TimeoutError, ValueError, TypeError, AttributeError) as exc:
                raise HomeAssistantError("MP3 generation failed.") from None
            targets = resolve_targets()
            if not targets:
                raise HomeAssistantError("Targets became quiet or unavailable.")
            attempt["stage"] = "delivery"
            attempt["target_count"] = len(targets)
            await hass.services.async_call("notify", "send_message",
                {"entity_id":targets, "message":f'<audio src="{url}"/>'}, blocking=True, context=call.context)
            attempt["stage"] = "accepted"
            if custom_notice:
                fired[event] = dt_util.utcnow().timestamp()

    async def announce(call: ServiceCall):
        attempt = {"stage": "validate", "target_count": 0}
        started = monotonic()
        status = "accepted"
        try:
            await _announce_impl(call, attempt)
        except asyncio.CancelledError:
            status = "failed"
            raise
        except Exception:
            # Never store arbitrary exception messages: they may contain
            # URLs, tokens or user-authored speech content.
            status = "rejected" if attempt["stage"] in ("validate", "select") else "failed"
            raise
        finally:
            history = hass.data.get(DOMAIN, {}).get("notice_history")
            if history is not None:
                history.record(event=call.data.get("event", ""),
                               kind="test" if call.data.get("test") is True else "automatic",
                               stage=attempt["stage"], status=status,
                               target_count=attempt["target_count"],
                               duration_ms=round((monotonic()-started)*1000))

    reminders = Reminders(hass, entry, cfg)
    learning = Learning(hass, entry, cfg)
    await learning.load()
    sensor_intents = SensorIntents(hass, entry)
    await sensor_intents.load()
    infobox_profiles = InfoboxProfiles(hass, entry)
    await infobox_profiles.load()
    data = hass.data.setdefault(DOMAIN, {})
    data.setdefault("voice_diagnostics", VoiceDiagnostics())
    data.setdefault("notice_history", NoticeHistory())
    data["infobox_profiles"] = infobox_profiles
    data[entry.entry_id] = LocalData(hass, cfg, reminders, learning, sensor_intents)
    # TAFA betreibt Audio und Wakeword ausschließlich im eigenen Namensraum.
    from .relay.relay_room_adapter import setup_room_audio
    from .relay.relay_wake_devices import setup_wake_devices
    await setup_room_audio(hass, entry)
    await setup_wake_devices(hass, entry)
    setup_switch_intent_bridge(hass)
    data["relay_started"] = True
    # TAFA registriert Kamera, Audio und Geräte direkt.
    from .relay.relay_camera import async_setup as setup_relay_camera
    await setup_relay_camera(hass, entry)
    data["relay_camera_started"] = True
    active_platforms = PLATFORMS
    data.setdefault("active_platforms", {})[entry.entry_id] = active_platforms
    await hass.config_entries.async_forward_entry_setups(entry, active_platforms)
    hass.services.async_register(DOMAIN, "announce", announce, schema=ANNOUNCE_SCHEMA)
    register_tafa_modules(hass, entry)
    # The Supervisor Ingress remains admin-only. This separate native HA panel
    # is intentionally available to all authenticated users, but reads/writes
    # only devices owned by their HA user (enforced by WakeDeviceView).
    # In contrast, App infrastructure settings and cross-device pairing
    # continue to require admin authorization.
    if not hass.data.setdefault(DOMAIN, {}).get("_tablet_settings_panel_registered"):
        await panel_custom.async_register_panel(
            hass=hass,
            frontend_url_path="tafa-tablet",
            webcomponent_name="tafa-tablet-settings-card",
            module_url="/tablet_assist_for_alexa/tablet_settings.js?v=0.5.24",
            sidebar_title="TAFA Tablet-Einstellungen",
            sidebar_icon="mdi:tablet-dashboard",
            require_admin=False,
            embed_iframe=False,
        )
        hass.data[DOMAIN]["_tablet_settings_panel_registered"] = True
    await reminders.load()
    entry.async_on_unload(entry.add_update_listener(_reload))
    return True

async def _reload(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)

async def async_unload_entry(hass, entry):
    active_platforms = hass.data.get(DOMAIN, {}).get("active_platforms", {}).pop(
        entry.entry_id, PLATFORMS)
    ok = await hass.config_entries.async_unload_platforms(entry, active_platforms)
    if ok:
        if hass.data.get(DOMAIN, {}).pop("relay_started", False):
            from .relay.relay_room_adapter import unload_room_audio
            from .relay.relay_wake_devices import unload_wake_devices
            if hass.data.get(DOMAIN, {}).pop("relay_camera_started", False):
                from .relay.relay_camera import async_unload as unload_relay_camera
                unload_relay_camera(hass)
            unload_switch_intent_bridge(hass)
            unload_room_audio(hass)
            unload_wake_devices(hass)
        data = hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
        if data:
            data.reminders.close()
        hass.services.async_remove(DOMAIN, "announce")
        hass.data.get(DOMAIN, {}).pop("infobox_profiles", None)
        unregister_tafa_modules(hass)
        if hass.data.get(DOMAIN, {}).pop("_tablet_settings_panel_registered", False):
            frontend.async_remove_panel(hass, "tafa-tablet", warn_if_unknown=False)
    return ok
