# TAFA – systematischer Reifegrad und Prüfplan

Stand: 29. November 2026. Der Entwicklungsbranch dieses Plans ist
**kein automatisch auf privatem Home Assistant installierter Release**.

## 1. Sprachanfragen diagnostizieren

- Umsetzung: flüchtiger HA-Trace (max. 48 Einträge/15 min) und Admin-Ansicht
  im TAFA Control Center; Schritte für Conversation, STT und Streaming-TTS
- Bewusste Grenze: Für STT/TTS ohne gemeinsame Anfragekennung keine
  vermeintlich exakte Zuordnung; Android VoiceTrace bleibt lokal
- Akzeptanz: Anfrage aus jedem Tablet, ausgelöste HA-Satztrigger, KI-Fallback,
  Infobox-Ereignisse und Fehler nachvollziehbar, ohne Gesprächsarchiv
- Siehe `docs/voice-diagnostics.de.md`

## 2. Updates / Migration / Rollback

- Die HA-Integration, App, Android Bridge und Windows-Worker haben
  **verschiedene** Versionen; nur `VERSION` und Integrationsmanifest
  müssen exakt übereinstimmen
- Vor Veröffentlichungen: Versions-/Source-Kontrolle, Backend- und
  App-Unit-Tests, Android-Build, GPU-Checks, Installations-/Migrationstests,
  Docker-COPY-Synchronität, Frontend-Mirror-Test, Rollback-Prüfung
- GitHub CI zeigt einen Fehlschlag; eine Freigabe darf nur nach grünen Checks
  erfolgen. Branchschutz/Required-Checks zusätzlich im Repository aktivieren;
  ein CI-Workflow allein verbietet den Merge noch nicht
- Ein GitHub-Update ist **kein HA-Core-Update**: Für das private
  System sind getrennte Installations-/Neustartprüfungen nötig

## 3. Ambient und Tablet-Performance

- Versteckte Ambient-Schleifen stoppen; Wiedereintritt setzt Zeitstempel zurück
- Gesampelte lokale Messpunkte in `.hz-ambient-body`: ambient-fps,
  ambient-draw-ms und ambient-slow-frames
- Live-Akzeptanz: Galaxy Tab T590, Kaltstart, Kalenderaufbau,
  aktive Spracherkennung, Info-Karten, Hintergrund/Rückkehr
- Siehe `docs/ambient-performance.de.md`

## 4. Multiroom und Device Bridge

- Bereits vorhanden: dedizierte Nicht-Admin-Raumkonten,
  per-Tablet-ID getrennte Sitzungen und HA-Area-Fanout
- Neue Unit-Regression: zwei Tablet-Sitzungen, getrennte Audiopfade,
  ablaufende Heartbeats und Wiederverbindung
- Noch echte Hardwaretests: Bluetooth-Ausfall, Reconnect,
  Fallback zum Tabletlautsprecher, Wakeword-Falschaktivierung,
  USB/Android-Audiofokus und Wechsel zwischen App und Browser
- Erfolgreiche TCP- und HTTP-Healthchecks bestätigen keine Tonwiedergabe

## 5. Legacy-Intents

- Eigene Sensor-Intents können Satzmuster erweitern und bekannte
  Überschneidungen vor dem Speichern prüfen
- Neuer Tester führt keine HA-Aktion aus; er zeigt Muster, Treffer und
  Konflikte mit anderen Intents und dem eingebauten Leserouter
- Die 12 Legacy-Gruppen **noch nicht löschen**: Für jede Gruppe muss
  ein eigener HA-Helfer/Intent sowie je ein positiver und negativer
  End-to-End-Sprachtest dokumentiert sein
- Siehe `docs/intent-tester.de.md`

## 6. Infoboxen und Designsystem

- Zwei unabhängige Renderer für Dashboard und Ambient bleiben Pflicht
- Gemeinsame Präsentationsmetadaten stehen in
  `infoboxes/template_catalog.json`; sie führen kein JavaScript aus
- Neuer Einstellungseditor: validierte, im HA-Store gespeicherte Infobox-
  Präsentationsprofile (optionaler Titel, Dauer, Standard-Zusatzwerte)
  mit **schematischer** Vorschau beider Modi; keine benutzerdefinierten
  Scripte oder CSS, kein Gerätezugriff bei der Vorschau
- Standard-, Schalt-, Heizungs-, Kamera- und Abfallvorlagen werden von
  unabhängigen Ambient/Dashboard-Renderern angezeigt. Private
  `/config/www/tafa/infoboxes/`-Dateien werden nicht automatisch ersetzt
- Ein selbst gebautes Home-Assistant-Dashboard bleibt optional

## 7. Benachrichtigungen und Datenqualität

- Bereits vorhanden: dynamische Discovery der TAFA-Hinweisarten,
  Empfänger und deren Freigabe; damit keine hardcodierten Echo-Namen
- Neue begrenzte Zustellversuchs-Historie: Status pro über
  `tablet_assist_for_alexa.announce` gesendetem Auftrag, HA-Übergabe und
  Fehlerphase, ohne Text und Audiodatei, nur im RAM (max. 64/24 h).
  Direkte Legacy-Skripte sind noch nicht abgedeckt.
- Explizite, bestätigungspflichtige Testsendung pro Hinweisart eingebaut;
  noch offen sind echte Zustellquittungen der Alexa-Geräte
- Eigene Sensor-Intents unterscheiden nun die Quellzustände `verfügbar`,
  `unavailable/unknown`, `fehlt` und `veraltet` im Control Center.
- Statistikfehler bleiben ausdrücklich **ungeprüft**, solange keine
  Recorder-/Statistikdiagnose sie belegt; PV-Templatewarnungen bleiben
  daher nicht TAFA zugeordnet
- PV-Templatewarnungen vorerst nicht TAFA zuschreiben

## Freigabekriterien

Vor Merge alle zugehörigen Actions-Workflows prüfen. Vor Live-Rollout
Backup, HACS-/Supervisor-Update, HA-Start, Wiedergabe auf jedem Tablet,
Geräteberechtigung, alte Intents und Rückrollpfad separat prüfen.
Echte Hardwaretests lassen sich nicht durch simulierte Unit-Tests ersetzen.
