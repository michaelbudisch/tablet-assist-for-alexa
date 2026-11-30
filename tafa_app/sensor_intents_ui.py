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
        if action in ("upsert", "preview"):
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


def render_panel(token, lang, csrf, entities, audit=None):
    """Compact progressive editor; read-only HA bindings and schema stay unchanged."""
    en = lang == "en"
    t = lambda de, eng: eng if en else de
    esc = lambda value: html.escape(str(value if value is not None else ""), quote=True)

    quality = {}
    try:
        data = command(token, "list")
        entries = data.get("items", [])
        quality = data.get("quality", {}) if isinstance(data.get("quality"), dict) else {}
        if not isinstance(entries, list):
            raise RuntimeError("TAFA-Intent-Liste ungültig.")
        status = ""
        ready = True
    except (OSError, RuntimeError, ValueError, TimeoutError) as exc:
        entries, ready = [], False
        status = (
            '<p class="intent-warning" role="alert">'
            + esc(t("Intent-Verwaltung nicht erreichbar – TAFA-Integration prüfen. ",
                    "Intent service unavailable – check the TAFA integration. "))
            + esc(str(exc)[:120]) + '</p>'
        )

    sensors = sorted(
        (item for item in entities
         if item.get("id", "").split(".", 1)[0] in READABLE_DOMAINS),
        key=lambda item: (item.get("name", "").casefold(), item["id"])
    )[:1400]
    datalist = (
        '<datalist id="tafa-intent-sensor-options">'
        + ''.join(
            f'<option value="{esc(item["id"])}" label="{esc(item.get("name", ""))} · {esc(item.get("unit", ""))}"></option>'
            for item in sensors
        ) + '</datalist>'
    )

    def sensor_field(field, title, value=""):
        return (
            '<label class="intent-field">'
            f'<span>{esc(title)}</span>'
            f'<input type="text" name="{esc(field)}" list="tafa-intent-sensor-options" '
            'pattern="(sensor|binary_sensor|input_number|input_boolean|input_select|counter|number|select)\\.[a-z0-9_]+" '
            f'maxlength="150" value="{esc(value)}" placeholder="sensor.…" autocomplete="off">'
            '</label>'
        )

    def item_form(row=None):
        row = row or {}
        identifier = row.get("id", "")
        editing = bool(identifier)
        title = row.get("name", "")
        phrases = row.get("phrases") or []
        current = row.get("entity_id") or ""
        extra = row.get("secondary_entity_id") or ""
        periods = row.get("periods") or {}
        rules = row.get("state_rules") or []
        enabled = row.get("enabled", True)
        infobox = row.get("infobox", True)
        response = row.get("response", "{name}: {wert} {einheit}.")
        unavailable = row.get("unavailable_response") or ""
        stale = row.get("stale_after_minutes") or 0
        stale_response = row.get("stale_response") or ""

        hidden = (
            f'<input type="hidden" name="csrf" value="{esc(csrf)}">'
            f'<input type="hidden" name="lang" value="{esc(lang)}">'
            '<input type="hidden" name="tab" value="intents">'
            '<input type="hidden" name="action" value="intent_save">'
            f'<input type="hidden" name="intent_id" value="{esc(identifier)}">'
        )

        voice = (
            '<section class="intent-step intent-step-voice">'
            '<div class="intent-step-head"><span class="intent-step-number">1</span><div>'
            f'<h4>{t("Sprachbefehl", "Voice command")}</h4>'
            f'<p>{t("Was soll TAFA erkennen?", "What should TAFA recognize?")}</p>'
            '</div></div>'
            '<label class="intent-field">'
            f'<span>{t("Bezeichnung", "Name")}</span>'
            f'<input type="text" name="name" minlength="2" maxlength="70" required '
            f'placeholder="{esc(t("z. B. Warmwasserverbrauch", "e.g. hot water usage"))}" value="{esc(title)}">'
            '</label>'
            '<label class="intent-field">'
            f'<span>{t("Formulierungen", "Utterances")} <small>{len(phrases) if editing else "1–12"} '
            f'{t("hinterlegt" if editing else "Varianten", "saved" if editing else "variants")}</small></span>'
            f'<textarea name="phrases" rows="4" maxlength="1900" required '
            f'placeholder="{esc(t("Wie viel Strom verbraucht die Wärmepumpe?", "How much electricity does the heat pump use?"))}">'
            f'{esc(chr(10).join(phrases))}</textarea>'
            '</label>'
            f'<p class="intent-help">{t("Eine Zeile pro Satzmuster. (A|B) = Alternative · [Wort] = optional · {zeitraum} = Zeitraum. Beispiel: (wie hoch ist|zeige mir) [die] Solarleistung [gerade|aktuell]", "One pattern per line. (A|B) = alternative · [word] = optional · {zeitraum} = period. Example: (what is|show me) [the] solar power [now|currently]")}</p>'
            '</section>'
        )
        sources = (
            '<section class="intent-step intent-step-sources">'
            '<div class="intent-step-head"><span class="intent-step-number">2</span><div>'
            f'<h4>{t("Datenquelle", "Data source")}</h4>'
            f'<p>{t("HA-Sensor oder Helfer auswählen", "Choose HA sensor or helper")}</p>'
            '</div></div>'
            + sensor_field("entity_id", t("Hauptwert", "Primary value"), current)
            + sensor_field("secondary_entity_id",
                           t("Zweiter Wert (optional)", "Second value (optional)"), extra)
            + '<div class="intent-inline-help">'
            + t("Berechnungen bleiben in Home Assistant.", "Calculations remain in Home Assistant.")
            + ' <a href="/config/helpers" target="_top" rel="noopener noreferrer">'
            + t("Helfer verwalten", "Manage helpers")
            + '</a></div></section>'
        )
        answer = (
            '<section class="intent-step intent-step-answer">'
            '<div class="intent-step-head"><span class="intent-step-number">3</span><div>'
            f'<h4>{t("Sprachantwort", "Spoken answer")}</h4>'
            f'<p>{t("So formuliert TAFA das Ergebnis", "How TAFA presents the result")}</p>'
            '</div></div>'
            '<label class="intent-field">'
            f'<span>{t("Antwortvorlage", "Response template")}</span>'
            f'<textarea name="response" rows="2" maxlength="320" required>{esc(response)}</textarea>'
            '</label>'
            '<p class="intent-help intent-template-help">'
            '<code>{wert}</code><code>{einheit}</code><code>{name}</code>'
            '<code>{wert2}</code><code>{einheit2}</code><code>{zeitraum}</code>'
            '<code>{status}</code><code>{name2}</code></p>'
            '</section>'
        )

        period_rows = []
        for period in PERIODS:
            pair = periods.get(period) or {}
            period_rows.append(
                '<div class="intent-period-row">'
                f'<strong>{esc(PERIOD_LABELS[period][int(en)])}</strong>'
                + sensor_field(f"period_{period}_entity_id",
                               t("Hauptwert", "Primary"), pair.get("entity_id", ""))
                + sensor_field(f"period_{period}_secondary_entity_id",
                               t("Zusatzwert", "Secondary"), pair.get("secondary_entity_id", ""))
                + '</div>'
            )
        period_hint = (
            f'<span class="intent-config-chip">{len(periods)} '
            f'{t("Zeiträume", "periods")}</span>' if periods else ''
        )
        period_editor = (
            '<details class="intent-advanced intent-period-editor">'
            '<summary><span class="intent-advanced-title">'
            f'{t("Zeiträume & Zusatzwerte", "Periods & extra values")}</span>'
            + period_hint + '<span class="intent-advanced-arrow" aria-hidden="true"></span></summary>'
            '<div class="intent-advanced-content">'
            f'<p class="intent-help">{t("Nur erforderlich, wenn eine Frage verschiedene Zeiträume verwendet. Pro Zeitraum bis zu zwei bereits berechnete HA-Werte.", "Only needed for period-based questions. Pick up to two already calculated HA values per period.")}</p>'
            + ''.join(period_rows) + '</div></details>'
        )

        rule_rows = []
        for index in range(4):
            item = rules[index] if index < len(rules) else {}
            rule_rows.append(
                '<div class="intent-rule-row">'
                '<label class="intent-field">'
                f'<span>{t("Status", "State")} {index + 1}</span>'
                f'<input type="text" name="rule_{index}_state" maxlength="48" '
                f'value="{esc(item.get("state", ""))}" placeholder="on / off / Boost">'
                '</label>'
                '<label class="intent-field">'
                f'<span>{t("Antwort für diesen Status", "Response for this state")}</span>'
                f'<input type="text" name="rule_{index}_response" maxlength="320" '
                f'value="{esc(item.get("response", ""))}" '
                f'placeholder="{esc(t("z. B. Keine Störung erkannt.", "e.g. No fault detected."))}">'
                '</label></div>'
            )
        rule_hint = (
            f'<span class="intent-config-chip">{len(rules)} '
            f'{t("Regeln", "rules")}</span>' if rules else ''
        )
        if stale:
            rule_hint += f'<span class="intent-config-chip">{esc(stale)} min</span>'
        logic_editor = (
            '<details class="intent-advanced intent-logic-editor">'
            '<summary><span class="intent-advanced-title">'
            f'{t("Status & Verfügbarkeit", "Status & availability")}</span>'
            + rule_hint + '<span class="intent-advanced-arrow" aria-hidden="true"></span></summary>'
            '<div class="intent-advanced-content">'
            f'<p class="intent-help">{t("Optional: andere Antworten für on, off, Standby oder Boost; veraltete Werte melden.", "Optional: reply differently for on, off, Standby or Boost; warn on stale readings.")}</p>'
            + ''.join(rule_rows)
            + '<div class="intent-availability-fields">'
            '<label class="intent-field">'
            f'<span>{t("Falls nicht verfügbar", "When unavailable")}</span>'
            f'<input type="text" name="unavailable_response" maxlength="320" value="{esc(unavailable)}"></label>'
            '<label class="intent-field">'
            f'<span>{t("Maximales Messwertalter (Minuten)", "Maximum reading age (minutes)")}</span>'
            f'<input type="number" name="stale_after_minutes" min="0" max="1440" value="{esc(stale)}"></label>'
            '<label class="intent-field intent-stale-message">'
            f'<span>{t("Antwort bei veraltetem Wert", "Response for stale reading")}</span>'
            f'<input type="text" name="stale_response" maxlength="320" value="{esc(stale_response)}"></label>'
            '</div></div></details>'
        )

        footer = (
            '<div class="intent-form-footer">'
            '<div class="intent-checks">'
            f'<label><input type="checkbox" name="enabled" value="1" {"checked" if enabled else ""}>'
            f'{t("Aktiviert", "Enabled")}</label>'
            f'<label><input type="checkbox" name="infobox" value="1" {"checked" if infobox else ""}>'
            f'{t("Infobox anzeigen", "Show infobox")}</label>'
            '</div>'
            f'<button type="submit" class="btn btn-primary intent-save">{t("Änderungen speichern" if editing else "Intent erstellen", "Save changes" if editing else "Create intent")}</button>'
            '</div>'
        )
        form = (
            '<form action="./" method="post" class="tafa-intent-form">'
            + hidden
            + '<div class="intent-builder-grid">' + voice + sources + answer + '</div>'
            + '<div class="intent-advanced-grid">' + period_editor + logic_editor + '</div>'
            + footer + '</form>'
        )
        if not editing:
            return form

        source_label = current or (
            f'{len(periods)} {t("Zeiträume konfiguriert", "periods configured")}'
            if periods else t("Keine Quelle", "No source")
        )
        tag = t("Aktiv", "Active") if enabled else t("Pausiert", "Paused")
        state_quality = (quality.get(identifier) or {}).get("status", "unknown")
        qnames = {"available": t("Messwerte verfügbar", "Sources available"),
                  "unavailable": t("Sensor nicht verfügbar", "Source unavailable"),
                  "stale": t("Messwert veraltet", "Reading stale"),
                  "missing": t("Quelle fehlt", "Source missing"),
                  "unknown": t("Daten ungeprüft", "Unchecked")}
        quality_label = qnames.get(state_quality, qnames["unknown"])
        summary = (
            '<span class="intent-entry-glyph" aria-hidden="true">◈</span>'
            '<span class="intent-entry-copy">'
            f'<strong>{esc(title)}</strong><small>{esc(source_label)}</small>'
            '</span>'
            '<span class="intent-entry-meta">'
            f'<span class="intent-phrase-chip">{len(phrases)} {t("Befehle", "phrases")}</span>'
            f'<span class="intent-config-chip" title="{esc(t("Recorder-Statistik hier nicht geprüft", "Recorder statistics not checked here"))}">{esc(quality_label)}</span>'
            f'<span class="intent-state {"is-active" if enabled else "is-paused"}">'
            f'{"● " if enabled else "○ "}{tag}</span>'
            '</span><span class="intent-entry-chevron" aria-hidden="true"></span>'
        )
        search_terms = " ".join((title, current, extra, " ".join(phrases)))
        actions = (
            '<div class="intent-actions">'
            '<form method="post" action="./" class="intent-toggle-form">'
            f'<input type="hidden" name="csrf" value="{esc(csrf)}">'
            f'<input type="hidden" name="lang" value="{esc(lang)}">'
            '<input type="hidden" name="tab" value="intents">'
            '<input type="hidden" name="action" value="intent_toggle">'
            f'<input type="hidden" name="intent_id" value="{esc(identifier)}">'
            f'<button type="submit" class="btn intent-subtle-button">{t("Deaktivieren", "Disable") if enabled else t("Aktivieren", "Enable")}</button>'
            '</form>'
            '<form method="post" action="./" class="intent-delete-form">'
            f'<input type="hidden" name="csrf" value="{esc(csrf)}">'
            f'<input type="hidden" name="lang" value="{esc(lang)}">'
            '<input type="hidden" name="tab" value="intents">'
            '<input type="hidden" name="action" value="intent_delete">'
            f'<input type="hidden" name="intent_id" value="{esc(identifier)}">'
            f'<button type="submit" class="btn intent-danger-button">{t("Löschen", "Delete")}</button>'
            '</form></div>'
        )
        return (
            f'<details class="work-card intent-card intent-entry" data-intent-search="{esc(search_terms)}">'
            '<summary>' + summary + '</summary>'
            '<div class="intent-edit-body">' + form + actions + '</div></details>'
        )

    active = sum(1 for row in entries if row.get("enabled", True))
    intro = (
        '<div class="intent-intro">'
        '<div><span class="intent-intro-kicker">TAFA · INTENTS</span>'
        f'<h3>{t("Sprachbefehle verwalten", "Manage voice commands")}</h3>'
        f'<p>{t("Sprache mit Home-Assistant-Sensoren und Helfern verbinden. Berechnungen bleiben in HA.", "Connect voice commands to Home Assistant sensors and helpers. Calculations stay in HA.")}</p>'
        '</div>'
        '<div class="intent-overview-stats">'
        f'<span><strong>{active}</strong> {t("aktiv", "active")}</span>'
        f'<span><strong>{len(entries)}</strong> {t("gesamt", "total")}</span>'
        '</div></div>'
    )
    create = (
        '<details class="intent-create" id="intent-create">'
        '<summary>'
        '<span class="intent-create-symbol" aria-hidden="true">+</span>'
        '<span class="intent-create-description">'
        f'<strong>{t("Neuen Sprachbefehl anlegen", "Create a new voice command")}</strong>'
        f'<small>{t("Sensor auswählen · Frage hinterlegen · Antwort festlegen", "Select sensor · Add question · Set response")}</small>'
        '</span><span class="intent-entry-chevron" aria-hidden="true"></span>'
        '</summary><div class="intent-create-body">' + item_form() + '</div></details>'
    )
    preview_form = (
        '<section class="work-card"><h3>' +
        t("Satzmuster prüfen (nur Vorschau)", "Check a phrase pattern (preview only)") +
        '</h3><p class="subtle">' +
        t("Zeigt bis zu 32 Varianten und meldet Kollisionen mit aktiven Intents und "
          "dem eingebauten TAFA-Leserouter. Führt keine Sprach- oder Schaltaktion aus.",
          "Shows up to 32 variants and conflicts with active intents and "
          "built-in TAFA read-only routing. Never executes voice or device actions.") +
        '</p><form action="./" method="post" class="tafa-intent-form">' +
        '<input type="hidden" name="csrf" value="' + esc(csrf) + '">' +
        '<input type="hidden" name="lang" value="' + esc(lang) + '">' +
        '<input type="hidden" name="tab" value="intents">' +
        '<input type="hidden" name="action" value="intent_preview">' +
        '<label class="intent-field"><span>' +
        t("Satzmuster (A|B), [optional]", "Phrase pattern (A|B), [optional]") +
        '</span><input name="pattern" maxlength="140" autocomplete="off" ' +
        'placeholder="(wie hoch ist|zeige) [mir] die Solarleistung"></label>' +
        '<label class="intent-field"><span>' +
        t("Optional: einzelnen Testsatz prüfen", "Optional: test an exact utterance") +
        '</span><input name="phrase" maxlength="140" autocomplete="off" ' +
        'placeholder="Wie warm ist der Rücklauf?"></label>' +
        '<button type="submit" class="btn btn-primary">' +
        t("Vorschau prüfen", "Inspect preview") +
        '</button></form></section>'
    )

    legacy = (
        '<section class="work-card"><h3>' +
        t("Legacy-Sprachgruppen prüfen", "Audit legacy voice groups") +
        '</h3><p class="subtle">' +
        t("Nur lesende Analyse der HA-Satztrigger. Keine Befehle oder "
          "Automationen werden geändert.", "Read-only HA sentence audit. "
          "No commands or automations are changed.") +
        '</p><form action="./" method="post">' +
        '<input type="hidden" name="csrf" value="' + esc(csrf) + '">' +
        '<input type="hidden" name="lang" value="' + esc(lang) + '">' +
        '<input type="hidden" name="tab" value="intents">' +
        '<button class="btn btn-primary" type="submit" name="action" value="intent_audit">' +
        t("Legacy-Gruppen analysieren", "Analyse legacy groups") +
        '</button></form>'
    )
    if isinstance(audit, dict) and isinstance(audit.get("groups"), list):
        groups = audit["groups"][:80]
        legacy += '<p class="subtle">' + esc(len(groups)) + t(
            " Gruppen gefunden, nur gelesen.", " groups found, read only.") + '</p>'
        for group in groups:
            if not isinstance(group, dict):
                continue
            label = str(group.get("id") or "Unbenannt")
            matching = str(group.get("custom_patterns", 0)) + "/" + str(group.get("patterns", 0))
            builtins = str(group.get("builtin_candidates", 0))
            examples = ", ".join(str(s) for s in group.get("samples", [])[:3])
            hints = ", ".join(str(s) for s in group.get("source_candidates", [])[:12])
            behavior = group.get("behavior_hints")
            behavior = behavior if isinstance(behavior, dict) else {}
            flags = []
            if behavior.get("conditional_reply"):
                flags.append(t("Bedingte Antwort", "Conditional reply"))
            if behavior.get("numeric_comparison"):
                flags.append(t("Zahlenvergleich – Helfer prüfen", "Numeric comparison – check helper"))
            if behavior.get("visual_script"):
                flags.append(t("Infobox über HA-Skript", "Visual output via HA script"))
            legacy += (
                '<details class="work-card"><summary>' + esc(label) +
                ' · ' + esc(matching) + t(" eigene Muster", " custom patterns") +
                '</summary><p class="subtle">' + esc(group.get("automation")) +
                ' · ' + esc(builtins) + t(
                    " mögliche TAFA-Leserouter-Treffer", " possible TAFA read-only matches") +
                '</p><p class="subtle">' + esc(examples) + '</p>' +
                ('<p class="subtle"><strong>' +
                 t("HA-Quellhinweise (keine bestätigte Migration): ",
                   "HA source hints (not a validated migration): ") +
                 '</strong>' + esc(hints) + '</p>' if hints else '') +
                ('<p class="intent-warning">' +
                 t("Verhalten vor Migration vergleichen: ", "Compare behavior before migration: ") +
                 esc(" · ".join(flags)) + '</p>' if flags else '') +
                '</details>'
            )
    legacy += '</section>'
    toolbar = (
        '<div class="intent-toolbar">'
        '<div class="intent-list-heading">'
        f'<h3>{t("Vorhandene Intents", "Existing intents")}</h3>'
        f'<span class="intent-list-count" id="intent-visible-count">{len(entries)} / 40</span>'
        '</div>'
        '<label class="intent-search-label">'
        '<span class="sr-only">' + t("Intents suchen", "Search intents") + '</span>'
        f'<input id="intent-search" type="search" autocomplete="off" '
        f'placeholder="{esc(t("Nach Name oder Sprachbefehl suchen …", "Search names or phrases …"))}" '
        'aria-controls="intent-entry-grid"></label></div>'
    )
    empty = (
        '<p class="intent-no-results" id="intent-no-results" hidden>'
        + t("Keine passenden Intents gefunden.", "No matching intents found.") + '</p>'
    )
    helper = (
        '<div class="intent-helper-note">'
        f'<span>{t("Tipp: Für Berechnungen einfach einen HA-Template-Helfer verwenden.", "Tip: use a Home Assistant template helper for calculations.")}</span>'
        ' <a href="/config/helpers" target="_top" rel="noopener noreferrer">'
        + t("Helfer öffnen", "Open helpers") + '</a></div>'
    )
    return (
        '<div class="intent-shell">' + intro + status + datalist + create +
        preview_form + legacy + toolbar + '<div class="intent-entry-grid" id="intent-entry-grid">'
        + ''.join(item_form(row) for row in entries)
        + '</div>' + empty + helper + '</div>'
    )
