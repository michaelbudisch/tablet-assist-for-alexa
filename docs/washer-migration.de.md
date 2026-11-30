# TAFA – Waschmaschinenabfrage sicher migrieren

Stand 30.11.2026: **Vorbereitung, keine automatische Umstellung.** Dieser
Plan beruht auf einer lesenden Prüfung der privaten
`automation.tafa_hausdaten_abfragen`. Diese HA-Automation bleibt während
der Vorbereitung eingeschaltet; der Entwicklungsbranch wurde nicht in
Home Assistant installiert.

## Bisheriges Verhalten

- Sieben HA-Satzmuster für „läuft / wäscht / wie viel Watt / Leistung“
  (Klammer- und optionale Varianten sind zusätzlich möglich)
- Leistung aus `sensor.badezimmer_waschmaschine_leistung` in Watt
- Fehlender Messwert → „Leistung momentan nicht verfügbar“
- Leistung **größer 2 W** → Verbrauch nennen, *nicht behaupten, dass
  tatsächlich ein Waschprogramm läuft*
- Leistung **bis einschließlich 2 W** → Verbrauch nennen, „scheint
  gerade inaktiv zu sein“
- Sprachantwort über `set_conversation_response` sowie gesonderte
  visuelle Antwort über `script.tafa_visual_antwort_anzeigen`

## Ziel ohne Spezialcode

1. In Home Assistant einen nativen **Schwellenwert-Helfer** (`threshold`)
   auf Basis von `sensor.badezimmer_waschmaschine_leistung` mit
   **oberer Schwelle 2 W** und zunächst ohne Hysterese anlegen. Den
   tatsächlich erzeugten `binary_sensor.*` nach dem Anlegen ablesen.
   Eine andere Schwelle darf nur bewusst nach neuem Vergleich gewählt werden.
2. In **TAFA → Sprachbefehle & Intents** einen neuen, zunächst
   **deaktivierten Sensor-Intent** mit dem echten Schwellenwert-
   `binary_sensor.*` als Hauptwert und dem Leistungssensor als Zusatzwert
   anlegen. Die sieben bestehenden Satzmuster übernehmen, nicht durch
   eine engere Auswahl ersetzen. `{wert2}` ist der gemessene Wattwert.
3. **Zustandsregeln** festlegen:
   - `on`: „Die Waschmaschine zieht aktuell {wert2} Watt. Ob gerade
     ein Waschprogramm läuft, lässt sich daraus allein nicht sicher erkennen.“
   - `off`: „Die Waschmaschine zieht aktuell {wert2} Watt. Sie scheint
     gerade inaktiv zu sein.“
   - nicht verfügbar: „Die Leistung der Waschmaschine ist momentan nicht
     verfügbar.“
   Die generische Formatierung von `{wert2}` kann von der bisherigen
   Rundung auf genau eine Dezimalstelle abweichen; das muss im Test
   berücksichtigt werden.
4. Über die **Satzmuster-Vorschau** Kollisionen prüfen. Erst nach
   Installation eines geprüften TAFA-Builds den neuen Intent bewusst
   aktivieren; die alte Automation vorläufig aktiv lassen. Bei
   TAFA-Konversationsanfragen priorisiert die neue Intent-Route passende
   eigene Sensor-Intents vor dem HA-Satzhandler. Andere HA-Pipelines
   können weiterhin die Legacy-Automation verwenden.
5. Positiv prüfen: 0 W, genau 2 W, mehr als 2 W sowie normale
   Fragevarianten. Negativ prüfen: `unknown`, `unavailable`,
   fehlender Helfer, „Schalte die Waschmaschine aus“, historische
   Fragen und unbeteiligte Geräte.
6. **Audio und beide Renderer einzeln** prüfen: Sprache, Dashboard-Box,
   Ambient-Box, Laufzeit, Geräteberechtigung und Ausgabe auf Tablet/Echo.
   Die neue Standard-Sensorbox ersetzt nicht automatisch das bisherige
   HA-Skript-Layout. Unterschiede ausdrücklich dokumentieren.
7. Erst nach bestätigtem Test den **einen** alten
   Waschmaschinen-Triggerzweig gezielt ablösen. Vorher
   Originalkonfiguration und `config_hash` sichern. Nicht die gesamte
   Hausdaten-Automation ausschalten (andere 11 Gruppen hängen daran).

## Rückfallweg

Bei abweichender Antwort oder fehlender Infobox: den **neuen**
Sensor-Intent deaktivieren und die alte Automation unverändert
weiterverwenden. Der Schwellenwert-Helfer kann zunächst verbleiben,
damit keine unnötigen Referenzen verschwinden. Vor dem Löschen des
Helfers alle Verbraucher prüfen.

Es wird **nichts automatisch migriert**, keine Automation deaktiviert,
kein Home Assistant neu gestartet und kein Gerätebefehl ausgeführt.
