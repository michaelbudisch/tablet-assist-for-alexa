"""Control Center UI for administrator-managed, read-only HA sensor intents.

The TAFA App is the only user interface. All authoritative storage and
input validation live in the running TAFA HA integration. The Supervisor
token is used server-side only, never exposed in HTML.
"""
import html
import json

WS_TYPE = "tablet_assist_for_alexa/sensor_intents"


def command(token, action, intent_id="", entry=None):
    if not token:
        raise RuntimeError("TAFA-Verbindung zu Home Assistant fehlt.")
    from websockets.sync.client import connect
    with connect("ws://supervisor/core/websocket",
                 open_timeout=6, close_timeout=2) as ws:
        greeting = json.loads(ws.recv(timeout=8))
        if greeting.get("type") != "auth_required":
            raise RuntimeError("Home Assistant WebSocket nicht bereit.")
        ws.send(json.dumps({"type": "auth", "access_token": token}))
        if json.loads(ws.recv(timeout=8)).get("type") != "auth_ok":
            raise RuntimeError("TAFA benötigt eine autorisierte Home-Assistant-Verbindung.")
        request = {"id": 1, "type": WS_TYPE, "action": action}
        if action != "list":
            request["intent_id"] = intent_id
        if action == "upsert":
            request["entry"] = entry
        ws.send(json.dumps(request, ensure_ascii=False))
        for _ in range(8):
            reply = json.loads(ws.recv(timeout=10))
            if reply.get("id") != 1:
                continue
            if not reply.get("success"):
                error = reply.get("error") or {}
                if error.get("code") == "invalid_input":
                    raise ValueError(str(error.get("message") or "Ungültiger Sensor-Intent.")[:180])
                raise RuntimeError("TAFA-Intent-Verwaltung ist nicht erreichbar (" +
                                   str(error.get("code", "error"))[:30] + ").")
            result = reply.get("result")
            if not isinstance(result, dict):
                raise RuntimeError("TAFA meldet eine ungültige Antwort.")
            return result
    raise RuntimeError("TAFA-Intent-Verwaltung hat nicht geantwortet.")


def parse_form(fields):
    allowed = {"csrf", "lang", "tab", "action", "intent_id", "name",
               "entity_id", "phrases", "response", "enabled", "infobox"}
    if set(fields) - allowed or any(len(values) != 1 for values in fields.values()):
        raise ValueError("Ungültige oder doppelte Eingabefelder.")
    getter = lambda key: fields.get(key, [""])[0]
    if getter("action") not in ("intent_save", "intent_delete", "intent_toggle"):
        raise ValueError("Unbekannte Intent-Aktion.")
    identifier = getter("intent_id")
    if len(identifier) > 32:
        raise ValueError("Ungültige Intent-Kennung.")
    if getter("action") != "intent_save":
        if not identifier or set(fields) - {"csrf", "lang", "tab", "action", "intent_id"}:
            raise ValueError("Ungültiger Lösch-/Aktivierungsauftrag.")
        return getter("action").replace("intent_", ""), identifier, None
    raw = getter("phrases")
    if len(raw) > 1900:
        raise ValueError("Zu viele Sprachvarianten.")
    phrases = [x.strip() for x in raw.splitlines() if x.strip()]
    return "upsert", identifier, {
        "name": getter("name"), "entity_id": getter("entity_id"),
        "phrases": phrases, "response": getter("response"),
        "enabled": getter("enabled") == "1",
        "infobox": getter("infobox") == "1",
    }


