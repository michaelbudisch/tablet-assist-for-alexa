# TAFA Tablet-Einstellungen ohne Administratorrechte

Der Supervisor-Ingress **Apps → TAFA** bleibt mit `panel_admin: true`
administratorgeschützt. Dort befinden sich Integrations-, GPU-,
Benutzer-, Gerätezuordnungs- und andere systemweite Einstellungen.

## Neues, sicheres Seitenmenü

Nach Installation der HA-Integration erscheint zusätzlich der native
Home-Assistant-Menüpunkt **TAFA Tablet-Einstellungen** unter
`/tafa-tablet` (für alle angemeldeten HA-Benutzer sichtbar). Bei einem
Tablet-Benutzer zeigt er ausschließlich dessen in TAFA gekoppelte
Geräte. Ohne Kopplung wird ein entsprechender Hinweis gezeigt.

Der Client verwendet nur die bereits existierende, authentifizierte
`POST /api/tablet_assist_for_alexa/wake_devices` API:
- `action=list`: HA gibt ausschließlich die Geräte des Benutzers zurück.
- `action=configure`: Home Assistant prüft serverseitig die identische
  Benutzer-ID des ausgewählten Tablets und validiert die Felder.
- `action=register`, `delete`, Raum-/Benutzerzuordnung und Admin-
  App-Parameter sind **nicht** Teil der Seite.
- Konfigurierbar sind Rufwort/Mikrofonmodus, Audioziel, Anschlussfragen,
  Empfindlichkeit/Pausen und ausgewählte Display-Einstellungen.
- Die Ambient-Sektion verwendet den bestehenden versionierten HA-WebSocket-
  Katalog `ambient_profiles`, ebenfalls nur für Geräte des Besitzers.

**Keine Rechteerweiterung des Supervisors:** Das eingebaute Ingress-
Control-Center darf nicht durch `panel_admin: false` für alle sichtbar
gemacht werden, solange es administrative Aktionen anbietet.

## Private bestehende Installation

Am 30.11.2026 wurde für den privaten HA-Stand 0.5.23 bereits eine
kompatible Lovelace-Seite `/tafa-tablet-einstellungen/start` mit
`/local/tafa/tablet-settings.js` installiert, ohne das laufende Backend
zu ersetzen. Nach dem Produkt-Upgrade kann der provisorische Lovelace-
Menüeintrag auf Wunsch entfernt werden, denn die Integration stellt
dieselbe Seite dann unter `/tafa-tablet` bereit. Kein automatisches
Löschen einer persönlichen Dashboard-Konfiguration.

## Tests

- Benutzer ohne Administratorrechte, mit genau einem zugeordneten Tablet:
  Seite öffnen, Einstellungen lesen/speichern, Tablet aktualisiert sich.
- Benutzer ohne zugeordnete Tablets: klare Meldung ohne Schreibrechte.
- Zwei Tablets unter verschiedenen HA-Benutzern: gegenseitige
  Geräteänderung über die API muss verweigert werden.
- Admin: bisheriges Ingress-Control-Center funktioniert unverändert.
- Ambient-Profil inkl. Kalender/Annäherung für den eigenen Benutzer testen.
- Tablet offline: gespeicherte Einstellungen werden beim Wiederverbinden
  übernommen; Audio-/BT-Funktion erfordert einen realen Test.
