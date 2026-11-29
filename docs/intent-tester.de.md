# TAFA-Intent-Tester (Control Center)

Unter **TAFA-App → Sprachbefehle & Intents → Satzmuster prüfen** kann ein
Administrator **ohne Speichern oder Ausführen** ein Satzmuster sowie optional
einen erkannten Testsatz eingeben.

Erlaubte Notation: `(Alternative A|Alternative B)`, `[optionales Wort]`
und `{zeitraum}`. Genau der Validator, der für produktive Intents verwendet
wird, erzeugt die Muster-Varianten (höchstens 1024); die Anzeige begrenzt
die Beispiele. Die Vorschau meldet sowohl exakte Überschneidungen mit
bereits aktiven, eigenen Intents als auch potenzielle Überschneidungen
mit dem eingebauten, schreibgeschützten TAFA-Leserouter.

Bei einem einzelnen Testsatz zeigt sie die zugeordnete eigene Intent-ID
bzw. die Klassifikation des eingebauten Lesemoduls. **Es wird niemals
ein Gerät geschaltet, ein HA-Service aufgerufen oder ein LLM befragt.**

Bei einem unbekannten Satz ist die fehlende Zuordnung ein hilfreiches
Testergebnis. Die Vorschau garantiert **keine Ende-zu-Ende-Routingentscheidung**,
da vorhandene HA-Satztrigger vorher bedient werden können. Diese
Legacy-Wege dürfen erst mit gezielten Sprach- und Hardwaretests abgelöst
werden. Bestehende Intents und Datenquellen werden nicht verändert.
