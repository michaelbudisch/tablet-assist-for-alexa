# Eigene automatische TAFA-Benachrichtigungen erstellen

[English](en/automatic-notices.md) · [Technische Dashboard-Schnittstelle](../dashboard/README.md) · [HA-Automationen](ha-automations.md)

Mit dieser Anleitung kannst du **eigene Home-Assistant-Automationen** an die zentrale TAFA-Hinweisverwaltung anbinden. Neue Hinweise erscheinen automatisch; du musst dafür weder neue Dashboard-Dateien anlegen noch Alexa-Geräte im Code hinterlegen.

## Voraussetzungen

- TAFA-Integration ist installiert und geladen (**ab Version 0.5.17** für die dynamische Erkennung).
- Für Alexa-Durchsagen ist eine passende **Alexa Devices**-Integration mit einer \`notify\`-Entität (\`speak\` oder \`announce\`) nötig. Die TAFA-MP3-Erzeugung und eine erreichbare HTTPS-Audioadresse müssen eingerichtet sein. Das ist **nicht** der Bluetooth-Streaming-Weg der normalen TAFA-Gespräche.
- Du hast Administratorzugriff auf **TAFA Dashboard → Einstellungen → Automatische Hinweise**.
- Die gewünschte Auslösebedingung existiert in deinem Home Assistant.

**Wichtig:** Neue Hinweise werden nie automatisch freigegeben. Neue Alexas erscheinen automatisch in der Auswahl, sind aber zunächst nicht als Empfänger aktiviert.

## 1. Eigene Automation in Home Assistant anlegen

Öffne **Einstellungen → Automatisierungen & Szenen → Automation erstellen → In YAML bearbeiten**. Ersetze den beispielhaften Sensor durch eine tatsächlich bei dir vorhandene Entität.

~~~yaml
alias: "TAFA Hinweis · Gerät fertig"
description: "Ansage, wenn das gewählte Gerät fertig ist."
triggers:
  - trigger: state
    entity_id: binary_sensor.example_appliance_finished
    from: "off"
    to: "on"
conditions: []
actions:
  - action: tablet_assist_for_alexa.announce
    data:
      event: appliance_finished
      text: "Das Gerät ist fertig."
      rooms: []
mode: single
~~~

Speichere die Automation **zunächst deaktiviert**.

Hier ist \`appliance_finished\` der **Ereignisschlüssel**, an dem TAFA deine Automation erkennt. Er muss als fester Text in der Aktion stehen (kein Jinja-Template), mit einem Kleinbuchstaben beginnen und darf danach nur Kleinbuchstaben, Zahlen und Unterstriche enthalten (maximal 48 Zeichen). Du kannst auch beispielsweise \`wasserleck\`, \`briefkasten\` oder \`trockner_fertig\` verwenden.

**Warum \`rooms: []\`?** Die ausgewählten Alexa-Geräte kommen später aus der TAFA-Empfängerverwaltung. Du brauchst keine Gerätenamen im YAML.

## 2. Benachrichtigung in TAFA einrichten

1. Öffne **TAFA Dashboard → Einstellungen → Automatische Hinweise**.
2. Lade die Seite neu oder drücke **Geräte neu einlesen**. Deine neue Automation sollte unter ihrem tatsächlichen Namen mit Ereignisschlüssel erscheinen.
3. Wähle die gewünschten Alexa-Geräte, das erlaubte Zeitfenster und die Priorität.
4. Aktiviere die **Benachrichtigung** und klicke auf **Einstellungen speichern**.
5. Falls der globale Helfer **TAFA Automatische Hinweise** vorhanden ist, schalte ihn ein. Danach kannst du auch deine HA-Automation aktivieren.

Es sind drei verschiedene Freigaben: Die **HA-Automation** bestimmt, ob der Auslöser überhaupt läuft. Die **TAFA-Benachrichtigung** bestimmt, ob das Ereignis eine Ansage auslösen darf. Der **globale Hauptschalter** sperrt gegebenenfalls alle automatischen TAFA-Hinweise.

Ohne ausdrückliche Freigabe und wenigstens einen ausgewählten Empfänger erfolgt keine Ansage. „Bitte nicht stören“, Erreichbarkeit und vorhandene Ruhezeitpläne werden bei jedem Senden geprüft. Priorität „Normal“ bedeutet bei neuen Hinweisarten mindestens 30 Minuten Abstand zwischen Wiederholungen, „Hoch“ mindestens 10 Minuten. Das Zeitfenster richtet sich nach der lokalen Home-Assistant-Uhrzeit; identischer Beginn und Ende erlaubt alle Uhrzeiten.

## 3. Alternative mit dem privaten zentralen TAFA-Skript

Wenn du bereits das eigene HA-Skript \`script.tafa_automatischer_hinweis\` eingerichtet hast, kannst du stattdessen diesen Aktionsblock verwenden:

~~~yaml
actions:
  - action: script.turn_on
    target:
      entity_id: script.tafa_automatischer_hinweis
    data:
      variables:
        ereignis: appliance_finished
        nachricht: "Das Gerät ist fertig."
~~~

TAFA erkennt hier den festen Schlüssel \`ereignis\`. Das Skript muss das Ereignis an den TAFA-Dienst \`tablet_assist_for_alexa.announce\` weiterreichen. **Das Skript gehört nicht automatisch zu einer öffentlichen TAFA-Neuinstallation.** Wenn es nicht existiert, verwende die direkte Aktion aus Schritt 1.

## 4. Prüfen und Fehler suchen

Nach dem Einrichten kannst du den tatsächlichen Auslöser einmal bewusst auslösen. Kontrolliere unter **HA → Automatisierungen → Spuren/Traces**, ob die Automation ausgeführt wurde, und prüfe anschließend die Wiedergabe am ausgewählten Echo. Erstelle keine wiederholende Automation, bevor die Empfänger korrekt gesetzt sind.

Wenn dein neuer Hinweis nicht in TAFA erscheint:

- Die Automation muss in \`automations.yaml\` liegen, wie bei einer üblichen UI-Automation. Automationen in Packages oder anderen YAML-Dateien werden derzeit nicht automatisch indexiert.
- Die Aktion muss \`tablet_assist_for_alexa.announce\` mit festem \`event\` oder das private Skript mit festem \`ereignis\` aufrufen. Auch Aufrufe innerhalb von \`choose\`- oder \`if\`-Verzweigungen werden erkannt.
- **Zwei Automationen mit demselben Ereignisschlüssel teilen sich dieselben Empfänger, das Zeitfenster und die Priorität.** Für getrennte Einstellungen unterschiedliche Schlüssel verwenden.
- Die Alexa muss eine unterstützte, verfügbare \`notify\`-Entität haben und für die Durchsage ausgewählt sein.
- HA-Automation, TAFA-Hinweis und gegebenenfalls globaler Hauptschalter müssen aktiv sein; Ruhezeit und DND müssen die Ansage erlauben.
- Die MP3-Erzeugung und der HTTPS-Zugriff müssen funktionieren.

**Grenze der aktuellen Erkennung:** Dynamische Jinja-Ereignisschlüssel und Automationen außerhalb der UI-verwalteten \`automations.yaml\` werden nicht automatisch angezeigt. Neue Alexa-Geräte werden **gefunden**, aber niemals ungefragt aktiviert.

## 5. Sprachfragen sind etwas anderes als automatische Ansagen

Die neue Hinweisverwaltung ist für **selbstständig ausgelöste Alexa-Ansagen** gedacht. Eine Frage wie „Jarvis, wann wird der Müll abgeholt?“ gehört in eine separate **HA-Konversationsautomation** mit einer Sprachantwort und optional einer TAFA-Infobox – nicht in das automatische Hinweissystem.

Beim Abfallkalender sind daher die Automation für **Sprachabfragen**, das **Datenleseskript** und die Automation für **Müllabholung morgen** bewusst getrennt. Die öffentliche TAFA-Integration installiert oder aktiviert deine privaten Haushaltsautomationen nicht.

Persönliche Gerätekennungen, Tokens und private Sensor-IDs gehören nicht in GitHub-Beispiele.


## Beispiel: Post-Erkennung aus einer Kamera-Automation

Eine Post-/Paketerkennung ist **keine eigene Alexa-Ausgaberoutine**. Die Kamera- oder
Vision-Automation prüft zunächst den Bildinhalt und entscheidet, ob ein
Pakettransport oder eine Ablage ausreichend belegt ist. Erst bei einem
bestätigten Treffer erfolgt die Übergabe an das zentrale Hinweissystem:

~~~yaml
# Aktion innerhalb des bestätigten Treffer-Zweigs einer eigenen
# Kamera-/Vision-Automation – nicht als vollständige Automation verwenden.
- action: tablet_assist_for_alexa.announce
  data:
    event: post
    text: "Es sieht so aus, als wäre eine Lieferung angekommen."
    rooms: []
~~~

Die eigentliche Kameraerkennung und ihre Bedingungen gehören weiter in die
eigene Home-Assistant-Automation. **Nicht allein wegen eines gelben Fahrzeugs
oder einer vagen KI-Vermutung eine Zustellung behaupten.** Für produktive
Erkennung strukturierte Paketmerkmale, textliche Bestätigung, Negationen,
Testereignis-Ausschluss und Dublettenprüfung vor der Aktion berücksichtigen.

Der feste Schlüssel \`post\` macht die Automation in **TAFA Dashboard →
Einstellungen → Automatische Hinweise** sichtbar. Dort werden statt einer
festen Liste von Echo-Geräten die Alexa-Empfänger sowie Zeitfenster,
Aktivierung und Wiederholsperre zentral verwaltet. Der Zeitfilter soll nicht
zusätzlich fest in die Kamera-Automation geschrieben werden, sonst kann die
Dashboard-Einstellung diese Grenzen nicht erweitern.

Für einen manuellen Funktionstest kann ein separates HA-Skript denselben
\`event: post\` verwenden. Es unterliegt dann ebenfalls der Freigabe,
Ruhezeit, DND-Prüfung und Wiederholsperre. Es sollte nicht zusätzlich eine
zweite unabhängig konfigurierte Alexa-Nachricht versenden.

Diese Kamera-Automation ist **nicht Teil einer TAFA-Neuinstallation**. Welche
Ring-/Kamera-Ereignisse und Vision-Merkmale verfügbar sind, hängt von der
eigenen Home-Assistant-Installation ab. Die TAFA-Ausgabe benötigt dafür
keine privaten Kameranamen, Zugangsdaten oder festgelegten Echo-Entitäten.