def render_panel(token, lang, csrf, entities):
    en = lang == "en"
    t = lambda de, eng: eng if en else de
    esc = lambda v: html.escape(str(v if v is not None else ""), quote=True)
    try:
        data = command(token, "list")
        entries = data.get("items", [])
        if not isinstance(entries, list):
            raise RuntimeError("Invalid TAFA sensor intent inventory")
        status = ""
    except (OSError, RuntimeError, ValueError, TimeoutError) as exc:
        entries = []
        status = ('<p class="intent-warning" role="status">' +
                  esc(t("Intent-Verwaltung momentan nicht erreichbar. " +
                        "TAFA-Integration prüfen. ", "Intent service unavailable. Check TAFA backend. ")) +
                  esc(str(exc)[:120]) + '</p>')
    sensors = sorted((x for x in entities if x["id"].startswith("sensor.")),
                     key=lambda x: (x["name"].casefold(), x["id"]))[:1400]
    choices = ''.join(
        f'<option value="{esc(x["id"])}" label="{esc(x["name"])} · {esc(x["unit"])}"></option>'
        for x in sensors
    )
    datalist = f'<datalist id="tafa-intent-sensor-options">{choices}</datalist>'

    def item_form(row=None):
        row = row or {}
        ident = row.get("id", "")
        is_edit = bool(ident)
        name = row.get("name", "")
        entity = row.get("entity_id", "")
        phrases = row.get("phrases") or []
        response = row.get("response", "{name}: {wert} {einheit}.")
        enabled = row.get("enabled", True)
        infobox = row.get("infobox", True)
        title = name if is_edit else t("Neuen Sensor-Intent erstellen", "Create a sensor intent")
        tags = " · ".join(phrases[:2])
        hidden = (f'<input type="hidden" name="csrf" value="{esc(csrf)}">'
                  f'<input type="hidden" name="lang" value="{esc(lang)}">'
                  '<input type="hidden" name="tab" value="intents">'
                  '<input type="hidden" name="action" value="intent_save">'
                  f'<input type="hidden" name="intent_id" value="{esc(ident)}">')
        form = (
            '<form action="./" method="post" class="tafa-intent-form">' + hidden +
            f'<label><span>{t("Bezeichnung", "Name")}</span>'
            f'<input type="text" required name="name" minlength="2" maxlength="70" '
            f'value="{esc(name)}" placeholder="{esc(t("z. B. Heizraumtemperatur", "e.g. basement temperature"))}"></label>'
            f'<label><span>{t("Home-Assistant-Sensor", "Home Assistant sensor")}</span>'
            f'<input name="entity_id" type="text" list="tafa-intent-sensor-options" required '
            f'pattern="sensor\\.[a-z0-9_]+" maxlength="150" value="{esc(entity)}" '
            f'placeholder="sensor.…" autocomplete="off"></label>'
            f'<label><span>{t("Sprachbefehle – eine Variante pro Zeile (max. 12)", "Spoken phrases – one per line (max. 12)")}</span>'
            f'<textarea name="phrases" required rows="4" maxlength="1900" '
            f'placeholder="{esc(t("Zeige mir die Heizraumtemperatur", "Show me the basement temperature"))}">'
            f'{esc(chr(10).join(phrases))}</textarea></label>'
            f'<label><span>{t("Sprachantwort", "Spoken response")}</span>'
            f'<input type="text" name="response" maxlength="220" required value="{esc(response)}"></label>'
            '<p class="intent-hint">{wert} · {einheit} · {name} – ' +
            t("nur diese drei Platzhalter sind erlaubt.", "only these three placeholders are supported.") + '</p>'
            '<div class="intent-checks">'
            f'<label><input type="checkbox" name="enabled" value="1" {"checked" if enabled else ""}>'
            f'{t("Aktiviert", "Enabled")}</label>'
            f'<label><input type="checkbox" name="infobox" value="1" {"checked" if infobox else ""}>'
            f'{t("Sensor-Infobox anzeigen", "Display sensor infobox")}</label></div>'
            f'<button class="btn btn-primary" type="submit">{t("Sensor-Intent speichern", "Save sensor intent")}</button>'
            '</form>'
        )
        if not is_edit:
            return '<article class="work-card intent-card intent-new">' + f'<h3>{esc(title)}</h3>' + form + '</article>'
        extra = (
            '<div class="intent-actions">'
            f'<form method="post" action="./" class="intent-toggle-form">'
            f'<input type="hidden" name="csrf" value="{esc(csrf)}">'
            f'<input type="hidden" name="lang" value="{esc(lang)}">'
            '<input type="hidden" name="tab" value="intents">'
            '<input type="hidden" name="action" value="intent_toggle">'
            f'<input type="hidden" name="intent_id" value="{esc(ident)}">'
            f'<button type="submit" class="btn">{t("Deaktivieren", "Disable") if enabled else t("Aktivieren", "Enable")}</button>'
            '</form>'
            '<form method="post" action="./" class="intent-delete-form">'
            f'<input type="hidden" name="csrf" value="{esc(csrf)}">'
            f'<input type="hidden" name="lang" value="{esc(lang)}">'
            '<input type="hidden" name="tab" value="intents">'
            '<input type="hidden" name="action" value="intent_delete">'
            f'<input type="hidden" name="intent_id" value="{esc(ident)}">'
            f'<button type="submit" class="btn btn-danger">{t("Löschen", "Delete")}</button>'
            '</form></div>'
        )
        summary = (f'<strong>{esc(title)}</strong> '
                   f'<span class="intent-state">{"● " if enabled else "○ "}'
                   f'{t("Aktiv", "Active") if enabled else t("Pausiert", "Paused")}</span>'
                   f'<small>{esc(entity)} · {esc(tags)}</small>')
        return ('<details class="work-card intent-card"><summary>' + summary +
                '</summary>' + form + extra + '</details>')

    description = t(
        "Sensor auswählen, eigene Sprachvarianten festlegen und eine Antwort formulieren. "
        "TAFA prüft zuerst diese exakt passenden Leseabfragen, danach seine System-Intents und erst zuletzt das LLM. "
        "Neue Intents sind sofort aktiv – ohne Automation oder HA-Neustart.",
        "Choose a sensor, define spoken phrases and a response. TAFA checks exact read-only matches "
        "before built-in intents and LLM fallback. New entries activate without automations or restarting HA."
    )
    note = t(
        "Wichtig: Nur aktuelle Sensorwerte; keine Schaltbefehle, historischen Abfragen oder freien Skripte. "
        "Sprachvarianten dürfen nicht doppelt vorkommen. Es gelten weiterhin die HA-Leseberechtigungen.",
        "Read-only current sensor values: no commands, historical queries or executable scripts. "
        "Duplicate utterances are rejected; HA sensor read permissions still apply."
    )
    return ('<div class="intent-shell">'
            f'<p class="subtle">{esc(description)}</p>{status}'
            f'<p class="intent-hint">{esc(note)}</p>'
            + datalist + item_form() +
            f'<div class="intent-existing-head"><h3>{t("Eigene Sensor-Intents", "Custom sensor intents")}</h3>'
            f'<span class="status-pill">{len(entries)} / 40</span></div>'
            + (''.join(item_form(x) for x in entries)
               if entries else f'<p class="subtle">{t("Noch keine eigenen Sensor-Intents erstellt.", "No custom sensor intents yet.")}</p>')
            + '</div>')
