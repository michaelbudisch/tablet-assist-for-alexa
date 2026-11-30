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
    """Read-only, escaped, time-scoped diagnostics; no guessed correlations."""
    en = lang == "en"
    trans = lambda de, en_: en_ if en else de
    esc = lambda value: html.escape(str(value if value is not None else ""), quote=True)
    stats = {}
    try:
        data = snapshot(token)
        rows = data.get("items", [])[:20]
        stats = data.get("statistics") if isinstance(data.get("statistics"), dict) else {}
        error = ""
    except (OSError, RuntimeError, ValueError, TimeoutError, KeyError):
        rows = []
        error = trans("Sprachdiagnose momentan nicht erreichbar. HA-Verbindung prüfen.",
                      "Voice diagnostics unavailable. Check HA connection.")
    if error:
        content = '<p class="subtle" role="status">' + esc(error) + '</p>'
    elif not rows:
        observed = stats.get("observed_total", 0)
        if isinstance(observed, int) and observed > 0:
            content = '<p class="subtle">' + trans(
                "Keine Sprachereignisse in den letzten 15 Minuten; "
                "ältere Ereignisse wurden wie vorgesehen gelöscht. "
                "Seit dem Neustart insgesamt ", 
                "No voice events in the last 15 minutes; older events were "
                "deleted as intended. Total since restart: "
            ) + esc(observed) + '.</p>'
        else:
            content = '<p class="subtle">' + trans(
                "Seit dem Neustart noch kein TAFA-Sprachereignis erfasst. "
                "Wähle die TAFA-Pipeline und teste einen Sprachbefehl.",
                "No TAFA voice event observed since restart. "
                "Choose the TAFA pipeline and test a command.") + '</p>'
    else:
        kinds = {
            "wakeword": trans("Rufwort", "Wake word"),
            "stt": trans("Spracherkennung (STT)", "Speech recognition (STT)"),
            "conversation": trans("Gespräch / Intent", "Conversation / intent"),
            "action": trans("Bestätigte Schaltaktion", "Confirmed state change"),
            "tts_stream": trans("Sprachausgabe (TTS)", "Speech output (TTS)"),
        }
        reasons = {
            "accepted": trans("Erkannt", "Accepted"),
            "stale": trans("Ereignis zu alt", "Stale event"),
            "wrong_phrase": trans("Rufwort passt nicht", "Wake word mismatch"),
            "muted": trans("Mikrofon stumm", "Microphone muted"),
            "cooldown": trans("Sperrzeit aktiv", "Cooldown active"),
            "other_device_won": trans("Anderes Tablet hat Vorrang", "Another tablet won"),
            "state_confirmed": trans("Zustandswechsel durch HA bestätigt", "HA state change confirmed"),
        }
        sources = {
            "announcement": trans("Durchsage", "Announcement"),
            "reminder": trans("Erinnerung", "Reminder"),
            "ha_sentences": trans("HA-Satzautomation", "HA sentence trigger"),
            "local_data": trans("TAFA-Intent / Hausdaten", "TAFA intent / local data"),
            "llm": trans("KI-Gesprächsagent", "AI conversation agent"),
        }
        statuses = {
            "ok": trans("Erfolgreich", "Success"),
            "miss": trans("Nicht ausgeführt", "Skipped"),
            "error": trans("Fehler", "Error"),
            "published": trans("Ausgegeben", "Published"),
            "disabled": trans("Deaktiviert", "Disabled"),
        }
        items = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            kind_raw = row.get("kind", "")
            kind = esc(kinds.get(kind_raw, kind_raw))
            status = esc(statuses.get(row.get("status", ""), row.get("status", "")))
            when = esc(row.get("created_at", ""))
            device = esc(row.get("device_id") or trans("Nicht zugeordnet", "Unassigned"))
            backend = esc(row.get("backend") or row.get("route") or "")
            ms = esc(row.get("duration_ms", 0))
            fallback = trans(" · CPU-Fallback", " · CPU fallback") if row.get("fallback") else ""
            reason = reasons.get(row.get("reason", ""), "")
            handler = sources.get(row.get("resolved_by", ""), "")
            detail = (' · ' + esc(reason)) if reason else ""
            handled = (trans("Verarbeitet durch: ", "Handled by: ") + esc(handler) + ' · ') if handler else ""
            # No device or timing-based join: only a conversation entity may
            # have internal correlated stages. Native light actions are
            # confirmations, not proof of the complete STT -> TTS chain.
            isolation = "" if row.get("correlated") else trans(
                " · Eigenständiges Ereignis (nicht korreliert)",
                " · Separate event (not correlated)")
            stages = []
            for stage in row.get("steps", [])[:16]:
                if not isinstance(stage, dict):
                    continue
                stage_name = sources.get(stage.get("stage", ""), stage.get("stage", ""))
                stage_status = statuses.get(stage.get("status", ""), stage.get("status", ""))
                stages.append(
                    '<li><strong>' + esc(stage_name) + '</strong>: ' +
                    esc(stage_status) + ' · ' +
                    esc(stage.get("duration_ms", 0)) + ' ms</li>')
            items.append(
                '<details class="work-card tafa-trace"><summary><strong>' +
                kind + '</strong> · ' + status + detail + ' · ' + ms + ' ms · ' + when +
                '</summary><p class="subtle">' + handled +
                trans("Gerät: ", "Device: ") + device + ' · ' +
                trans("Route: ", "Route: ") + backend + fallback + isolation +
                '</p><ol>' + ''.join(stages) + '</ol></details>')
        content = ''.join(items)
    label = trans("Aktualisieren", "Refresh")
    refresh = ('<a class="button" href="?tab=diagnostics&amp;lang=' +
               ('en' if en else 'de') + '" aria-label="' + esc(label) +
               '">' + esc(label) + '</a>')
    uptime = stats.get("uptime_seconds")
    observed = stats.get("observed_total")
    counter = ""
    if isinstance(uptime, int) and isinstance(observed, int):
        counter = ('<p class="subtle">' + trans(
            "Seit Neustart: ", "Since restart: ") + esc(observed) + trans(
            " Ereignisse · Diagnose läuft seit ", " events · diagnostic uptime ") +
            esc(uptime) + ' s</p>')
    return (
        '<section class="work-card"><h3>' +
        trans("Letzte Sprachabläufe", "Recent voice events") +
        '</h3><p class="subtle">' +
        trans("Nur flüchtige Metadaten (maximal 48 Ereignisse, 15 Minuten). "
              "Die lokale HA-Satzerkennung kann Befehle vor dem Gesprächsrouter "
              "verarbeiten. Rufwort, STT, bestätigte Aktionen und TTS bleiben "
              "ohne gemeinsame Anfragekennung getrennt; keine Aufnahmen oder "
              "Gesprächsabschriften.",
              "Temporary metadata only (48 events, 15 minutes). "
              "Native HA sentence handling may bypass the conversation router. "
              "Wakeword, STT, confirmed actions and TTS remain separate without "
              "a shared request ID; no recordings or transcripts.") +
        '</p>' + refresh + counter + content + '</section>')
