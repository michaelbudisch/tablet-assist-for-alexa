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
