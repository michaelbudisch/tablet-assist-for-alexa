# TAFA – Ein Control Center, auch für normale Benutzer

**Es gibt nur das bestehende TAFA Control Center (Apps → TAFA).**
`panel_admin: false` macht denselben Ingress-Menüpunkt für angemeldete
normale Home-Assistant-Benutzer sichtbar; eine zweite Seite oder ein
zusätzliches Dashboard wird dafür **nicht** erstellt.

## Freigabe über eine bestehende Checkbox

Im bisherigen **Sprachassistent und KI** unter **Zugriff auf das
TAFA Control Center**:

- **TAFA Control Center für normale Benutzer freigeben**
- Der interne Optionsschlüssel `allow_user_tablet_settings` bleibt
  aus Gründen der Abwärtskompatibilität unverändert. Die bereits
  gespeicherte Einstellung wird beim App-Update übernommen.
- Haken **aus**: Alle Nutzer sehen eventuell den Sidebar-Eintrag,
  aber die App verweigert normalen Benutzern jeden Zugriff. Admins
  bleiben berechtigt.
- Haken **an**: Jeder authentifizierte HA-Benutzer (auch normale
  Tablet-Accounts) kann die vollständige bestehende Oberfläche nutzen,
  insbesondere den Intent- und Sprachbefehlseditor.

**Wichtig:** Das ist eine umfassende **TAFA-Verwaltungsfreigabe**.
Damit lassen sich ebenfalls TAFA-Verbindungen, Geräte, GPU/CPU-
Einstellungen und Installationsaktionen verändern. Die Freigabe
macht den Benutzer nicht zum allgemeinen HA-Administrator, aber
Änderungen in TAFA können HA-Integrationen und Geräte beeinflussen.
Aktiviere sie deshalb nur, wenn du allen normalen HA-Benutzern deines
Hauses diese umfangreichen TAFA-Rechte geben möchtest.

## Sicherheitsprüfung

Home Assistant authentifiziert die Ingress-Session. Der Supervisor
entfernt eingehende `X-Remote-User-Id`-Header und fügt die
vertrauenswürdige Kennung des angemeldeten HA-Benutzers hinzu. TAFA
nimmt diese Kennung **nur** vom Supervisor-Ingress-Peer
`172.30.32.2` entgegen, prüft den aktiven Benutzer und seine
vom Supervisor selbst signierte Gruppe `X-Remote-User-Groups` an TAFA.
Die exakte Gruppe `system-admin` lässt Administratoren zu. Für alle
anderen wird die bestehende Freigabeoption `allow_user_tablet_settings`
aus dem Supervisor geprüft. Es ist keine zusätzliche WebSocket-
Verbindung zu `config/auth/list` erforderlich; die frühere Abhängigkeit
von einem potenziell fehlerhaften `/core/websocket`-Proxy entfällt.
Fehlende Kennungen, unbekannte Peer-Adressen und nicht lesbare
Freigabeoptionen sperren den Zugriff. Jede GET- und POST-Anfrage
wird geprüft; eine versteckte Schaltfläche allein ist **keine**
Zugriffskontrolle.

Die Schleife `127.0.0.1` bleibt nur für interne App-Prozesse
erreichbar. Sie darf nicht nach außen weitergeleitet werden.

## Installation

- TAFA App auf **0.4.93** aktualisieren. Die HA-Integration bleibt
  auf **0.5.24**; ein HA-Core-Neustart ist für diese Änderung nicht
  erforderlich.
- Einmal über ein normales Tablet-Konto das bisherige **Apps → TAFA**
  öffnen und das Control Center samt Intent-Editor testen.
- Mit deaktiviertem Haken prüfen, dass ein Nichtadmin keine
  GET-/POST-Funktion des Control Centers erreicht.
