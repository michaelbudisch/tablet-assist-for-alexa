# TAFA Legacy-Migrationsanalyse

Unter **TAFA-App → Sprachbefehle & Intents → Legacy-Gruppen analysieren**
kann der HA-Administrator die **nur lesende** Analyse starten.

Die Integration prüft bestehende Gesprächstrigger in TAFA-Automationen in
`automations.yaml`: Anzahl und Beispiele der Satzmuster, durch eigene aktive
Intents vollständig abgedeckte Varianten und mögliche Erkennungen durch
den eingebauten TAFA-Leserouter.

Zusätzlich liest TAFA rein literale Sensor- und Helfer-Referenzen aus der
passenden `choose`-Verzweigung, beispielsweise `states('sensor.xyz')`.
Die Hinweise werden pro Legacy-Gruppe angezeigt, ohne Antworten,
Kameraaufnahmen, geheime Einstellungen oder Automations-Aktionsdaten
weiterzugeben. Dynamisch aufgebaute Quellen werden nicht als vollständig
erfasst behandelt.

**Wichtig:** Dass eine Frage zu einem eigenen Sensor-Intent passt, beweist
weder funktionale Gleichwertigkeit noch die richtige Berechnung,
Wissensantwort, Infobox oder historische Datengüte. Mehrere Referenzen können
einen HA-Helfer voraussetzen. Bestehende Automationen fangen bestimmte
Satztrigger möglicherweise weiterhin zuerst ab.

Vor dem Entfernen einer Gruppe: geeigneten HA-Helfer oder Quelle wählen,
neuen sicheren Intent aktivieren, positiven und negativen Sprachtest
durchführen, Darstellung auf den Geräten testen, den bisherigen
Automationszustand sichern, erst danach genau diese Gruppe deaktivieren.
Diese Analyse erstellt keine Helfer, führt keine Aktionen aus und ändert
keine Automationen.

## Verhalten der alten Antwort erkennen

Die Gruppenübersicht meldet jetzt zusätzlich **nur strukturelle Hinweise** pro
Trigger-Zweig: bedingte Antworten (Jinja `if/elif/for`), numerische
Vergleiche und die Verwendung des bisherigen visuellen
`script.tafa_visual_antwort_anzeigen`. Die Erkennung ist begrenzt; eine
nicht markierte Gruppe ist **nicht** automatisch migrationsreif.
Die Vorlagen selbst, gesprochenen Texte und Aktionsparameter werden nicht
an das Dashboard zurückgegeben.

**Beispiel Waschmaschine (privates System am 30.11.2026):** Die alte Gruppe
verwendet `sensor.badezimmer_waschmaschine_leistung`, behandelt fehlende
Werte gesondert, unterscheidet bei `> 2 W` zwischen vermutlich inaktiv und
höherem Verbrauch und ruft das visuelle Antwortskript auf. Ein einfacher
Sensor-Intent mit `{wert}` allein wäre daher noch keine gleichwertige
Migration. Siehe [Waschmaschinen-Migrationsplan](washer-migration.de.md).
