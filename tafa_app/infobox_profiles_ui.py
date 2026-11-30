"""TAFA Control Center: persistent, validated Infobox presentation profiles.

Preview uses synthetic text only, never actuates devices or reads cameras.
"""
import html
import json

WS_TYPE = "tablet_assist_for_alexa/infobox_profiles"


def command(token, action, template_id="", settings=None):
    if not token:
        raise RuntimeError("TAFA-Verbindung zu Home Assistant fehlt.")
    from websockets.sync.client import connect
    with connect("ws://supervisor/core/websocket", open_timeout=6, close_timeout=2) as ws:
        if json.loads(ws.recv(timeout=8)).get("type") != "auth_required":
            raise RuntimeError("Home Assistant WebSocket nicht bereit.")
        ws.send(json.dumps({"type": "auth", "access_token": token}))
        if json.loads(ws.recv(timeout=8)).get("type") != "auth_ok":
            raise RuntimeError("Infobox-Verwaltung benötigt HA-Administratorrechte.")
        payload = {"id": 1, "type": WS_TYPE, "action": action}
        if action != "list":
            payload["template_id"] = template_id
        if action == "save":
            payload["settings"] = settings or {}
        ws.send(json.dumps(payload, ensure_ascii=False))
        for _ in range(8):
            reply = json.loads(ws.recv(timeout=10))
            if reply.get("id") != 1:
                continue
            if not reply.get("success"):
                err = reply.get("error") or {}
                if err.get("code") == "invalid_input":
                    raise ValueError(str(err.get("message") or "Ungültige Vorlage.")[:180])
                raise RuntimeError("TAFA-Infobox-Verwaltung ist nicht erreichbar.")
            result = reply.get("result")
            if not isinstance(result, dict):
                raise RuntimeError("Ungültige Antwort des Infobox-Dienstes.")
            return result
    raise RuntimeError("TAFA-Infobox-Verwaltung antwortet nicht.")


def parse_form(fields):
    allowed = {"csrf", "lang", "tab", "action", "template_id",
               "title", "duration_seconds", "show_secondary"}
    if set(fields) - allowed or any(len(v) != 1 for k,v in fields.items()
                                    if k != "show_secondary"):
        raise ValueError("Unbekannte Infobox-Einstellung.")
    ident = fields.get("template_id", [""])[0]
    if not isinstance(ident, str) or not ident or len(ident) > 32:
        raise ValueError("Ungültige Infobox-Vorlage.")
    title = fields.get("title", [""])[0]
    if not isinstance(title, str) or len(title) > 80:
        raise ValueError("Infobox-Titel darf höchstens 80 Zeichen enthalten.")
    settings = {"title": title}
    seconds = fields.get("duration_seconds", [""])[0]
    if seconds:
        if not seconds.isdigit() or not 5 <= int(seconds) <= 180:
            raise ValueError("Anzeigedauer muss zwischen 5 und 180 Sekunden liegen.")
        settings["duration_seconds"] = int(seconds)
    flags = fields.get("show_secondary")
    if flags is not None:
        if flags not in (["0"], ["0","1"]):
            raise ValueError("Ungültige Zusatzwert-Einstellung.")
        settings["show_secondary"] = flags[-1] == "1"
    return ident, settings


