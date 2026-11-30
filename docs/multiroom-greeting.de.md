# TAFA – KI-Morgenbegrüßung pro Tablet (Integration 0.5.27)

## Bedienung ohne neuen Menüpunkt

**TAFA Control Center → Geräte & Multiroom → KI-Morgenbegrüßung pro Tablet.**

Jedes registrierte Tablet besitzt eigene Einstellungen:
- Begrüßung an/aus (standardmäßig **aus**)
- Start-/Endzeit; Fenster über Mitternacht werden unterstützt
- Maximal 1–3 Begrüßungen pro Tag **und Tablet**
- Familiennamen über die vorhandenen Home-Assistant-Helfer `input_text.tafa_name_mann`,
  `input_text.tafa_name_frau` und `input_text.tafa_name_kind`
- Wetterhinweis ein/aus
- Erkennungsstatus, Kamerastatus und manuelle KI-/Audioprüfung

Im Control Center entstehen **keine neuen Menüreiter**. Die Hauptnavigation darf
bei geringer Breite umbrechen. Der persönliche Tageszähler hängt an der stabilen
TAFA-Geräte-ID, **nicht** am HA-Bereich oder alten `*_buro_*`-Entitäts-IDs.

## Technische Funktionsweise

1. Jedes Tablet ist in **Geräte & Multiroom** mit eigenem HA-Konto einem
   internen Audio-/Kamera-Route zugewiesen. Auch bei zwei Tablets im selben
   HA-Bereich sind die internen Routen getrennt.
2. Die Kamera muss vom Nutzer im Tablet bewusst gestartet und in TAFA für die
   Raumroute freigegeben sein. Die Begrüßungsfunktion aktiviert keine Kamera
   und erteilt keine Android-Kameraberechtigung.
3. Nur bei frischem Kamerabild mit gemeldeter Bewegung, passenden
   Tablet-Einstellungen, offenem Zeitfenster und freiem Tageslimit startet
   ein begrenzter Vision-Check über den vorhandenen `qwen3-vl:4b-instruct`-Worker.
   Ein per-Tablet-Throttle schont die GPU.
4. Eine eindeutige Erkennung von genau einer Person kann anhand einer
   **unsicheren Kategorie** (Mann/Frau/Kind) einen gespeicherten
   Begrüßungsnamen wählen. Das ist **keine Erkennung bestimmter Personen**.
   Bei unklarer Zuordnung ist die Begrüßung neutral.
5. Die Ausgabe geht ausschließlich an den eigenen `room_audio`-Kanal
   des Tablets. Dessen Einstellungen entscheiden, ob über Bluetooth oder
   Tablet-Lautsprecher ausgegeben wird.
6. Erst wenn der Raum-Audiotransport den Auftrag annimmt, wird der
   jeweilige Tageszähler persistent erhöht. Dies ist keine Garantie für
   tatsächlich hörbaren Schall am Endgerät.
7. Keine Bilder, Fotoaufnahmen, Gesichtsdaten, Modellantworten oder gesprochenen
   Texte werden für die Begrüßungsverwaltung dauerhaft gespeichert.

Die Testtaste darf die Uhrzeit- und Tageslimits **nur für den ausgelösten Test**
übergehen; sie verändert den Tageszähler nicht. Bei fehlendem Kamerabild,
unklarer Erkennung oder nicht bereitem Audio wird keine Begrüßung gesendet.

## Umstieg von der getesteten alten Wohnzimmer-Automation

Die vorhandene Automation
`automation.tafa_buro_personalisierte_begrussung_multiroom` wird **nicht**
automatisch verändert oder gelöscht. Die alte Entitäts-ID heißt zwar Büro,
nutzt aber die vorhandene Wohnzimmer-Kamera und die Wohnzimmer-Audio-Route.

Nach Installation von HA-Integration 0.5.27 und TAFA-App 0.4.96:

1. In **Geräte & Multiroom** die neue Karte des Wohnzimmer-Tablets prüfen.
2. Kamera läuft und `Kamera: Online` anzeigen lassen.
3. **Zunächst die bisherige Automation ausschalten**, bevor die neue
   Begrüßung aktiviert wird; ansonsten könnten zwei Begrüßungen entstehen.
4. Neue Instanz **aktivieren** (06:00–10:00, eine pro Tag, Namen + Wetter an).
5. Mit **Kamera & Begrüßung testen** die tatsächliche Vision-Kette testen.
   Der Test sollte die Tagesbegrenzung nicht verändern.
6. Die beiden schon zuvor deaktivierten Vorgänger können ausgeschaltet bleiben.
   Löschen ist nicht notwendig.

Für ein zweites Tablet im Büro zuerst unter **Geräte & Multiroom** koppeln und
die Kamera ausdrücklich freigeben. Anschließend die separate Begrüßung des
Büro-Tablets aktivieren. Zusätzliche HA-Automationen sind nicht erforderlich.

## KI-/MCP-Verwaltung

Der vorhandene authentifizierte Admin-WebSocket
`tablet_assist_for_alexa/device_admin` unterstützt
`action=greeting_configure` mit `device_id` und
einem vollständigen, streng validierten `settings`-Objekt sowie
`action=greeting_test` für den einmaligen Test. `action=list`
liefert pro Tablet unter `greetings` die konfigurierte Funktion und
nicht-sensitive Zustände. Nur autorisierte HA-Administratoren dürfen
diese Aktionen ausführen. Die App ruft sie mit ihrer bestehenden
Supervisor-Berechtigung auf; kein Token geht an das Android-Tablet.
