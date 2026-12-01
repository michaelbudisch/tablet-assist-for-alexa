# TAFA: Gezielte Anschlussfragen (0.4.65, Android 1.2.8)

Die native Android-App öffnet nach einer Antwort nur dann erneut das
Mikrofon, wenn Home Assistant im Assist-Event `intent-end` ausdrücklich
`intent_output.continue_conversation=true` liefert.

- **Manuell:** Kein automatischer Smalltalk. Explizite Dialoge wie
  die Internetsuche („Welche Seite soll ich öffnen?“) bleiben möglich.
- **Intelligent (empfohlen):** TAFA wartet nur, wenn der Assistent
  eine konkrete Rückfrage gestellt oder eine Antwort angefordert hat.
  Die Frage des Nutzers allein genügt nicht.
- **Automatisch:** TAFA darf nach jeder Antwort bis zum begrenzten
  Maximum weitere Fragen annehmen.
- **Android-App:** Zusätzlich gilt die lokal eingestellte maximale
  Zahl von Anschlussfragen ohne Rufwort. 0 deaktiviert sie vollständig.
  Die maximale Wartezeit auf den Beginn einer Folgefrage ist separat
  von 2 bis 6 Sekunden einstellbar (Standard 3 Sekunden).
- Nach einem erfolgreichen Abschluss ohne Rückfrage wird sofort zum
  Rufwortmodus zurückgeschaltet. Das End-of-Speech-Fenster der laufenden
  Frage bleibt eine unabhängige Einstellung.
- Das VAD reagiert bei Anschlussfragen zurückhaltender auf Hintergrundgeräusche;
  eine versehentlich aktivierte Anschlussaufnahme ist auf 10 Sekunden begrenzt.

**Wichtig:** Die Kombination aus TAFA-Integration ab 0.4.65 und Android
Device Bridge ab 1.2.8 ist nötig. Bis zum Update des nativen Android-Dienstes
wirkt seine alte, pauschale Anschlussfragen-Logik weiter.

## Android 1.3.3: Intelligente Dialoge sind nicht mehr standardmäßig blockiert

Der TAFA-Gesprächsrouter entscheidet mit `continue_conversation`, ob die gesprochene Antwort eine Rückfrage erfordert. Die Android-App öffnet das Mikrofon nur bei dieser ausdrücklichen Einladung und innerhalb der eingestellten Zahl erlaubter Anschlussfragen. Bisher war der lokale Android-Standardwert 0, sodass selbst bei **Intelligent** bestätigte Rückfragen (z. B. „Was soll ich durchsagen?“) nicht aufgenommen wurden.

Neu: Solange auf diesem Tablet **kein lokaler Wert gespeichert** ist, erlaubt die Device Bridge standardmäßig **3** Anschlussantworten ohne Rufwort. Ein bewusst gespeicherter Wert `0` bleibt deaktiviert. Höhere oder niedrigere Limits können weiterhin am Tablet gewählt werden. Im TAFA Control Center ist die **HA-Grenze** lediglich eine zusätzliche Obergrenze: `-1 = App-Einstellung`, `0 = Aus`, `1 … 100 = Maximalzahl`. Für den Normalfall genügt **Gesprächsverhalten = Intelligent** und die Standardgrenze der App.

Die Änderung setzt die entsprechend neue Device-Bridge-Version auf dem Tablet voraus. Ein Commit allein aktualisiert keine bereits installierte signierte APK.

## Android 1.3.4: Keine Sprache bei Anschlussfragen

Home Assistant kann `continue_conversation=true` zurückgeben und die Device Bridge korrekt wieder öffnen, während ihr strengerer Follow-up-VAD Sprache unterhalb einer absoluten RMS-Schwelle von 0.011 als `native_no_speech` beendet. Android 1.3.4 verwendet eine für leisere Sprache geeignetere Schwelle mit weiter aktivem Rauschfilter, 6 Sekunden Standard-Wartezeit nach der Rückfrage und bis zu 25 Sekunden für den Nachrichtentext. Diese Änderung gilt erst nach Installation einer neu gebauten App; bis dahin können 5–6 Sekunden unter „Wait for follow-up“ und mehr Mikrofonverstärkung helfen.

## Interaktive Automations-Rückfragen (HA 0.5.28, Android 1.3.6)

In der Android-App **Gesprochene Automations-Rückfragen erlauben** aktivieren. Diese lokale Freigabe ist standardmäßig aus und kann nicht über HA geändert werden. Rufwortdienst, deutsches Vosk-Modell, Audio-Dienst und eine eindeutige Raumkopplung müssen aktiv sein. Die Ausgabe folgt der gewählten Bluetooth-/Tablet-Route. Nur nach hörbarer, erfolgreich abgespielter Frage wird kurz lokal Ja/Nein erkannt; keine zusätzlichen Audioaufnahmen oder Transkripte gehen an HA. Stummschalten, Trennen oder Abbruch beenden die Rückfrage.

```yaml
- action: tablet_assist_for_alexa.ask
  data:
    event: spuelstart_tarif
    text: Soll die Spülmaschine zum günstigeren Zeitpunkt starten?
  response_variable: frage
- condition: template
  value_template: "{{ frage.status == 'completed' and frage.answer == 'yes' }}"
# Erst danach die eigenen Gerätebedingungen prüfen und die gewünschte Aktion ausführen.
```

Das optionale Hinweis-Ereignis verwendet dessen freigegebenen Alexa-Empfänger und ermittelt dessen HA-Bereich. Genau ein gekoppeltes Tablet muss passen (bei mehreren ist zusätzlich `room` nötig). Die Frage selbst läuft über das Tablet und seinen Audioausgang, nicht über Alexa-MP3, damit das Ende sicher bekannt ist. Ohne Event muss ein einzelnes Tablet oder ein eindeutiger HA-Bereich mit `room` angegeben werden. Zeitfenster, Stummschaltung und der bestehende Hinweis-Cooldown werden respektiert. Nur ein explizites `yes` mit Status `completed` ist Zustimmung. `no`, `no_reply` oder `unavailable` dürfen keine Aktion auslösen. Alte APKs melden keine Freigabe und werden nicht für Rückfragen verwendet.
