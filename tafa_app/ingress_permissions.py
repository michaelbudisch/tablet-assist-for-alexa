"""Authorization of the single Supervisor ingress panel, including POST actions."""
import json
import re
import threading
import time

from speech_source import load_supervisor_options

_PEER = "172.30.32.2"
_LOCAL = frozenset(("127.0.0.1", "::1"))
_ID = re.compile(r"[0-9a-f]{32}", re.I)
_LOCK = threading.Lock()
_CACHE = {"timestamp": 0.0, "records": {}}

def _fetch_users(token):
    """Use TAFA's internal Supervisor token, never the browser's identity token."""
    from websockets.sync.client import connect

    with connect("ws://supervisor/core/websocket", open_timeout=4, close_timeout=2) as ws:
        first = json.loads(ws.recv(timeout=5))
        if first.get("type") == "auth_required":
            ws.send(json.dumps({"type": "auth", "access_token": token}))
            first = json.loads(ws.recv(timeout=5))
        if first.get("type") != "auth_ok":
            raise RuntimeError("HA authorization unavailable")
        ws.send(json.dumps({"id": 1, "type": "config/auth/list"}))
        for _ in range(24):
            response = json.loads(ws.recv(timeout=6))
            if response.get("id") != 1:
                continue
            if response.get("success") is not True:
                raise RuntimeError("HA user lookup forbidden")
            rows = response.get("result")
            if not isinstance(rows, list) or len(rows) > 1024:
                raise RuntimeError("HA user lookup invalid")
            return {
                user["id"]: {
                    "active": user.get("is_active") is True,
                    "admin": user.get("is_owner") is True or
                    "system-admin" in user.get("group_ids", []),
                }
                for user in rows
                if isinstance(user, dict) and isinstance(user.get("id"), str)
                and isinstance(user.get("group_ids"), list)
            }
        raise RuntimeError("HA user lookup timed out")


def _lookup_user(token, user_id):
    # Avoid a fresh Core websocket for every JS/CSS request; ten seconds is
    # a bounded upper window for membership revocation to take effect.
    with _LOCK:
        now = time.monotonic()
        if now - _CACHE["timestamp"] >= 10:
            records = _fetch_users(token)
            _CACHE.update(timestamp=now, records=records)
        return _CACHE["records"].get(user_id)


def ingress_allowed(peer, remote_user_id, token):
    """Fail closed for unknown clients, missing header, inactive users and errors."""
    if peer in _LOCAL:
        # Local app-internal probes only; the ingress port is not exposed
        # to the LAN and localhost is never forwarded to clients.
        return True
    if peer != _PEER or not token or not isinstance(remote_user_id, str):
        return False
    user_id = remote_user_id.strip()
    if not _ID.fullmatch(user_id):
        return False
    try:
        user = _lookup_user(token, user_id)
        if not user or not user["active"]:
            return False
        if user["admin"]:
            return True
        options = load_supervisor_options(token)
        return options.get("allow_user_tablet_settings") is True
    except (OSError, RuntimeError, ValueError, TimeoutError, KeyError, TypeError):
        return False
