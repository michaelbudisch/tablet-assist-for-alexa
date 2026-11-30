# TAFA – Tablet-Einstellungen für Benutzer

Das bestehende TAFA Control Center unter **Apps → TAFA** bleibt mit
`panel_admin: true` Administratoren vorbehalten. Seine Einstellungen
werden weiterhin nur im Supervisor gespeichert und an die HA-Integration
synchronisiert. **Es wird kein weiteres Seitenmenü und kein zweites
TAFA-Einstellungsdashboard angelegt.**

## Eine Checkbox im vorhandenen Control Center

Unter **Sprachassistent und KI → Tablet-Zugriff für Benutzer**:

- **TAFA-Einstellungen für Benutzer erlauben** (Standard: aus)
- Aktiv: Normale Home-Assistant-Benutzer können ihre *eigenen,
  bereits zugeordneten Tablets* im bestehenden TAFA-Dashboard einstellen.
- Inaktiv: Die Dashboard-Bedienung wird ausgeblendet und die neuen
  Dashboard-spezifischen Schreibaufrufe werden vom HA-Backend verweigert.
- Administratoren können eigene Tablet-Einstellungen weiter öffnen.

Die Option heißt intern `allow_user_tablet_settings` und wird durch
die bestehenden App-Optionen sowie den administrativen
`sync_app_configuration`-WebSocket an die Integration übertragen.

Der geschützte Befehl `tablet_assist_for_alexa/tablet_settings_access`
prüft vor jeder Dashboard-Schreibaktion die Freigabe und die Besitzer-ID
über den vorhandenen TAFA-Gerätecontroller. Änderungen an fremden
Tablets, Raumkopplung, Benutzerverwaltung, Server/GPU und
Integrationsoptionen sind auf diesem Weg nicht möglich.

**Abgrenzung:** Die Checkbox steuert die zusätzliche Bedienung im
TAFA-Dashboard. Sie deaktiviert **nicht** die bisherige native
Android-Device-Bridge-Konfiguration oder die im Hintergrund
verwendeten besitzergebundenen Ambient-Lesezugriffe. So bleiben
bestehende Wakeword-, Mikrofon- und Annäherungsfunktionen unverändert.

## Vorhandene private Installation

Am 30.11.2026 wurde das versehentlich zusätzlich erstellte
Lovelace-Dashboard `/tafa-tablet-einstellungen` wieder entfernt.
Das private Dashboard verwendet im bisherigen TAFA-Bereich eine
eingebettete Tablet-Einstellungs-Karte. Das echte Freigabe-Flag wird
erst mit der Installation von App und Integration aus diesem
Entwicklungsbranch verfügbar. Kein stiller Wechsel des laufenden
App-Backends und keine Berechtigungsausweitung vor der Freigabe.

## Akzeptanztests

1. Admin sieht und speichert die Checkbox im Control Center.
2. Nichtadmin ohne Freigabe sieht keine Tablet-Einstellungen; ein
   WebSocket-Schreibaufruf wird verweigert.
3. Nichtadmin mit Freigabe sieht ausschließlich das eigene Tablet.
4. Zugriff auf fremde Tablet-ID sowie `room` und Adminaktionen wird
   vom HA-Backend zurückgewiesen.
5. Native Device Bridge, Ambient-Lesezugriffe und Audio bleiben bei
   ausgeschalteter Checkbox funktionsfähig.
