"""Control Center UI for administrator-managed, read-only HA sensor intents.

The TAFA App is the only user interface. All authoritative storage and
input validation live in the running TAFA HA integration. The Supervisor
token is used server-side only, never exposed in HTML.
"""
import html
import json

WS_TYPE = "tablet_assist_for_alexa/sensor_intents"
PERIODS = ("heute", "woche", "monat", "jahr")
READABLE_DOMAINS = frozenset(("sensor", "binary_sensor", "input_number", "input_boolean", "input_select", "counter", "number", "select"))
PERIOD_LABELS = {"heute":("Heute","Today"),"woche":("Diese Woche","This week"),"monat":("Dieser Monat","This month"),"jahr":("Dieses Jahr","This year")}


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
               "entity_id", "secondary_entity_id", "phrases", "response", "enabled", "infobox",
               "unavailable_response", "stale_after_minutes", "stale_response"}
    for n in range(4):
        allowed.update((f"rule_{n}_state", f"rule_{n}_response"))
    for period in PERIODS:
        allowed.update(("period_" + period + "_entity_id",
                        "period_" + period + "_secondary_entity_id"))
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
    periods = {}
    for period in PERIODS:
        first = getter("period_" + period + "_entity_id")
        second = getter("period_" + period + "_secondary_entity_id")
        if first or second:
            periods[period] = {"entity_id": first, "secondary_entity_id": second}
    rules = []
    for n in range(4):
        state, text = getter(f"rule_{n}_state"), getter(f"rule_{n}_response")
        if state or text:
            rules.append({"state": state, "response": text})
    freshness = getter("stale_after_minutes").strip() or "0"
    if not freshness.isdecimal() or len(freshness) > 4:
        raise ValueError("Messwert-Aktualität muss eine Ganzzahl in Minuten sein.")
    return "upsert", identifier, {
        "name": getter("name"), "entity_id": getter("entity_id"),
        "secondary_entity_id": getter("secondary_entity_id"),
        "periods": periods, "phrases": phrases, "response": getter("response"),
        "state_rules": rules, "unavailable_response": getter("unavailable_response"),
        "stale_after_minutes": int(freshness), "stale_response": getter("stale_response"),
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
    sensors = sorted((x for x in entities if x["id"].split(".",1)[0] in READABLE_DOMAINS),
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
        secondary = row.get("secondary_entity_id", "")
        periods = row.get("periods") or {}
        phrases = row.get("phrases") or []
        response = row.get("response", "{name}: {wert} {einheit}.")
        enabled = row.get("enabled", True)
        infobox = row.get("infobox", True)
        rules = row.get("state_rules") or []
        unavailable = row.get("unavailable_response") or ""
        stale_minutes = row.get("stale_after_minutes") or 0
        stale_message = row.get("stale_response") or ""
        title = name if is_edit else t("Neuen Sensor-Intent erstellen", "Create a sensor intent")
        def sensor_field(field, label, value="",required=False):
            return (f'<label><span>{esc(label)}</span>'
                f'<input name="{esc(field)}" type="text" list="tafa-intent-sensor-options" '
                f'pattern="(sensor|binary_sensor|input_number|input_boolean|input_select|counter|number|select)\\.[a-z0-9_]+" maxlength="150" {"required" if required else ""} '
                f'value="{esc(value)}" placeholder="sensor.…" autocomplete="off"></label>')
        period_inputs = []
        for period in PERIODS:
            label = PERIOD_LABELS[period][int(en)]
            pair = periods.get(period) or {}
            period_inputs.append(
                '<div class="intent-period-row">'
                f'<strong>{esc(label)}</strong>'
                + sensor_field("period_" + period + "_entity_id",
                      t("Verbrauch / Hauptwert","Consumption / primary value"),
                      pair.get("entity_id",""))
                + sensor_field("period_" + period + "_secondary_entity_id",
                      t("Kosten / Zusatzwert (optional)","Cost / extra value (optional)"),
                      pair.get("secondary_entity_id",""))
                + '</div>')
        period_editor = (
            '<details class="intent-period-editor" ' + ('open' if periods else '') + '>'
            f'<summary>{t("Zeiträume & kombinierte Sensoren", "Time periods & combined sensors")}</summary>'
            '<p class="intent-hint">'+t(
                "Pro Zeitraum bis zu zwei fertige HA-Sensorwerte zuordnen. TAFA berechnet keine Monats- oder Jahreswerte aus momentanen Wattzahlen.",
                "Choose up to two existing HA sensors per period. TAFA does not derive monthly or yearly totals from current watts."
            )+'</p>'
            + ''.join(period_inputs) + '</details>'
        )
        rule_inputs = []
        for n in range(4):
            item = rules[n] if n < len(rules) else {}
            rule_inputs.append(
                '<div class="intent-rule-row">'
                f'<label><span>{t("Statuswert","State value")} {n+1}</span>'
                f'<input name="rule_{n}_state" maxlength="48" value="{esc(item.get("state",""))}" '
                'placeholder="on / off / Boost / Standby"></label>'
                f'<label><span>{t("Antwort bei diesem Status","Response for this state")}</span>'
                f'<input name="rule_{n}_response" maxlength="320" value="{esc(item.get("response",""))}" '
                f'placeholder="{esc(t("TAFA meldet: ...","TAFA reports: ..."))}"></label>'
                '</div>'
            )
        state_editor = (
            '<details class="intent-period-editor intent-logic-editor" '
            + ('open' if rules or unavailable or stale_minutes else '') + '>'
            f'<summary>{t("Status- und Aktualitätsbausteine (optional)", "State and freshness rules (optional)")}</summary>'
            '<p class="intent-hint">' +
            t("Beispiel: Bei Status „on“ eine Störungsmeldung, bei „off“ Entwarnung. "
              "Die Logik des gewählten HA-Helfers bleibt unverändert.",
              "Example: on = alert; off = normal. All underlying logic remains in the Home Assistant helper.")
            + '</p>' + ''.join(rule_inputs)
            + f'<label><span>{t("Antwort bei nicht verfügbarem Sensor", "Unavailable sensor response")}</span>'
              f'<input type="text" name="unavailable_response" maxlength="320" value="{esc(unavailable)}"></label>'
            + f'<label><span>{t("Messwert maximal so alt (Minuten, 0 = aus)", "Maximum reading age (minutes, 0 = off)")}</span>'
              f'<input type="number" name="stale_after_minutes" min="0" max="1440" value="{esc(stale_minutes)}"></label>'
            + f'<label><span>{t("Antwort bei veraltetem Messwert", "Stale reading response")}</span>'
              f'<input type="text" name="stale_response" maxlength="320" value="{esc(stale_message)}"></label>'
            + '</details>'
        )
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
            + sensor_field("entity_id", t("Aktueller Hauptsensor (optional bei Zeiträumen)","Current primary sensor (optional for periods)"), entity)
            + sensor_field("secondary_entity_id", t("Aktueller Zusatzsensor (optional)","Current extra sensor (optional)"), secondary)
            + period_editor + state_editor +
            f'<label><span>{t("Sprachbefehle (max. 12) – {zeitraum} für variable Zeitangaben", "Voice phrases (max. 12) – {zeitraum} for variable time periods")}</span>'
            f'<textarea name="phrases" required rows="4" maxlength="1900" '
            f'placeholder="{esc(t("Zeige mir die Heizraumtemperatur", "Show me the basement temperature"))}">'
            f'{esc(chr(10).join(phrases))}</textarea></label>'
            f'<label><span>{t("Sprachantwort", "Spoken response")}</span>'
            f'<input type="text" name="response" maxlength="320" required value="{esc(response)}"></label>'
            '<p class="intent-hint">{wert} · {einheit} · {name} · {wert2} · {einheit2} · {name2} · {zeitraum} · {status} – ' +
            t("nur diese Textplatzhalter sind erlaubt. Die zweite Messgröße muss konfiguriert sein, sobald die Vorlage sie benutzt.", "Only these text placeholders are supported. Configure a second sensor whenever the reply uses it.") + '</p>'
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
        "Home-Assistant-Helfer oder Sensoren zuordnen, optional mit Statusregeln und Aktualitätsprüfung. "
        "Bis zu zwei lesbare Entitäten pro Zeitraum: Heute, Woche, Monat und Jahr. "
        "Eine Sprachvariante wie „Wie viel Strom hat die Wärmepumpe {zeitraum} verbraucht?“ erkennt automatisch „heute“, „diese Woche“, „diesen Monat“ und „dieses Jahr“. "
        "TAFA liest ausschließlich bereits vorhandene Sensorwerte – ohne LLM. Neue Einträge gelten ohne Neustart.",
        "Use existing Home Assistant helper states, optional state rules and freshness checks. "
        "Assign up to two readable entities for today, week, month and year. "
        "A voice phrase like “How much energy did the heat pump use {zeitraum}?” expands into supported German period synonyms. "
        "TAFA reads already aggregated sensor states without an LLM. Entries activate without restarting HA."
    )
    note = t(
        "Wichtig: Für Wochen-, Monats- oder Jahreswerte muss bereits ein passender HA-Sensor existieren. "
        "TAFA schätzt keine Verbrauchswerte. Keine Schaltbefehle, freien Skripte oder rückwirkenden Zeiträume. "
        "Es gelten weiterhin die HA-Leseberechtigungen.",
        "Read-only current sensor values: no commands, historical queries or executable scripts. "
        "Duplicate utterances are rejected; HA sensor read permissions still apply."
    )
    helper_link = ('<p class="intent-hint">'
                   '<a href="/config/helpers" target="_top" rel="noopener noreferrer">'
                   + t("Helfer in Home Assistant verwalten", "Manage helpers in Home Assistant")
                   + '</a> · '
                   + t("Berechnungen in HA-Template-Helfern bearbeiten; TAFA liest nur Ergebnisse.",
                       "Keep calculations in HA template helpers; TAFA reads their results.")
                   + '</p>')
    return ('<div class="intent-shell">'
            f'<p class="subtle">{esc(description)}</p>' + helper_link + status +
            f'<p class="intent-hint">{esc(note)}</p>'
            + datalist + item_form() +
            f'<div class="intent-existing-head"><h3>{t("Eigene Sensor-Intents", "Custom sensor intents")}</h3>'
            f'<span class="status-pill">{len(entries)} / 40</span></div>'
            + (''.join(item_form(x) for x in entries)
               if entries else f'<p class="subtle">{t("Noch keine eigenen Sensor-Intents erstellt.", "No custom sensor intents yet.")}</p>')
            + '</div>')
