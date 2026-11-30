# Ambient-Modus: Performance und Messpunkte

Die Ambient-Sphere auf dem Galaxy Tab T590 wird weiterhin bewusst bei
Android auf ungefähr 32 fps begrenzt; während der Kalender aufgebaut wird
auf ungefähr 25 fps. Das ist ein **Budget**, kein gemessener oder garantierter
Wert. Versteckte Tabs fordern nun keine zusätzlichen Animationsframes an.
Bei Rückkehr in den Tab werden die Frame-Zeitstempel zurückgesetzt.

Auf einem tatsächlich laufenden Ambient-Display können Entwickler in den
Browser-/WebView-Entwicklertools an `.hz-ambient-body` die Attribute
`data-ambient-fps`, `data-ambient-draw-ms` und
`data-ambient-slow-frames` prüfen. Das ist eine Stichprobe über jeweils
60 gezeichnete Frames, keine dauerhaft gespeicherte Telemetrie.
Die Messung erfasst weder Sprachtexte noch private HA-Sensorwerte.

**Vor Freigabe auf dem Tab T590 prüfen:** Kaltstart nach Cache-Leerung,
Kalender-Aufbau, aktive Spracherkennung, Infobox-Einblendung, Wechsel in
andere Browser-Tabs und Rückkehr; jeweils FPS, durchschnittliche
Draw-Dauer, Ruckler und Mikrofonverfügbarkeit dokumentieren.
Browser- und WebView-Verhalten unterscheiden sich: Die Messpunkte
ersetzen keinen Hardwaretest.
