# TAFA Home-Assistant-App installieren

[English](en/app.md) · [Projektübersicht](../README.de.md) · [Vollständiger Einrichtungsweg](setup-guide.md) · [Control Center – Funktionen und Grenzen](control-center.md) · [Eigene Dashboards/Infoboxen](dashboard-integration.md) · [WebSocket-Sprachschalter](dashboard-voice-control.md)

TAFA stellt ein **Control Center**, eine gemeinsame HA-Integration und optional CPU-Piper/Faster-Whisper bereit. Voraussetzung: **Home Assistant OS ab 2026.11** mit Apps auf `amd64` oder `aarch64`.

## Neuinstallation

1. Home Assistant sichern. **Einstellungen → Apps → App installieren → Repositories** öffnen und `https://github.com/michaelbudisch/tablet-assist-for-alexa` hinzufügen.
2. **TAFA** installieren und starten. Eine neue Installation verwendet `speech_mode=setup`, **nicht** bereits den lokalen Modellmodus. Im Control Center unter **Einstellungen** bewusst **Lokal** (Piper/Whisper in der TAFA-App) oder **Extern** (bestehender kompatibler Sprachserver) wählen. Im Modus `setup` werden keine CPU-Modelle heruntergeladen.
3. Für **Extern** die Piper-HTTP-Adresse im Tab **Verbindungen → CPU-Fallback** eintragen. Bei Wyoming-Whisper die **Wyoming Protocol**-Integration unter HA **Geräte & Dienste** hinzufügen (CPU-Host, Port 10300) und danach in **TAFA → Verbindungen** die CPU-`stt.*`-Entität auswählen. Im Modus **Lokal** werden die Modelle nach Auswahl und Neustart der App geladen.
4. TAFA richtet `custom_components/tablet_assist_for_alexa` ein. **Home Assistant Core einmal neu starten** und unter **Geräte & Dienste** prüfen, ob die TAFA-Integration geladen ist. Bei Bedarf die TAFA-App neu starten. **Keine zweite Marketplace-Kopie** installieren.
5. Unter **Einstellungen → Sprachassistenten** die Pipeline **TAFA Lokal** prüfen: **Tablet Assist Sprachrouter** (STT), **Tablet Assist Gesprächsrouter** (Gespräch), **Tablet Assist Stream** (TTS). Fehlende Komponenten erst in TAFA/HA konfigurieren; vorhandene Pipelines werden nicht überschrieben.
6. Die [signierte TAFA Device Bridge](../android/README.de.md) auf Android installieren, verbinden und native Sprache/Ausgabe testen. Weitere Schritte im [Einrichtungsleitfaden](setup-guide.md).

## Bereiche des Control Centers

| Bereich | Inhalt |
| --- | --- |
| **Übersicht** | Status des Sprachwegs und Hinweise |
| **Verbindungen** | **Schnelleinrichtung per JSON**, GPU-PC-IP/Schnellprüfung, GPU-Whisper-/Qwen-/Ollama-Verbindungen, CPU-Piper/Wyoming und Alexa-MP3/HTTPS |
| **Einstellungen** | Sprachmodus, Routing, Stimme, Gesprächsverhalten und optionale Funktionen |
| **Geräte & Multiroom** | Einmalige Tablet-Zuordnung zu vorhandenen HA-Bereichen; Kamera und Zurücksetzen unter Erweitert |
| **Wartung & Hilfe** | Diagnose, Backend/Modelle und Neustart |
| **Jetzt sprechen** | Separater **Browser-Sprachtest**: Stumm/Rufwort/Immer an, Transkript, Antwort und Zeiten; HTTPS/localhost für Browser-Mikrofon erforderlich |

**Wichtig:** Eine erfolgreiche TCP-/HTTP-Prüfung beweist nur Erreichbarkeit, **keine** erfolgreiche Spracherkennung oder Bluetooth-Ausgabe. Der Browser-Test **Jetzt sprechen** spielt im Browser ab und ist von der nativen Android/Echo-Ausgabe getrennt. Die Android-App bietet ihren eigenen Rufwortdienst, der unabhängig vom offenen HA-Dashboard läuft.

## Funktionen & Datenquellen – ohne JSON

Unter **TAFA Control Center → Funktionen & Datenquellen** erscheinen alle verfügbaren Module. Neue Module stehen nach TAFA-Updates zur Auswahl, ohne bestehende Dashboard-Kacheln oder Automationen zu überschreiben.