def render_panel(token, lang="de", csrf="", preview=None):
    en = lang == "en"
    t = lambda de, english: english if en else de
    esc = lambda v: html.escape(str(v if v is not None else ""), quote=True)
    try:
        payload = command(token, "list")
        catalog = payload.get("templates", [])
        profiles = payload.get("profiles", {})
        if not isinstance(catalog, list) or not isinstance(profiles, dict):
            raise RuntimeError("Ungültiger Vorlagenkatalog.")
    except (RuntimeError, OSError, ValueError, TimeoutError):
        return ('<section class="work-card tafa-ib-editor"><h3>' +
                t("Infobox-Vorlagen", "Infobox templates") +
                '</h3><p role="status" class="subtle">' +
                t("Vorlagenverwaltung erst nach Aktualisierung der TAFA-Integration verfügbar.",
                  "Template settings require an updated TAFA integration.") +
                '</p></section>')
    start = (
        '<section class="work-card tafa-ib-editor" id="tafa-infobox-profiles">'
        '<h3>' + t("Infobox-Vorlagen konfigurieren", "Configure infobox templates") +
        '</h3><p class="subtle">' +
        t("Titel, Anzeigedauer und Zusatzwerte sicher anpassen. Die Stile von "
          "Dashboard und Ambient bleiben getrennt; kein frei ausführbarer Code.",
          "Safely adjust titles, display time and secondary values. Dashboard "
          "and Ambient styles remain independent; no executable code.") +
        '</p><div class="tafa-ib-profiles">'
    )
    blocks = []
    for entry in catalog[:12]:
        if not isinstance(entry, dict):
            continue
        ident = str(entry.get("id") or "")
        label = entry.get("name_en") if en else entry.get("name_de")
        if not ident or not isinstance(label, str):
            continue
        allowed = entry.get("editable_fields", [])
        if not isinstance(allowed, list):
            continue
        values = profiles.get(ident, {})
        if not isinstance(values, dict):
            values = {}
        showing_preview = isinstance(preview, dict) and preview.get("id") == ident
        if showing_preview:
            values = preview.get("settings") or {}
        title = values.get("title", "")
        duration = values.get("duration_seconds", "")
        duration_display = duration if isinstance(duration, int) else ""
        expanded = " open" if showing_preview else ""
        content = (
            '<details class="tafa-ib-profile"' + expanded + '><summary>'
            '<strong>' + esc(label) + '</strong>'
            '<span class="subtle">' + esc(ident) + '</span>'
            '</summary><div class="tafa-ib-editor-body">'
            '<form action="./" method="post" class="tafa-ib-form">'
            '<input type="hidden" name="csrf" value="' + esc(csrf) + '">'
            '<input type="hidden" name="lang" value="' + esc(lang) + '">'
            '<input type="hidden" name="tab" value="features">'
            '<input type="hidden" name="template_id" value="' + esc(ident) + '">'
            '<label>' + t("Überschrift (optional)", "Heading (optional)") +
            '<input type="text" name="title" maxlength="80" autocomplete="off" '
            'placeholder="' + t("Originaltitel verwenden", "Use original title") +
            '" value="' + esc(title) + '"></label>'
            '<label>' + t("Anzeigedauer in Sekunden", "Display duration in seconds") +
            '<input type="number" name="duration_seconds" min="5" max="180" step="1" '
            'placeholder="' + t("Standard beibehalten", "Keep default") +
            '" value="' + esc(duration_display) + '"></label>'
        )
        if "show_secondary" in allowed:
            checked = ' checked' if values.get("show_secondary", True) is not False else ""
            content += (
                '<label class="tafa-ib-check">'
                '<input type="hidden" name="show_secondary" value="0">'
                '<input type="checkbox" name="show_secondary" value="1"' + checked + '>'
                '<span>' + t("Zusätzliche Sensorwerte anzeigen",
                            "Show secondary sensor values") + '</span></label>'
            )
        content += (
            '<div class="tafa-ib-buttons">'
            '<button class="btn btn-primary" type="submit" name="action" value="infobox_save">' +
            t("Speichern", "Save") + '</button>'
            '<button class="btn" type="submit" name="action" value="infobox_preview">' +
            t("Vorschau", "Preview") + '</button>'
            '<button class="btn" type="submit" name="action" value="infobox_reset">' +
            t("Standardwerte", "Reset to defaults") + '</button>'
            '</div></form>'
        )
        if showing_preview:
            sample_title = str(title).strip() or t("Beispiel – " + label, "Example – " + label)
            sample_seconds = str(duration_display) if duration_display else t("Standard", "Default")
            content += (
                '<p class="subtle">' +
                t("Schematische Vorschau ohne echte Geräte-/Kameradaten. "
                  "Das endgültige Aussehen bestimmen die getrennten Renderer.",
                  "Schematic preview with no real device or camera data. "
                  "Independent renderers determine the actual appearance.") +
                '</p><div class="tafa-ib-preview">'
            )
            for mode, mode_name in (("dashboard", "Dashboard"), ("ambient", "Ambient")):
                content += (
                    '<div class="tafa-ib-preview-card tafa-ib-' + mode + '">'
                    '<small>' + mode_name + '</small>'
                    '<strong>' + esc(sample_title) + '</strong>'
                    '<span>' + t("Beispielwert · 21 °C", "Sample value · 21 °C") + '</span>'
                    '<small>' + t("Dauer: ", "Duration: ") + esc(sample_seconds) +
                    t(" Sekunden", " seconds") + '</small>'
                    '</div>'
                )
            content += '</div>'
        content += '</div></details>'
        blocks.append(content)
    return start + "".join(blocks) + '</div></section>'
