"""Per-registered-tablet morning greeting on existing opt-in Vision detections.

No image data, identity embeddings, recognition profiles or audio content is
persisted. Only user-selected settings and daily delivery counters are stored.
"""
import asyncio
import logging
from datetime import timedelta
from time import monotonic

from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .relay.relay_proactive import DETECTION_EVENT
from .room_greeting_rules import (
    DEFAULTS, validate_settings, in_window, greeting_name,
    daily_due, greeting_text,
)

_LOGGER = logging.getLogger(__name__)
KEY = "room_greetings"


class RoomGreetings:
    def __init__(self, hass, entry, transport):
        self.hass, self.entry, self.transport = hass, entry, transport
        self.store = Store(hass, 1, DOMAIN + ".room_greetings." + entry.entry_id)
        self.records = {}
        self.statuses = {}
        self.locks = {}
        self.tests = {}
        self.running = True
        self.scan_due = {}
        self.scan_tasks = set()
        self.save_lock = asyncio.Lock()

    async def setup(self):
        saved = await self.store.async_load()
        if not isinstance(saved, dict):
            return
        for device_id, record in saved.items():
            if not isinstance(device_id, str) or len(device_id) != 32 or not isinstance(record, dict):
                continue
            try:
                settings = validate_settings(record.get("settings"))
            except ValueError:
                continue
            date = record.get("date", "")
            count = record.get("count", 0)
            if not isinstance(date, str) or len(date) > 10 or type(count) is not int or count < 0:
                continue
            self.records[device_id] = {"settings": settings, "date": date, "count": min(count, 3)}

    def route(self, device_id):
        """Look up a fresh, authorized device-to-audio route mapping."""
        controller = self.hass.data.get(DOMAIN, {}).get("wake_devices_dynamic")
        if not controller or device_id not in controller.devices:
            return None
        owner = controller.devices[device_id].get("user_id")
        if not owner:
            return None
        routes = [room for room, row in self.transport.settings.items()
                  if row.get("wake_device_id") == device_id and
                  self.transport.rooms.get(room) == owner]
        return routes[0] if len(routes) == 1 else None

    def record(self, device_id):
        return self.records.get(device_id, {"settings": dict(DEFAULTS), "date": "", "count": 0})

    def public(self):
        controller = self.hass.data.get(DOMAIN, {}).get("wake_devices_dynamic")
        devices = controller.devices if controller else {}
        today = dt_util.now().date().isoformat()
        result = {}
        for device_id in devices:
            route = self.route(device_id)
            record = self.record(device_id)
            roomhub = self.hass.data.get(DOMAIN, {}).get("room_cameras")
            row = self.transport.settings.get(route, {}) if route else {}
            result[device_id] = {
                "settings": dict(record["settings"]),
                "room": route or "",
                "area_id": row.get("area_id", "") if route else "",
                "camera_enabled": row.get("camera_enabled") is True,
                "camera_online": bool(route and roomhub and roomhub.store.fresh(route)),
                "last_date": record["date"],
                "today_count": record["count"] if record["date"] == today else 0,
                "status": self.statuses.get(device_id, {"status": "idle"}),
            }
        return result

    async def configure(self, device_id, settings):
        if not self.route(device_id):
            raise ValueError("Pair the tablet with a TAFA multiroom route first")
        new = validate_settings(settings)
        old = self.record(device_id)
        self.records[device_id] = {
            "settings": new, "date": old["date"], "count": old["count"],
        }
        await self._save()
        return self.public()[device_id]

    async def _save(self):
        async with self.save_lock:
            await self.store.async_save(self.records)

    def on_frame(self, room):
        """One bounded, asynchronous detection check per configured room.

        Only opt-in cameras with real motion and an enabled greeting run a
        Vision check. A per-tablet throttle protects the shared GPU.
        """
        if not self.running:
            return
        row = self.transport.settings.get(room, {})
        device_id = row.get("wake_device_id")
        if not device_id or self.route(device_id) != room:
            return
        settings = self.record(device_id)["settings"]
        if not settings["enabled"]:
            return
        now = dt_util.now()
        if not in_window(settings["start"], settings["end"], now.strftime("%H:%M")):
            return
        if not daily_due(self.record(device_id), now.date().isoformat(), settings["max_per_day"]):
            return
        hub = self.hass.data.get(DOMAIN, {}).get("room_cameras")
        if not hub or not hub.store.fresh(room):
            return
        frame = hub.store.frames.get(room)
        if frame is None or frame.motion is not True:
            return
        tick = monotonic()
        if tick < self.scan_due.get(device_id, 0):
            return
        self.scan_due[device_id] = tick + 35
        task = self.hass.async_create_task(self._scan(room, device_id), "TAFA greeting vision")
        self.scan_tasks.add(task)
        task.add_done_callback(self.scan_tasks.discard)

    async def _scan(self, room, device_id):
        relay = self.hass.data.get(DOMAIN, {}).get("relay_camera")
        if relay is None or not self.running or self.route(device_id) != room:
            return
        from homeassistant.core import Context
        try:
            result = await relay.proactive.inspect(Context(), manual=False, room=room,
                                                  greeting_scan=True)
            if result.get("status") != "detected":
                self._set_status(device_id, result.get("status", "vision_unavailable"))
        except Exception as exc:
            _LOGGER.warning("TAFA room Vision scan failed: %s", type(exc).__name__)
            self._set_status(device_id, "vision_unavailable")

    def _set_status(self, device_id, status):
        self.statuses[device_id] = {
            "status": status, "at": dt_util.utcnow().isoformat(),
        }

    def on_event(self, event):
        if self.running and isinstance(event.data, dict):
            self.hass.async_create_task(self.process(event), "TAFA per-tablet greeting")

    async def process(self, event):
        data = event.data
        room = data.get("room")
        if not isinstance(room, str) or room not in self.transport.rooms:
            return
        row = self.transport.settings.get(room, {})
        device_id = row.get("wake_device_id")
        if not device_id or self.route(device_id) != room:
            return
        hub = self.hass.data.get(DOMAIN, {}).get("room_cameras")
        if not hub or not hub.store.enabled(room) or not hub.store.fresh(room):
            return
        if data.get("camera_entity_id") != hub.entity_id(room, "camera"):
            return
        is_test = data.get("greeting_test") is True and device_id in self.tests
        settings = self.record(device_id)["settings"]
        if not settings["enabled"] and not is_test:
            return
        if "person" not in data.get("labels", ()) or not isinstance(data.get("detection"), dict):
            return
        lock = self.locks.setdefault(device_id, asyncio.Lock())
        result = {"status": "not_started"}
        async with lock:
            now = dt_util.now()
            today = now.date().isoformat()
            if not is_test and not in_window(settings["start"], settings["end"], now.strftime("%H:%M")):
                result = {"status": "outside_window"}
            elif not is_test and not daily_due(self.record(device_id), today, settings["max_per_day"]):
                result = {"status": "already_today"}
            else:
                result = await self._speak(room, device_id, data, settings, is_test, event.context)
                if result.get("status") == "accepted" and not is_test:
                    old = self.record(device_id)
                    count = (old["count"] if old["date"] == today else 0) + 1
                    self.records[device_id] = {
                        "settings": dict(settings), "date": today, "count": count,
                    }
                    await self._save()
            self._set_status(device_id, result.get("status", "unknown"))
        future = self.tests.get(device_id)
        if is_test and future is not None and not future.done():
            future.set_result(result)

    async def _speak(self, room, device_id, data, settings, is_test, context):
        detected = data["detection"]
        if detected.get("uncertain") is not False or detected.get("person_count") != 1:
            return {"status": "uncertain"}
        labels = data.get("labels", [])
        name = ""
        if settings["personal_names"]:
            names = {
                kind: self.hass.states.get(entity).state if self.hass.states.get(entity) and
                self.hass.states.get(entity).state not in ("unknown", "unavailable") else ""
                for kind, entity in (
                    ("man", "input_text.tafa_name_mann"),
                    ("woman", "input_text.tafa_name_frau"),
                    ("child", "input_text.tafa_name_kind"),
                )
            }
            name = greeting_name(detected, labels, names)
        rain = await self._rain_expected(context) if settings["weather"] else False
        message = greeting_text(name, rain)
        try:
            response = await self.hass.services.async_call(
                DOMAIN, "room_audio",
                {"action": "announce", "rooms": [room], "message": message},
                blocking=True, return_response=True, context=context,
            )
        except Exception as exc:
            _LOGGER.warning("TAFA room greeting could not queue audio for tablet %s: %s",
                            device_id[-6:], type(exc).__name__)
            return {"status": "audio_unavailable"}
        accepted = bool(isinstance(response, dict) and
                        response.get("results", {}).get(room, {}).get("accepted") is True)
        return {"status": "accepted" if accepted else "audio_not_ready"}

    async def _rain_expected(self, context):
        """Optional brief forecast, never a requirement for greeting playback."""
        entry = self.hass.config_entries.async_get_entry(self.entry.entry_id)
        proactive = entry.options.get("proactive_settings", {}) if entry else {}
        weather = proactive.get("weather_entity", "weather.home") or "weather.home"
        if not isinstance(weather, str) or not weather.startswith("weather."):
            return False
        try:
            async with asyncio.timeout(5):
                result = await self.hass.services.async_call(
                    "weather", "get_forecasts",
                    {"type": "hourly", "entity_id": weather},
                    blocking=True, return_response=True, context=context,
                )
            now = dt_util.now()
            for item in (result or {}).get(weather, {}).get("forecast", []):
                stamp = dt_util.parse_datetime(str(item.get("datetime", "")))
                if stamp and now - timedelta(hours=1) <= dt_util.as_local(stamp) <= now + timedelta(hours=6):
                    if item.get("condition") in ("rainy", "pouring", "lightning-rainy", "snowy-rainy"):
                        return True
                    if float(item.get("precipitation_probability") or 0) >= 50:
                        return True
        except Exception:
            return False
        return False

    async def test(self, device_id, user):
        room = self.route(device_id)
        if not room:
            raise ValueError("Tablet is not paired with an audio room")
        if not self.transport.settings.get(room, {}).get("camera_enabled"):
            return {"status": "camera_disabled"}
        relay = self.hass.data.get(DOMAIN, {}).get("relay_camera")
        if relay is None:
            return {"status": "vision_unavailable"}
        if device_id in self.tests:
            return {"status": "busy"}
        future = asyncio.get_running_loop().create_future()
        self.tests[device_id] = future
        try:
            from homeassistant.core import Context
            result = await relay.proactive.inspect(
                Context(user_id=user.id), manual=True, room=room, greeting_test=True,
            )
            if result.get("status") != "detected":
                return {"status": result.get("status", "vision_unavailable")}
            try:
                return await asyncio.wait_for(future, timeout=30)
            except TimeoutError:
                return {"status": "audio_timeout"}
        finally:
            self.tests.pop(device_id, None)

    async def forget(self, device_id):
        """Fully remove saved preferences after explicit tablet deletion."""
        self.scan_due.pop(device_id, None)
        self.statuses.pop(device_id, None)
        if device_id in self.records:
            self.records.pop(device_id)
            await self._save()

    def close(self):
        self.running = False
        for task in tuple(self.scan_tasks):
            task.cancel()
        self.scan_tasks.clear()
        for future in self.tests.values():
            if not future.done():
                future.cancel()
        self.tests.clear()
