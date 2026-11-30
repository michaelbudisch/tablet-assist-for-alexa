# TAFA-Sprachdiagnose (Entwicklungsstand)

Die Diagnose ist eine **administrative, nur lesbare** HA-WebSocket-Abfrage
`tablet_assist_for_alexa/voice_diagnostics`, optional mit `limit` (1–48).
Nur angemeldete HA-Administratoren können die Daten lesen.

Die Integration führt maximal 48 fertige Teilabläufe im Arbeitsspeicher für
höchstens 15 Minuten. HA speichert weder Ton, erkannte Sätze, generierte Texte,
Passwörter noch externe URLs in diesem Puffer. Ein Neustart leert den Puffer.

### Was lässt sich nachvollziehen?

- Gesprächsrouter: HA-Gerätekennung, ermittelter lokaler Intent (oder
  `unclassified`), HA-Satztrigger, HA-Datenabfrage, LLM, Antwort,
  Infobox-Ereignis, Laufzeiten und Fehler.
- STT: Backend, Gesamtdauer, Erfolg und CPU-Fallback.
- Streaming-TTS: Backend, Gesamtdauer, Erfolg und Fallback.

**Wichtig:** HA reicht nicht für jeden STT-/TTS-Vorgang eine gemeinsame
Anfragekennung oder Tablet-ID durch. Diese Vorgänge erscheinen als
`correlated: false` **separat** und werden bewusst nicht anhand nahe
beieinanderliegender Zeitstempel zu einem Gespräch zusammengefügt. Das
Android-Gerät hat zusätzlich seine eigene lokale VoiceTrace-Diagnose.

### Beispielabfrage

Im autorisierten HA-WebSocket (für Admins) senden:

```json
{"id":1,"type":"tablet_assist_for_alexa/voice_diagnostics","limit":20}
```

Die Diagnose ist für Entwicklung und kurze Fehleranalysen gedacht, nicht als
dauerhafte Sprachaufzeichnung. Weitere Geräte-/Pipeline-Korrelationsmerkmale
müssen explizit und in allen Komponenten gleichartig transportiert werden,
bevor eine lückenlose Ende-zu-Ende-Anzeige möglich ist.

## Versionen / Bündelung

Die Versionsdatei `VERSION` wird mit dem Integrationsmanifest konsistent
gehalten. Die separat veröffentlichte TAFA-App hat eine eigene Version in
`tafa_app/config.yaml`. Vor dem Release muss die App den gesamten neuen
Integrationscode in `tafa_app/bundle/tablet_assist_for_alexa` enthalten
und alle lokalen Imports in `tafa_app/Dockerfile` kopieren.
