"""Opt-in HA adapter for room audio; legacy relay is unchanged."""
import asyncio
import re
from time import monotonic

from aiohttp import web
import voluptuous as vol
from homeassistant.components.http import HomeAssistantView
from homeassistant.components.tts import async_create_stream
from homeassistant.core import SupportsResponse
from homeassistant.exceptions import ServiceValidationError, Unauthorized
from homeassistant.helpers.http import KEY_HASS
from homeassistant.helpers.storage import Store
from homeassistant.helpers import entity_registry as er, device_registry as dr
from homeassistant.util import dt as dt_util
from .const import DOMAIN
from .relay_room_audio import RoomAudioTransport, expand_area_targets

KEY = "room_audio"
SERVICE = "room_audio"
TIME = re.compile(r"(?:[01]\d|2[0-3]):[0-5]\d")


def quiet_now(settings, now):
    start, end = settings.get("quiet_start"), settings.get("quiet_end")
    if not start or not end or start == end:
        return False
    current = now.strftime("%H:%M")
    return start <= current < end if start < end else current >= start or current < end



class RoomAudioView(HomeAssistantView):
    url = "/api/tablet_assist_for_alexa/room_audio"
    name = "api:tablet_assist_for_alexa:room_audio"
    requires_auth = True

    async def post(self, request):
        transport = request.app[KEY_HASS].data.get(DOMAIN, {}).get(KEY)
        if transport is None:
            raise web.HTTPServiceUnavailable()
        user = request.get("hass_user")
        if not user or not user.is_active:
            raise web.HTTPForbidden()
        if request.content_length is None or not 0 < request.content_length <= 4096:
            raise web.HTTPBadRequest()
        try:
            data = await request.json()
            if not isinstance(data, dict):
                raise ValueError()
            action = data.get("action")
            principal = user.id
            if action == "connect":
                result = transport.connect(principal)
            elif action == "status":
                result = transport.status(principal, data.get("id"))
                result["device_id"] = transport.settings.get(result["room"], {}).get("device_id", "")
            elif action == "activity":
                transport.activity(principal, data.get("busy"))
                result = {"accepted": True}
            elif action == "submit":
                job = transport.submit(principal, data.get("path"))
                result = {"id": job, "accepted": bool(job)}
            elif action == "poll":
                result = transport.poll(principal, data.get("session"), data.get("ready"), data.get("question_ready", False))
            elif action == "report":
                result = {"accepted": transport.report(principal, data.get("session"), data.get("id"), data.get("stage"), data.get("answer"))}
            elif action == "cancel":
                result = {"accepted": transport.cancel(principal, data.get("id"))}
            elif action == "disconnect":
                transport.disconnect(principal, data.get("session"))
                result = {"accepted": True}
            else:
                raise ValueError()
        except PermissionError:
            raise web.HTTPForbidden() from None
        except RuntimeError:
            raise web.HTTPConflict() from None
        except (ValueError, TypeError, KeyError):
            raise web.HTTPBadRequest() from None
        return web.json_response(result, headers={"Cache-Control": "no-store"})


