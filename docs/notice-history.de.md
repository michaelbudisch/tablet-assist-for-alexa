# TAFA: Zustellversuchs-Historie

Die neue Liste **Letzte Zustellversuche** in den TAFA-Hinweiseinstellungen
zeigt den Status von Aufrufen des Integrationsdienstes
`tablet_assist_for_alexa.announce`. Es werden ausschließlich Zeitpunkt,
Hinweisart (z. B. `post`, `abfall`), HA-Übernahmezustand, Phase,
Empfängerzahl und Gesamtdauer gespeichert.

Die Daten bleiben **nur im Arbeitsspeicher**, höchstens 64 Einträge für
24 Stunden; nach einem HA-Neustart sind sie weg. Gesprochener Inhalt,
Audio, URLs, Benutzerkennungen und Gerätetokens werden nicht gespeichert.

**Wichtig:** `accepted` bedeutet nur, dass Home Assistant den Notify-Aufruf
angenommen hat. Ob ein Echo den Ton **tatsächlich abgespielt hat**, kann der
Dienst damit nicht nachweisen. Auch ältere Skripte, die Alexa/Notify direkt
aufrufen statt `tablet_assist_for_alexa.announce`, werden nicht erfasst.

In die Oberfläche werden nur diese ausdrücklich eingeschränkten Diagnosefelder
über die bereits bestehende HA-Admin-WebSocket-Abfrage
`tablet_assist_for_alexa/automatic_notice_targets` übertragen.

Eine echte Endgeräte-Zustellbestätigung benötigt einen bestätigten Rückkanal
auf dem jeweiligen Gerät. Bis dahin dürfen UI und Dokumentation keine
Zustellgarantie behaupten.

## Manuelle Testansage

Nach dem Speichern einer aktivierten Hinweisart mit gültigen Zielen kann
im Dashboard die Aktion **Testansage senden** gewählt werden. Die UI fordert
vor der hörbaren Ansage eine zusätzliche Bestätigung. Das Testsignal
verwendet genau den vorhandenen TAFA-Announce-Dienst (inklusive Ruhezeit,
DND und Berechtigungen), wird pro Ereignis mindestens 60 Sekunden begrenzt
und erscheint in der Zustellversuchs-Historie als **Test**.

Der Status `accepted_by_ha` bestätigt ausdrücklich **nicht** die tatsächliche
Alexa-Wiedergabe. Testansagen werden nie automatisch beim Laden der Seite
ausgelöst.