1. Funktion öffnen, beispielsweise **Heizöl & Tank**.
2. Home-Assistant-Sensor anhand seines Anzeigenamens auswählen. TAFA prüft den Entitätstyp und die Maßeinheit.
3. **Zuordnungen speichern**: Die Sprachabfrage verwendet den Sensor. Das integrierte Dashboard nutzt dieselbe Datenquelle, sofern keine eigene Zuordnung besteht.
4. **Zum TAFA-Dashboard hinzufügen** aktiviert ein noch nicht angezeigtes Modul – die bestehenden Kacheln bleiben erhalten.
5. Fehlende Integrationen lassen sich später unter **Einstellungen → Geräte & Dienste** installieren. Andere Funktionen bleiben verfügbar.

Optionale **Alexa-/Echo-Durchsageziele** können auf vorhandene Home-Assistant-`notify`-Dienste zeigen. Das ist **keine zweite Tablet- oder Raumzuordnung**. Native Tablets werden einmalig einem **Home-Assistant-Bereich** unter **Geräte & Multiroom** zugewiesen.

Die bisherigen internen Formate sources_json und rooms_json bleiben aus Kompatibilitätsgründen erhalten, sind aber nicht mehr für die normale Einrichtung erforderlich.

**Updates:** TAFA speichert Dashboard-Einstellungen unabhängig vom Programmcode. Bei älteren Konfigurationen werden gültige Einstellungen einzeln übernommen. Vor einem neuen Speichern wird die vorherige Konfiguration gesichert. Das private Lovelace-Dashboard und bestehende Automationen werden nicht verändert.

## Sprachbefehle & Intents – eigene Sensorfragen

Im **TAFA Control Center → Sprachbefehle & Intents** stehen vorhandene Intents
in einer **durchsuchbaren Übersicht**. Über **+ Neuen Sprachbefehl anlegen**
öffnet sich ein geführter Editor mit den Schritten Sprachbefehl,
Datenquelle und Antwort. Bestehende Intents werden durch Aufklappen ihres
Eintrags bearbeitet. Optionen wie Zeiträume und Zustandsregeln sind
standardmäßig eingeklappt. Erstellung und Änderungen erfordern **keine neue
Automation und keinen Home-Assistant-Neustart**.

1. **Neuen Sensor-Intent erstellen:** Bezeichnung wählen, einen vorhandenen
   lesbaren HA-Sensor oder Helfer auswählen und eigene Sprachvarianten eintragen
   (eine pro Zeile, maximal zwölf; die Zuordnung ist unabhängig von
   den festen System-Datenquellen).
2. Die **Sprachantwort** verwendet ausschließlich sichere Textplatzhalter
   wie `{name}`, `{wert}`, `{einheit}`, `{status}`, `{wert2}` und `{zeitraum}`, etwa
   `Im Heizraum sind es {wert} {einheit}.`.
3. **Sensor-Infobox anzeigen** aktivieren, wenn neben der Sprachantwort
   die allgemeine TAFA-Sensor-Infobox mit großem Hauptwert erscheinen soll.
4. **Speichern**: Der neue Eintrag gilt sofort und bleibt über HA- und
   App-Updates erhalten. Bestehende Einträge lassen sich aufklappen,
   ändern, deaktivieren oder nach Rückfrage löschen.

TAFA prüft die exakt konfigurierten Sprachvarianten **vor** den
eingebauten Sensor-Intents und dem LLM-Fallback. Eine eigene Phrase hat
also Vorrang vor einem gleichlautenden System-Intent; doppelte eigene
Phrasen werden blockiert. Die aktuelle Sensorentität wird erst beim
Aufruf gelesen, mit den normalen HA-Leseberechtigungen. Nicht verfügbare
Sensoren werden klar gemeldet; es werden keine Werte erfunden.

**HA-Helfer als Intent-Bausteine (seit 0.4.87):** Die Datenquellen-Auswahl
umfasst neben Sensoren auch lesbare Home-Assistant-Helfer wie
`binary_sensor.*`, `input_number.*`, `input_select.*` und
`input_boolean.*`. Der Link **Helfer in Home Assistant verwalten**
führt zur Helferübersicht. Dort bleiben Berechnungen und Logik im
Template-, Statistik-, Verlaufs- oder Zähler-Helfer; TAFA liest ausschließlich
dessen Endzustand. Bei Bedarf lassen sich bis zu vier **exakte Statusregeln**
(z. B. `on`, `off`, `Boost`, `Standby`) mit eigenen Sprachantworten,
eine Meldung für nicht verfügbare Sensoren und eine maximale
**Messwert-Aktualität** mit Warntext ergänzen. In Antwortvorlagen ist
zusätzlich `{status}` erlaubt. Statusregeln und Datenquellen sind
live editierbar, keine Automationen oder Core-Neustarts nötig.
Sicherheitsprinzip: keine schreibenden HA-Services und insbesondere
**keine Ausführung frei ausgewählter HA-Scripte durch Sensorabfragen**.
Wer Berechnungen in Scripts hat, kann deren Ergebnis vorher in einem
geeigneten HA-Template-Helfer bereitstellen.

