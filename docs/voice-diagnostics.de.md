# TAFA-Sprachdiagnose

Die Diagnose ist eine **administrative, nur lesbare** HA-WebSocket-Abfrage
`tablet_assist_for_alexa/voice_diagnostics`, optional mit `limit` (1–48).
Sie wird im bestehenden Control Center im Bereich Diagnose angezeigt.
Das Control Center kann für normale Benutzer freigegeben sein; die
WebSocket-Diagnose selbst bleibt admin-only.

Die Integration hält höchstens 48 fertige Teilabläufe maximal 15 Minuten
im RAM. Nach Ablauf werden sie entfernt; ein flüchtiger Zähler
`statistics.observed_total` unterscheidet „seit Neustart überhaupt
kein Ereignis“ von „in den letzten 15 Minuten kein Ereignis“. Auch
`uptime_seconds` und das Alter des letzten erfassten Ereignisses werden
nur im laufenden HA-Prozess ermittelt.

## Wirklich beobachtete Ereignisse

- **Rufwort**: Authentifizierte Android Device Bridge meldet native
  Rufwortstatus-Übergänge sowie die vorhandene legacy-/wake-API.
  Akzeptierte Ereignisse, Sperrzeiten, stumme Mikrofone, veraltete
  oder abweichende Rufwörter und Vorrang eines anderen Tablets
  bekommen feste, datensparsame Kennungen.
- **STT**: Backend, beobachtete Laufzeit, Erfolg und CPU-Fallback.
- **Gesprächsrouter**: Klassifikation, HA-Satztrigger, TAFA-Intent/
  Hausdaten, Durchsage, Erinnerung, KI-Agent, Antwort- und
  Infobox-Publikationsschritte. `resolved_by` wird nur aus
  einem tatsächlich erfolgreich zurückgegebenen Teilschritt abgeleitet.
- **Bestätigte Schaltaktion**: Die native Assist-Schaltbrücke
  protokolliert ausschließlich einen von Home Assistant bestätigten
  Zustandswechsel für ein vorher angemeldetes und passend
  zugeordnetes Tablet. Keine Vermutung aus Formulierungen.
- **Streaming TTS**: Backend, Dauer, Fehler und Fallback.

**Wichtig:** Native Home-Assistant-Satztrigger können einen lokalen
Befehl verarbeiten, *bevor* er die TAFA-Konversations-Entity erreicht.
Dann existiert kein Gesprächsroutertrace zu diesem Befehl, obwohl STT,
TTS und eventuell eine Schaltbestätigung erfasst sind. HA liefert nicht
an alle Stufen eine identische Anfragekennung/Tablet-ID. Deshalb
haben STT/TTS/Rufwort/Schaltaktionen `correlated: false`; sie
werden **nicht anhand ähnlicher Zeitstempel zusammengefügt**.
Nur innerhalb eines tatsächlichen Konversationsrouter-Aufrufs werden
die Unterstufen über dieselbe interne ContextVar verknüpft.

Keine Audioaufnahmen, Transkripte, generierten Antworttexte,
freien Fehlermeldungen, Passwörter oder externen URLs. Diagnose ist
keine dauerhafte Recorder-Historie und keine verifizierte
Bluetooth-/Echo-Wiedergabequittung.

### Beispielabfrage (HA-Admin-WebSocket)

```json
{"id":1,"type":"tablet_assist_for_alexa/voice_diagnostics","limit":20}
```

Der WebSocket liefert `items`, `capacity`, `retention_seconds` und
`statistics`. Im Control Center kann **Aktualisieren** benutzt werden.
Zum Testen ein echtes Android-Rufwort und anschließend eine lokale
Lichtschaltung ausführen; im Anschluss die einzelnen Ereignisse
vergleichen. Ein kompletter, korrelierter Ablauf erfordert
explizit über alle Stufen transportierte Anfrage-IDs.

## Veröffentlichung

Die HA-Integration ist im `VERSION`-File und Manifest versioniert,
zusätzlich im TAFA-App-Bundle gespiegelt. Die App hat eine eigene
Version. Bei neuer Backendversion ist ein Home-Assistant-Core-
Neustart nötig; ein App-Neustart allein lädt keine neuen Python-
Module in den laufenden HA-Prozess.
