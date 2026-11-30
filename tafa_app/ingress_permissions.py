"""Authorize the existing Supervisor Ingress TAFA Control Center.

Ingress session identity and groups are signed by Home Assistant Supervisor.
Supervisor removes incoming X-Remote-User-* headers before forwarding and
supplies them for the authenticated session. Trust them ONLY from the fixed
Supervisor ingress peer, never from the browser or a host-exposed port.

Avoid Core WebSocket lookup on each page/asset: it can return 502 during
Core/Supervisor restarts, delaying or blocking even the admin Control Center.
"""
import re

from speech_source import load_supervisor_options

_PEER = "172.30.32.2"
_LOCAL = frozenset(("127.0.0.1", "::1"))
_ID = re.compile(r"[0-9a-f]{32}", re.I)
_ADMIN_GROUP = "system-admin"


def ingress_allowed(peer, remote_user_id, remote_user_groups, token):
    """Allow only verified ingress users, admins, or explicitly opted-in users.

    This controls all HTTP GET/POST including static assets, voice and
    install endpoints. It never trusts a claimed admin group from a client
    outside the Supervisor ingress network peer.
    """
    if peer in _LOCAL:
        # Internal app-only callers; no 8099 host port is exposed.
        return True
    if peer != _PEER or not token or not isinstance(remote_user_id, str):
        return False
    if not _ID.fullmatch(remote_user_id):
        return False
    if not isinstance(remote_user_groups, str) or len(remote_user_groups) > 1024:
        return False
    groups = {item.strip() for item in remote_user_groups.split(",") if item.strip()}
    if _ADMIN_GROUP in groups:
        return True
    try:
        # Use the authoritative Supervisor option, not /data/options.json:
        # a saved checkbox must take effect even before the App restarts.
        options = load_supervisor_options(token)
        return options.get("allow_user_tablet_settings") is True
    except (OSError, RuntimeError, ValueError, TimeoutError, KeyError, TypeError):
        return False