class RoomAudioAdminView(HomeAssistantView):
    """Admin-only pairing for registered Device Bridge tablets.

    The administrator is authenticated by HA. No credentials, microphone
    recordings or room session tokens are returned to the panel.
    """
    url = "/api/tablet_assist_for_alexa/room_admin"
    name = "api:tablet_assist_for_alexa:room_admin"
    requires_auth = True

    async def post(self, request):
        hass = request.app[KEY_HASS]
        user = request.get("hass_user")
        if not user or not user.is_active or not user.is_admin:
            raise web.HTTPForbidden()
        if request.content_length is None or not 0 < request.content_length <= 4096:
            raise web.HTTPBadRequest()
        try:
            body = await request.json()
            if not isinstance(body, dict) or body.get("action") not in ("list", "create", "pair", "camera", "test"):
                raise ValueError("Invalid action")
            data = hass.data.get(DOMAIN, {})
            transport = data.get(KEY)
            controller = data.get("wake_devices_dynamic")
            if transport is None or controller is None:
                raise web.HTTPServiceUnavailable()
            if body["action"] == "list":
                people = [
                    {"id": u.id, "name": u.name or u.id}
                    for u in await hass.auth.async_get_users()
                    if u.is_active and not u.is_admin and not u.system_generated
                ]
                paired = [
                    {"room": room, "user_id": principal,
                     "wake_device_id": transport.settings.get(room, {}).get("wake_device_id", ""),
                     "camera_enabled": transport.settings.get(room, {}).get("camera_enabled", False) is True,
                     "camera_online": bool(data.get("room_cameras") and data["room_cameras"].store.fresh(room)),
                     **transport.status(principal)}
                    for room, principal in transport.rooms.items()
                ]
                devices = [
                    {"device_id": key, "owner_user_id": value.get("user_id", "")}
                    for key, value in controller.devices.items()
                ]
                return web.json_response({
                    "users": sorted(people, key=lambda p: p["name"].casefold()),
                    "rooms": paired,
                    "devices": devices,
                }, headers={"Cache-Control": "no-store"})

            if body["action"] == "create":
                # Fresh installation: authorize the room before the tablet
                # registers. Provisioning never requires an existing device.
                room = body.get("room")
                principal = body.get("user_id")
                if (not isinstance(room, str)
                        or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", room)
                        or not isinstance(principal, str)
                        or not 1 <= len(principal) <= 128):
                    raise ValueError("Invalid room or user ID")
                user_for_room = await hass.auth.async_get_user(principal)
                if (not user_for_room or not user_for_room.is_active
                        or user_for_room.is_admin or user_for_room.system_generated):
                    raise ValueError("Choose a dedicated active non-admin Home Assistant user")
                if room in transport.rooms:
                    raise ValueError("Room already exists; use tablet pairing to link a device")
                if any(owner == principal for owner in transport.rooms.values()):
                    raise ValueError("Home Assistant user is already assigned to another room")
                # The existing transport enforces the overall room limit.
                transport.provision(room, principal)
                await data["room_audio_save"]()
                return web.json_response(
                    {"room": room, "user_id": principal, "created": True},
                    headers={"Cache-Control": "no-store"})

            if body["action"] == "test":
                # Administrator explicitly tests one currently paired Android
                # player. Only local /api/tts_proxy paths can be queued.
                room, wake_id, op = body.get("room"), body.get("device_id"), body.get("operation")
                if (not isinstance(room, str) or room not in transport.rooms
                        or not isinstance(wake_id, str) or not re.fullmatch(r"[a-f0-9]{32}", wake_id)
                        or op not in ("status", "activity", "submit", "cancel")):
                    raise ValueError("Invalid speech-test target")
                principal = transport.rooms[room]
                owner = controller.devices.get(wake_id, {}).get("user_id")
                associated = transport.settings.get(room, {}).get("wake_device_id", "")
                if owner != principal or (associated and associated != wake_id):
                    raise ValueError("Tablet and audio room do not belong to the same HA user")
                if not associated and sum(d.get("user_id") == principal for d in controller.devices.values()) != 1:
                    raise ValueError("Pair the tablet with its audio room first")
                if op == "status":
                    result = transport.status(principal, body.get("id"))
                    result["device_id"] = transport.settings.get(room, {}).get("device_id", "")
                elif op == "activity":
                    # UI activity is advisory and must not change another
                    # room's playback state or reserve the audio device.
                    result = {"accepted": True}
                elif op == "submit":
                    path = body.get("path")
                    if not isinstance(path, str) or not re.fullmatch(r"/api/tts_proxy/[A-Za-z0-9_.~-]{1,200}", path):
                        raise ValueError("Only local TTS proxy audio may be submitted")
                    job = transport.submit_room(room, path)
                    result = {"id": job, "accepted": bool(job)}
                else:
                    job_id = body.get("id")
                    if not isinstance(job_id, str) or not re.fullmatch(r"[a-f0-9]{32}", job_id):
                        raise ValueError("Invalid test job ID")
                    result = {"accepted": transport.cancel(principal, job_id)}
                return web.json_response(result, headers={"Cache-Control": "no-store"})

            if body["action"] == "camera":
                room, wake_id, enabled = body.get("room"), body.get("device_id"), body.get("enabled")
                if (not isinstance(room, str) or room not in transport.rooms
                        or not isinstance(wake_id, str) or not re.fullmatch(r"[a-f0-9]{32}", wake_id)
                        or type(enabled) is not bool):
                    raise ValueError("Invalid camera room or permission")
                principal = transport.rooms[room]
                owner = controller.devices.get(wake_id, {}).get("user_id")
                if owner != principal:
                    raise ValueError("Device must belong to the selected room user")
                associated = transport.settings.get(room, {}).get("wake_device_id", "")
                # Older, valid assignments had no wake-device binding.
                if associated and associated != wake_id:
                    raise ValueError("Camera permission belongs to another tablet")
                if not associated and sum(
                        d.get("user_id") == principal for d in controller.devices.values()
                ) != 1:
                    raise ValueError("Pair this tablet with its audio room first")
                transport.settings[room] = {
                    **transport.settings.get(room, {}),
                    "wake_device_id": wake_id,
                    "camera_enabled": enabled,
                }
                await data["room_audio_save"]()
                return web.json_response({"room": room, "camera_enabled": enabled},
                                         headers={"Cache-Control": "no-store"})

            room = body.get("room")
            principal = body.get("user_id")
            wake_id = body.get("device_id")
            replace = body.get("replace", False)
            transfer_device = body.get("transfer_device", False)
            if (not isinstance(room, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", room)
                    or not isinstance(principal, str) or not 1 <= len(principal) <= 128
                    or not isinstance(wake_id, str) or not re.fullmatch(r"[a-f0-9]{32}", wake_id)
                    or type(replace) is not bool or type(transfer_device) is not bool):
                raise ValueError("Invalid room, user or device")
            target = await hass.auth.async_get_user(principal)
            if not target or not target.is_active or target.is_admin or target.system_generated:
                raise ValueError("Choose an active non-admin Home Assistant user")
            device = controller.devices.get(wake_id)
            if not device:
                raise ValueError("Tablet is no longer registered")
            if device.get("user_id") != principal and not transfer_device:
                raise ValueError("Tablet is owned by another HA user; confirm device account transfer")
            if any(r != room and p == principal for r, p in transport.rooms.items()):
                raise ValueError("This HA user already has another audio room")
            if any(r != room and s.get("wake_device_id") == wake_id
                   for r, s in transport.settings.items()):
                raise ValueError("This tablet is paired with another audio room")
            current = transport.rooms.get(room)
            if current is not None and current != principal and not replace:
                raise ValueError("Room belongs to another user; confirm reassignment")
            if current != principal:
                transport.provision(room, principal)
            transport.settings[room] = {
                **transport.settings.get(room, {}),
                "wake_device_id": wake_id,
            }
            await data["room_audio_save"]()
            if device.get("user_id") != principal:
                # Explicitly approved by the HA administrator. Persist under
                # the wake device controller's own lock so old tokens lose
                # access and only the paired HA user can configure it.
                async with controller.lock:
                    controller.devices[wake_id]["user_id"] = principal
                    await controller.save()
            return web.json_response(
                {"room": room, "user_id": principal, "paired": True},
                headers={"Cache-Control": "no-store"})
        except (ValueError, TypeError) as exc:
            return web.json_response({"error": str(exc)[:160]},
                                     status=400, headers={"Cache-Control": "no-store"})


async def setup_room_audio(hass, entry):
    data = hass.data.setdefault(DOMAIN, {})
    transport = RoomAudioTransport()
    store = Store(hass, 1, DOMAIN + ".room_audio." + entry.entry_id)
    saved = await store.async_load()
    for room, principal in (saved or {}).get("rooms", {}).items():
        try:
            transport.provision(room, principal)
        except ValueError:
            continue
    transport.settings = {r: v for r, v in (saved or {}).get("settings", {}).items() if r in transport.rooms and isinstance(v, dict)}
    data[KEY] = transport
    from .relay_room_camera import setup_room_cameras
    cameras = await setup_room_cameras(hass, entry, transport)
    if not data.get("room_audio_view_registered"):
        hass.http.register_view(RoomAudioView())
        data["room_audio_view_registered"] = True
    lock = asyncio.Lock()
    if not data.get("room_admin_view_registered"):
        hass.http.register_view(RoomAudioAdminView())
        data["room_admin_view_registered"] = True

    async def persist():
        await store.async_save({"rooms": transport.rooms.copy(), "settings": transport.settings.copy()})
        cameras.sync()
    data["room_audio_save"] = persist

    def room_settings(values):
        start, end = values.get("quiet_start", ""), values.get("quiet_end", "")
        device = values.get("device_id", "")
        if bool(start) != bool(end) or (start and not (TIME.fullmatch(start) and TIME.fullmatch(end))):
            raise ServiceValidationError("Specify both quiet times as HH:MM, or leave both empty")
        if device and not dr.async_get(hass).async_get(device):
            raise ServiceValidationError("Unknown Home Assistant device ID")
        paired = values.get("wake_device_id", "")
        if paired and (not isinstance(paired, str) or not re.fullmatch(r"[a-f0-9]{32}", paired)):
            raise ServiceValidationError("Invalid registered tablet binding")
        result = {"quiet_start": start, "quiet_end": end, "device_id": device,
                  "camera_enabled": values.get("camera_enabled", False)}
        # Keep HA-area grouping when a legacy room service reconfigures
        # the per-tablet audio route.
        area_id = values.get("area_id")
        if isinstance(area_id, str) and re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", area_id):
            result["area_id"] = area_id
        if paired:
            result["wake_device_id"] = paired
        return result

    async def service(call):
        action = call.data["action"]
        user = await hass.auth.async_get_user(call.context.user_id) if call.context.user_id else None
        if call.context.user_id and (not user or not user.is_admin):
            raise Unauthorized()
        if action in ("provision", "configure", "revoke", "list", "users") and (not user or not user.is_admin):
            raise Unauthorized()
        room = call.data.get("room")
        async with lock:
            if action == "list":
                return {"rooms": [{"room": r, "area_id": transport.settings.get(r, {}).get("area_id", r),
                                   "user_id": p, **transport.status(p), **transport.settings.get(r,{}),
                                   "camera_entity_id": cameras.entity_id(r,"camera"),
                                   "motion_entity_id": cameras.entity_id(r,"motion"),
                                   "camera_online": cameras.store.fresh(r)} for r,p in transport.rooms.items()]}
            if action == "users":
                return {"users": [{"id": u.id, "name": u.name} for u in await hass.auth.async_get_users() if u.is_active and not u.is_admin and not u.system_generated]}
            if action == "provision":
                principal = call.data.get("user_id")
                target = await hass.auth.async_get_user(principal) if principal else None
                if not target or not target.is_active or target.is_admin:
                    raise ServiceValidationError("Use a dedicated active non-admin HA user")
                config = room_settings(call.data)
                try:
                    transport.provision(room, principal)
                except ValueError as error:
                    raise ServiceValidationError(str(error)) from None
                if room in cameras.store.frames:
                    cameras.store.frames[room].clear()
                    cameras.store.frames.pop(room)
                    cameras.store.principals.pop(room, None)
                    cameras.store.intervals.pop(room, None)
                    cameras.store.last_upload.pop(room, None)
                transport.settings[room] = config
                await persist()
                return {"room": room, "configured": True}
            if action == "configure":
                if room not in transport.rooms:
                    raise ServiceValidationError("Unknown room")
                transport.settings[room] = room_settings({**transport.settings.get(room, {}), **call.data})
                await persist()
                return {"room": room, "configured": True}
            if action == "revoke":
                if not isinstance(room, str) or room not in transport.rooms:
                    raise ServiceValidationError("Unknown room")
                transport.revoke(room)
                transport.settings.pop(room,None)
                await persist()
                return {"room": room, "configured": False}
            if action == "announce":
                message = call.data.get("message", "").strip()
                requested = call.data.get("rooms", [room] if room else [])
                if not message or len(message) > 500 or not requested or len(set(requested)) != len(requested):
                    raise ServiceValidationError("Explicit valid rooms and message required")
                try:
                    targets = expand_area_targets(transport.rooms, transport.settings, requested)
                except ValueError as error:
                    raise ServiceValidationError(str(error)) from None
                engine = er.async_get(hass).async_get_entity_id("tts", "tablet_assist_for_alexa", entry.entry_id + "_stream")
                if not engine:
                    raise ServiceValidationError("TAFA streaming TTS unavailable")
                results = {}
                for r in targets:
                    if quiet_now(transport.settings.get(r, {}), dt_util.now()):
                        results[r] = {"accepted": False, "status": "quiet_hours"}
                    elif not transport.announcement_ready(r):
                        results[r] = {"accepted": False, "status": "not_ready"}
                    else:
                        stream = async_create_stream(hass, engine, language="de")
                        stream.async_set_message(message)
                        try:
                            job = transport.submit_room(r, stream.url)
                        except ValueError:
                            raise ServiceValidationError("Invalid local TTS stream path") from None
                        results[r] = {"accepted": bool(job), "id": job, "status": "queued" if job else "not_ready"}
                return {"results": results}
        raise ServiceValidationError("Invalid action")

    async def ask(call):
        """One audible, locally opted-in yes/no question. No remote recorder API."""
        from ..automatic_notice_targets import EVENT_KEY, active_targets, discover_targets, saved_selections

        def unavailable(status):
            return {"status": status, "answer": "unavailable"}

        user = await hass.auth.async_get_user(call.context.user_id) if call.context.user_id else None
        if call.context.user_id and (not user or not user.is_admin):
            raise Unauthorized()
        message = call.data["text"].strip()
        event = call.data.get("event", "")
        room = call.data.get("room")
        fired = data.setdefault("automatic_notice_last_sent", {})
        if not message or (not event and not room):
            raise ServiceValidationError("Provide a question and an explicit room or notice event")
        if event:
            if not EVENT_KEY.fullmatch(event):
                raise ServiceValidationError("Invalid notice event")
            preferences = entry.options.get("automatic_notice_settings", {})
            preferences = preferences.get(event) if isinstance(preferences, dict) else None
            if not isinstance(preferences, dict) or preferences.get("enabled") is not True:
                return unavailable("notice_disabled")
            master = hass.states.get("input_boolean.tafa_automatische_hinweise")
            if master is not None and master.state != "on":
                return unavailable("notice_disabled")
            start, end = preferences.get("start"), preferences.get("end")
            now = dt_util.now().strftime("%H:%M")
            if not (isinstance(start, str) and isinstance(end, str) and TIME.fullmatch(start) and TIME.fullmatch(end)):
                return unavailable("invalid_time_window")
            if start != end and not (start <= now < end if start < end else now >= start or now < end):
                return unavailable("quiet_hours")
            cooldown = 10 if preferences.get("priority") == "Hoch" else 30
            if dt_util.utcnow().timestamp() - fired.get(event, 0) < cooldown * 60:
                return unavailable("cooldown")
            targets = active_targets(hass, saved_selections(entry).get(event, []))
            if len(targets) != 1:
                return unavailable("select_one_notice_target")
            speaker = next((x for x in discover_targets(hass) if x["entity_id"] == targets[0]), None)
            area = speaker.get("area_id") if speaker else None
            if not area:
                return unavailable("speaker_has_no_area")
            matches = [r for r in transport.rooms if transport.settings.get(r, {}).get("area_id", r) == area]
            if room:
                matches = [r for r in matches if r == room]
        else:
            try:
                matches = expand_area_targets(transport.rooms, transport.settings, [room])
            except ValueError:
                return unavailable("unknown_room")
        if len(matches) != 1:
            return unavailable("select_one_tablet")
        room = matches[0]
        settings = transport.settings.get(room, {})
        controller = data.get("wake_devices_dynamic")
        device = controller.devices.get(settings.get("wake_device_id"), {}) if controller else {}
        if not device or device.get("user_id") != transport.rooms[room] or device.get("muted", True):
            return unavailable("tablet_muted_or_unpaired")
        if quiet_now(settings, dt_util.now()):
            return unavailable("quiet_hours")
        if not transport.announcement_ready(room) or not transport.question_ready(room):
            return unavailable("tablet_not_ready_or_not_opted_in")
        engine = er.async_get(hass).async_get_entity_id("tts", DOMAIN, entry.entry_id + "_stream")
        if not engine:
            return unavailable("tts_unavailable")
        stream = async_create_stream(hass, engine, language="de")
        stream.async_set_message(message + " Nach der Ansage hört das Tablet kurz auf Ja oder Nein.")
        job_id = transport.submit_room(room, stream.url, question=True)
        if not job_id:
            return unavailable("tablet_not_ready")
        if event:
            fired[event] = dt_util.utcnow().timestamp()
        deadline = monotonic() + 100
        try:
            while monotonic() < deadline:
                principal = transport.rooms.get(room)
                if not principal:
                    return unavailable("tablet_unpaired")
                transport.status(principal, job_id)
                job = transport.jobs.get(job_id)
                if job is None or job.stage in {"cancelled", "error", "expired"}:
                    return {"status": "not_answered", "answer": "unavailable", "id": job_id}
                if job.stage == "done":
                    return {"status": "completed", "answer": job.answer, "id": job_id}
                await asyncio.sleep(.25)
            return {"status": "timeout", "answer": "no_reply", "id": job_id}
        finally:
            principal = transport.rooms.get(room)
            if principal:
                transport.cancel(principal, job_id)

    hass.services.async_register(DOMAIN, "ask", ask, schema=vol.Schema({
        vol.Required("text"): vol.All(str, vol.Length(min=1, max=420)),
        vol.Optional("room"): vol.All(str, vol.Length(min=1, max=64)),
        vol.Optional("event"): vol.All(str, vol.Length(min=1, max=48)),
    }), supports_response=SupportsResponse.ONLY)

    hass.services.async_register(DOMAIN, SERVICE, service, schema=vol.Schema({
        vol.Required("action"): vol.In(["list", "users", "provision", "configure", "revoke", "announce"]),
        vol.Optional("room"): vol.All(str, vol.Length(max=64)),
        vol.Optional("user_id"): vol.All(str, vol.Length(max=128)),
        vol.Optional("message"): vol.All(str, vol.Length(max=500)),
        vol.Optional("rooms"): vol.All([vol.All(str, vol.Length(max=64))], vol.Length(min=1,max=24)),
        vol.Optional("quiet_start"): vol.All(str,vol.Length(max=5)),
        vol.Optional("quiet_end"): vol.All(str,vol.Length(max=5)),
        vol.Optional("device_id"): vol.All(str,vol.Length(max=64)),
        vol.Optional("camera_enabled"): bool,
    }), supports_response=SupportsResponse.ONLY)


def unload_room_audio(hass):
    from .relay_room_camera import unload_room_cameras
    unload_room_cameras(hass)
    hass.data.get(DOMAIN, {}).pop(KEY, None)
    hass.data.get(DOMAIN, {}).pop("room_audio_save", None)
    if hass.services.has_service(DOMAIN, SERVICE):
        hass.services.async_remove(DOMAIN, SERVICE)
    if hass.services.has_service(DOMAIN, "ask"):
        hass.services.async_remove(DOMAIN, "ask")
