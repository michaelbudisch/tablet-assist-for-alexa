"""Admin-only TAFA Control Center view for bounded HA voice traces."""
import html
import json

WS_TYPE = "tablet_assist_for_alexa/voice_diagnostics"


def snapshot(token):
    if not token:
        raise RuntimeError("Home Assistant not connected")
    from websockets.sync.client import connect
    with connect("ws://supervisor/core/websocket", open_timeout=5, close_timeout=2) as ws:
        if json.loads(ws.recv(timeout=6)).get("type") != "auth_required":
            raise RuntimeError("HA WebSocket unavailable")
        ws.send(json.dumps({"type": "auth", "access_token": token}))
        if json.loads(ws.recv(timeout=6)).get("type") != "auth_ok":
            raise RuntimeError("HA authorization failed")
        ws.send(json.dumps({"id": 1, "type": WS_TYPE, "limit": 20}))
        for _ in range(8):
            result = json.loads(ws.recv(timeout=8))
            if result.get("id") == 1:
                if not result.get("success"):
                    raise RuntimeError("Voice diagnostics not installed")
                payload = result.get("result")
                if not isinstance(payload, dict) or not isinstance(payload.get("items"), list):
                    raise RuntimeError("Unexpected diagnostics reply")
                return payload
        raise RuntimeError("Voice diagnostics timeout")


def render_panel(token, lang="de"):
    en = lang == "en"
    trans = lambda de, en_: en_ if en else de
    esc = lambda value: html.escape(str(value or ""), quote=True)
    try:
        data = snapshot(token)
        rows = data.get("items", [])[:20]
        error = ""
    except (OSError, RuntimeError, ValueError, TimeoutError, KeyError):
        rows = []
        error = trans("Noch keine Diagnosedaten erreichbar. Integration und Update prüfen.",
                      "Diagnostics unavailable. Check the integration and update.")
    if error:
        content = '<p class="subtle" role="status">' + esc(error) + '</p>'
    elif not rows:
        content = '<p class="subtle">' + trans(
            "Noch keine Sprachereignisse seit dem letzten Neustart.",
            "No voice events since the last restart.") + '</p>'
    else:
        items = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            kind = esc(row.get("kind", ""))
            status = esc(row.get("status", ""))
            when = esc(row.get("created_at", ""))
            device = esc(row.get("device_id") or trans("Nicht zugeordnet", "Unassigned"))
            backend = esc(row.get("backend") or row.get("route") or "")
            ms = esc(row.get("duration_ms", 0))
            fallback = trans(" · CPU-Fallback", " · CPU fallback") if row.get("fallback") else ""
            stages = []
            for stage in row.get("steps", [])[:16]:
                if not isinstance(stage, dict):
                    continue
                stages.append(
                    '<li><strong>' + esc(stage.get("stage")) + '</strong>: ' +
                    esc(stage.get("status")) + ' · ' +
                    esc(stage.get("duration_ms", 0)) + ' ms</li>')
            items.append(
                '<details class="work-card tafa-trace"><summary><strong>' +
                kind + '</strong> · ' + status + ' · ' + ms + ' ms · ' + when +
                '</summary><p class="subtle">' +
                trans("Gerät: ", "Device: ") + device + ' · ' +
                trans("Route: ", "Route: ") + backend + fallback +
                '</p><ol>' + ''.join(stages) + '</ol></details>')
        content = ''.join(items)
    return (
        '<section class="work-card"><h3>' +
        trans("Letzte Sprachabläufe", "Recent voice events") +
        '</h3><p class="subtle">' +
        trans("Nur flüchtige Metadaten (maximal 48 Einträge, 15 Minuten). "
              "STT und TTS ohne gemeinsame Anfragekennung erscheinen getrennt; "
              "keine Audioaufnahmen oder Gesprächsabschriften.",
              "Temporary metadata only (up to 48 entries, 15 minutes). "
              "STT/TTS without a shared request ID remain separate. "
              "No audio recordings or transcripts.") +
        '</p>' + content + '</section>')
