# TAFA · Infoboxen

Die **privaten Dashboard-Infoboxen** liegen unter `/config/www/tafa/infoboxen/`
und sind bewusst von der HA-Integration, der Spracherkennung und den Schaltaktionen getrennt.
Dieser Ordner enthält die portablen JavaScript-Renderer und ihre Schnittstelle
als **gemeinsame Quellfassung**. Sie werden in der privaten Installation nach
`/config/www/tafa/infoboxen/` übernommen. Private Sensorzuordnungen liegen
nur im Home-Assistant-Skript, nicht im öffentlichen Repository.

## Aufteilung

| Datei in `www/tafa/infoboxen/` | Aufgabe |
| --- | --- |
| `index.js` | Registrierung/Laden der einzelnen Infobox-Typen |
| `schaltauftrag.js` | Animierte Bestätigung eines **tatsächlich** geänderten Licht-/Schalterzustands |
| `heizung-heizoel.js` | Live-Messwerte und **gekennzeichnete** Schätzwerte für Heizung bzw. Heizöl |
| `standard.js` | Standard-, Wissens- und Datenantworten |
| `kamera.js` | Bereits vorhandene Kameraaufnahmen, keine Kameraaktivierung |

Die öffentliche Home-Assistant-Integration stellt den stabilen Dienst
`tablet_assist_for_alexa.infobox_anzeigen` bereit. Der HA-Sprach- und
Automationsbereich nutzt `script.tafa_infobox` als zentrale Ausgabe und
`script.tafa_infobox_heizung_heizoel` als **private, konfigurierbare
Sensorzuordnung**. Die Automation **TAFA · Infobox · Heizung / Heizöl** enthält
die eigenen `conversation`-Sätze (Heizölbestand, Vorlauf, Spreizung,
Ölverbrauch, Heizungsvergleich und Prognose); keine doppelte Auslösung im
Legacy-Satzrouter.

## Schnittstelle für neue Infoboxen

Eine Infobox darf **nur anzeigen**, nicht selbst Geräte steuern. Backendereignis
`tafa_infobox_show` und der berechtigte Gerätekanal übermitteln:

- `title`, `message`, `seconds`, `request_id` und gegebenenfalls `room`/`device_id`
- `template: "switch"` mit `entity_id`, `requested_state`, `previous_state`
- `template: "heating"` mit `topic: "heizung" | "heizoel"` und den erlaubten
  `sources`-Schlüsseln `flow`, `return`, `outside`, `spread`,
  `oil_volume`, `oil_days`, `oil_daily`, `oil_reserve`

Die Heizungs-Datenquellen sind `sensor.*`-Entitäten. Nur für den jeweils
angemeldeten HA-Benutzer **lesbare** Sensoren werden vom serverseitigen
`tafa_notice_ws.py` an dessen Tablet weitergereicht. Die Darstellung
kennzeichnet ausdrücklich unbekannte Werte und Verbrauchs-/Laufzeitprognosen.

## Neue Formulierungen hinzufügen

In **Home Assistant → Einstellungen → Automatisierungen & Szenen**
die Automation `TAFA · Infobox · Heizung / Heizöl` öffnen. Unter
`triggers` die bestehenden Sprachmuster oder weitere Trigger-IDs ergänzen;
die `choose`-Zweige enthalten die Antworten, während das eigene
`script.tafa_infobox_heizung_heizoel` die Anzeige und Sensorzuordnung
zentral übernimmt. Ein neuer Infoboxtyp benötigt eine eigene Renderer-Datei,
eine Zeile in `index.js` und eine typisierte Erweiterung des Backend-Vertrags.

**Wichtig:** Standard- und Kamerakarten behalten ihren bisherigen
Funktionsumfang. Vor einer Migration von Triggern zuerst im Legacy-Router
nach gleichen Satzmustern suchen und die alten Regeln in derselben
Änderungsserie entfernen. Keine parallelen aktiven Satzrouter für dieselben
Befehle anlegen.

Die private Kiosk-Ressource ist aktuell auf Frontend-Build **0.5.20**
ausgerichtet. Das ist eine andere Versionsreihe als die TAFA-App oder
Home-Assistant-Integration.