**Mehrere Sprachvarianten pro Zeile (ab 0.4.89):** Die Formulierung
`(nenne|zeige) [mir] [die] (Rücklauftemperatur|Rücklauf Temperatur)`
entspricht vielen einfachen deutschen Sätzen. Klammern mit `|` bieten
verpflichtende Alternativen; `[Wort]` beziehungsweise
`[gerade|aktuell]` bedeuten einen optionalen Ausdruck. Auch
`{zeitraum}` lässt sich damit kombinieren. Der Editor zeigt weiterhin
den **einen** gespeicherten Satz mit den Varianten. TAFA normalisiert
die Möglichkeiten, begrenzt das Aufblähen auf 192 Kombinationen pro
Zeile und höchstens 1024 verschiedene Sätze pro Intent, prüft
Kollisionen und lehnt ausführbare Regex, verschachtelte Ausdrücke,
Schaltaufträge und unvollständige Klammern ab. Vorhandene einzelne
Satzvarianten funktionieren unverändert.

**Zeiträume und zwei Messwerte (seit 0.4.86):** Eine Sprachvariante wie
`Wie viel Strom hat die Wärmepumpe {zeitraum} verbraucht?` erkennt
`heute`, `diese Woche`, `diesen Monat` und `dieses Jahr` einschließlich
gängiger Varianten. Unter **Zeiträume & kombinierte Sensoren** werden
für jeden Zeitraum separat ein vorhandener HA-Hauptsensor und optional ein
zweiter Sensor ausgewählt (z. B. kWh und EUR). Die Antwort darf
`{wert}`, `{einheit}`, `{name}`, `{wert2}`, `{einheit2}`,
`{name2}` und `{zeitraum}` enthalten.

**Wichtig:** Zeiträume verwenden **vorhandene, bereits aggregierte
HA-Sensoren**, keine ungeprüfte Hochrechnung aus dem aktuellen Wattwert.
Nicht konfigurierte Zeiträume melden die fehlende Datenquelle, statt
das LLM mit einer Schätzung zu beauftragen. Einträge mit ausschließlich
einem aktuellen Sensor funktionieren unverändert weiter.

Die Konfiguration befindet sich in Home Assistants eigenem
`Store` (`tablet_assist_for_alexa.<config_entry>.sensor_intents`),
nicht in `configuration.yaml`, nicht im Dashboard-JavaScript und nicht
in der TAFA-App-Konfigurationsdatei. Sie wird über den admin-geschützten
WebSocket-Befehl `tablet_assist_for_alexa/sensor_intents` bearbeitet.
Zulässig sind nur Sensorwerte; freie Python-/Jinja-Ausführung,
Geräte-Schaltbefehle, Erinnerungen oder historische Fragen werden
nicht als solche Lese-Intents gespeichert.

## Updates und vorhandene Installationen

TAFA aktualisiert nur die von **dieser App** verwaltete, unveränderte Integration und legt vor dem Austausch eine Sicherung unter `<HA-Konfiguration>/.tafa/rollback` an. Von Marketplace/HACS oder manuell verwaltete Integrationen werden nicht still überschrieben. Nach Backend-Updates HA Core einmal neu starten. Bereits vorhandene Automatisierungen, eigene Dashboards und andere Assist-Pipelines nicht automatisch löschen oder migrieren.

Für einen dedizierten externen CPU-Server gilt [Proxmox](proxmox.md); für optionale GPU-KI [Worker](worker.md); für die reine Integration ohne diese App [Marketplace](marketplace.md). Die [historische Jarvis-Anleitung](home-assistant.md) ist **kein** Neuinstallationsweg.

**Sicherheit:** CPU-/GPU-Dienste nur im vertrauenswürdigen LAN erreichbar machen. Zusätzliche TAFA-API-Tokens für die neuen lokalen Worker-Endpunkte sind nicht erforderlich, die normale Home-Assistant-Anmeldung und Berechtigungen jedoch weiterhin.
