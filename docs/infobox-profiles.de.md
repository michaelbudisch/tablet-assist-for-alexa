# TAFA Infobox-Vorlageneditor

Ab TAFA-App **0.4.91** und HA-Integration **0.5.24** kann ein
Home-Assistant-Administrator im **TAFA Control Center → Funktionen &
Datenquellen → Infobox-Vorlagen konfigurieren** die Präsentation verwalten.

Die Profile werden über ein ausschließlich administratives
`tablet_assist_for_alexa/infobox_profiles`-WebSocket-Verfahren in einem
eigenen HA-Store dauerhaft gespeichert. Der App-Server hält den
Home-Assistant-Token ausschließlich serverseitig.

Pro Vorlagentyp gibt es optionale Einstellungen:

| Vorlage | Titel | Anzeigedauer | Zusatzwerte |
| --- | --- | --- | --- |
| Standard / Sensorwerte | Ja | 5–180 s | Ja |
| Schaltauftrag | Ja | 5–180 s | Nein |
| Heizung / Heizöl | Ja | 5–180 s | Nein |
| Kamera | Ja | 5–180 s | Nein |
| Abfallkalender | Ja | 5–180 s | Nein |

Ein leerer Titel oder eine leere Dauer bedeutet: bisherigen Originalwert
beibehalten. **Standardwerte** entfernt das Profil. Die Vorschau verwendet
ausschließlich synthetische Werte. Sie zeigt zwei unterschiedliche stilisierte
Vorschaubereiche, rendert aber **nicht** die exakten JavaScript-Infoboxen.
Es werden keine Geräte geschaltet, Kameras aktiviert oder Nachrichten gesendet.

## Ausgabe und Kompatibilität

Die Settings werden erst bei der geprüften Auslieferung eines TAFA-
Infobox-Ereignisses oder einer visuellen Antwort in Metadaten umgesetzt;
sensorische Datenzugriffsrechte werden dadurch nicht erweitert.
`profile_title` kennzeichnet ausschließlich einen ausdrücklich
eingestellten Titel. Damit bleiben Schalternamen, Kamerakennungen und
bisherige Standardüberschriften ohne Konfiguration erhalten.

Die portablem Infobox-Renderer unter `infoboxes/dashboard/` und
`infoboxes/ambient/` bleiben unabhängig und müssen auf einer privaten
HA-Installation unter `/config/www/tafa/infoboxes/` separat aktualisiert
werden. Das TAFA-App-Update überschreibt sie absichtlich nicht.

Die Backend-Erweiterung ist kein eigenständiges Update der Android-App.
Für den ersten Einsatz muss die App-/Integrationsversion synchronisiert
und HA einmal neu gestartet werden. Spätere Profileinstellungen
greifen ohne Core-Neustart bei nachfolgenden Infobox-Ereignissen.
