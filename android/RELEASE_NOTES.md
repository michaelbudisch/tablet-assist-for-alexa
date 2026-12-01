# TAFA Device Bridge 1.3.7 — Zuverlässigere Automations-Rückfragen

- Reserviert den lokal freigegebenen Sprachdienst vor der Frage; Rufworterkennung und Antwortaufnahme konkurrieren nicht mehr. Das Mikrofon für die Antwort wird erst nach erfolgreicher Wiedergabe geöffnet.
- Kurzer Signalton beim Start des Antwortfensters. Bei Ablauf der lokal begrenzten Aufnahme wird das finale Vosk-Ergebnis noch ausgewertet, ohne das Mikrofon länger offen zu lassen.
- Stummschalten, Abbrechen und Entzug der lokalen Freigabe bleiben wirksam. Die strikte Ja-/Nein-Erkennung sowie rein lokale Audioverarbeitung bleiben unverändert.

# TAFA Device Bridge 1.3.6 — Interaktive Automations-Rückfragen

- Optional per Tablet, nur lokal aktivierbar, standardmäßig aus. Nach einer hörbaren Frage und bestätigtem Wiedergabeende erkennt das aktive Rufwort-Mikrofon kurz Ja oder Nein mit dem bereits vorhandenen Offline-Modell.
- Die Antwort wird an genau den Audioauftrag gebunden. Nur yes/no/no_reply/unavailable werden an HA gesendet. Keine zusätzliche Audioübertragung, kein Transkript, keine Fernaktivierung der lokalen Freigabe.
- Quellcode, Versionscode 39. Ein neuer mit dem bisherigen Zertifikat signierter APK-Build ist erforderlich.

# TAFA Device Bridge 1.3.5 — Home Assistant steuert Tablet-Einstellungen zentral

- Per-Tablet-Parameter für Anschlussfragen, Kamera-Konfiguration, Annäherungserkennung, Bluetooth-Keep-Alive, UI-Sprache und Sprachdiagnose werden über denselben authentifizierten WebSocket empfangen. REST synchronisiert dieselben Felder bei Verbindungsabbruch und Neustart.
- Home Assistant ist bei ausdrücklich eingestelltem Anschlussfragen-Limit maßgebend (einschließlich 0 = Aus); -1 bleibt die Legacy-App-Fallback-Einstellung. Die intelligente Entscheidung, *ob* eine Antwort erforderlich ist, kommt weiterhin aus dem TAFA-Gesprächsrouter.
- Kameraeinstellungen ändern nie Android-Berechtigungen und starten keine Kamera. Die automatische Kameraaktivierung beim Verbinden bleibt aus Datenschutzgründen nur lokal am Gerät einstellbar. Ein Wechsel der Kameraseite greift beim nächsten expliziten Start der Kamera.
- Lokale Änderungen an den unterstützten Einstellungen werden wieder mit HA abgeglichen. Der Tabletname ist zusätzlich im Control Center für Admins und als HA-Textentität verfügbar; er wird ohne Neukopplung synchronisiert. Dialoge, gespeicherte Anmeldedaten, Geräte-IDs und bisherige Kamera-Berechtigungen bleiben erhalten.
- Auch wenn der Rufwortdienst nicht läuft, hält der aktive Audio-Dienst einen eigenen WS-Empfang bereit. Bei fehlender Verbindung synchronisiert er dieselben Werte über REST.
- Der Quellstand 1.3.5 (Code 38) benötigt einen **neuen signierten Android-Build** mit dem vorhandenen Zertifikat; ein CI-Debug-APK ersetzt keine installierte signierte Version.

# TAFA Device Bridge 1.3.4 — Anschlussantwort zuverlässig aufnehmen

- Korrigiert die zu strenge Audio-Pegelschwelle der Folgeaufnahme. Zuvor konnten normale, etwas leisere Antworten als `native_no_speech` enden, bevor Whisper die Sprache erreichte. Der lokale Rauschfilter bleibt aktiv.
- Standard-Wartezeit für einen **neuen** Anschlussaufnahme-Dialog von 3 auf 6 Sekunden erhöht (bereits ausdrücklich gespeicherte Tablet-Einstellungen bleiben unverändert).
- Das Mikrofon beginnt nach beendeter Antwortwiedergabe früher erneut zuzuhören (250 statt 850 ms Verzögerung).
- Gesprochene Nachrichtentexte dürfen jetzt bis zu 25 statt 10 Sekunden dauern. Stille und expliziter Abbruch beenden weiterhin vorzeitig.
- Regressionstests prüfen leise Sprache, Hintergrundgeräusche, Zeitgrenze und das Ende nach Sprechpause.
- Version Code 37, Version 1.3.4; die Git-Änderung ist Quellcode, **kein signiertes APK** für bestehende Installationen. Dafür muss ein signierter Build mit dem bisherigen Zertifikat erstellt werden.

# TAFA Device Bridge 1.3.3 — Gezielte Rückfragen ohne Rufwort

- Wenn ein Tablet noch keinen lokalen Wert für Anschlussfragen gespeichert hat, sind jetzt **bis zu drei ausdrücklich von Home Assistant angeforderte Anschlussantworten** möglich (vorher Standard 0). Das intelligente Gesprächsverhalten steuert weiterhin, *ob* eine Rückfrage nötig ist; gewöhnliche Antworten öffnen das Mikrofon nicht erneut.
- Bewusst ausgewählte **0 Anschlussfragen** bleiben ausgeschaltet. Ein positiver HA-Grenzwert begrenzt die lokale Freigabe zusätzlich, `-1` übernimmt weiterhin die App-Einstellung.
- Die Antwort wird weiterhin mit derselben HA-Konversations-ID gesendet. Stumm, Schweigen und Fehler beenden die Folgeaufnahme.
- Quellcode-Version 1.3.3, Version Code 36. Ein signiertes Update-APK muss separat mit dem bestehenden Zertifikat erstellt und veröffentlicht werden; ein CI-Debug-Build ist kein direkt installierbares Update über eine signierte bestehende Version.

# TAFA Device Bridge 1.3.0

- **Connect** starts the selected microphone mode and the camera when opted in. A missing offline wakeword model downloads once. **Disconnect** keeps the selection for the next connection.
- Changed Android namespace, application ID, source/test Java packages and Android internal actions to `de.tafa.devicebridge`.
- Previous `de.jarvis.audio` installations must be removed and the newly signed APK installed afresh. Existing Android app preferences and credentials do not transfer; pair the tablet again in TAFA.
- Wakeword choices including Jarvis and Hey Jarvis remain unchanged. Version code 33. The APK is signed with the existing certificate.

# TAFA Device Bridge 1.2.11

- Camera snapshots and on-device approach detection now follow physical tablet orientation, including portrait and inverted mounting with Android screen rotation locked.
- Both camera paths use one shared, low-rate orientation listener. Flat/uncertain readings retain the last reliable pose; devices without a usable sensor fall back to display rotation.
- Rotation changes reset motion comparison and approach confirmation. Results from face analysis started before a rotation are discarded.
- German and English setup help explains automatic mounting orientation.
- Existing signing certificate and application ID retained; install over the existing app to keep settings and credentials. No Home Assistant or GPU worker update required.

Validation: JVM rotation tests cover both lenses, all mounting angles, locked display, fallback, flat readings and hysteresis. Android instrumentation exercises physical orientation with display rotation locked, upright JPEG/motion normalization and the bundled face detector. Physical Samsung tablet mounting still needs user verification.

# TAFA Device Bridge 1.2.10

Signed final proximity build, version code 31. Includes local detection from 1.2.9 with correctly labelled exit-delay choices. Install over the existing app.

# TAFA Device Bridge 1.2.9

- Based on current Git 1.2.8, retaining local termination of silent follow-up captures.
- Optional independent per-tablet proximity entity. On-device front-camera face boxes use the existing YUV preview, independent of JPEG delivery and greeting motion.
- Face threshold 15–60%, 800-ms confirmation, 20% hysteresis and 2–10-second exit delay; live face-size feedback for calibration.
- Bundled offline model; no identity recognition. Camera starts explicitly. Wrong lens, errors or stopped capture make the entity unavailable; HA expires reports after eight seconds.
- Android 1.2.9 / version code 30; accompanying HA 0.4.66 adds the authenticated device action and occupancy entity. Python changes require an HA restart.

# TAFA Device Bridge 1.2.8 — Folgefragen nur bei Rückfrage

Der neue Quellstand behält die bisherige Paketkennung `de.jarvis.audio` und
verwendet Version Code **29**. Ein signiertes APK mit dem ursprünglichen
Zertifikat ist erst nach erneutem Build und Signieren verfügbar; bis dahin
bleibt 1.2.7 das installierbare signierte Update.

- Home Assistants `continue_conversation` aus dem Assist-Ereignis
  `intent-end` entscheidet, ob nach der Wiedergabe noch eine Frage erwartet wird.
- Die Tablet-Einstellung für maximale Anschlussfragen bleibt eine zusätzliche
  Grenze, aber löst kein Mikrofonfenster mehr selbst aus.
- Anschlussfrage-Wartezeit jetzt lokal **2–6 s**, Standard **3 s**;
  unabhängig von der Sprechendepause.
- Konservativerer Geräuschfilter bei Anschlussfragen, dazu maximal
  10 Sekunden Gesamtaufnahme bei fälschlich erkannter Aktivität.
- Stumm, Gesprächsende, Zeitüberschreitung und Fehler kehren zur
  eingestellten Rufwort-Erkennung zurück.
- Dazu gehört TAFA-Integration ab **0.4.65** für die intelligenten Antworten.
- Vorherige App-Daten und die vorhandene Installationskennung bleiben erhalten.

# TAFA Device Bridge 1.2.7

Signed update using the original certificate, de.jarvis.audio application ID and version code 28. Install over the existing app.

- Immediate player pickup after accepted native replies, without additional permanent polling. Playback completion also checks waiting jobs immediately.
- Always on now honors the configured end-of-speech pause. Saved preferences are preserved; users can choose 1100–1200 ms per tablet if appropriate.
- The native timeline records player wakeup requests and separates statistics by app build, retaining older history.
- The regular fallback poll, HA job queue and verified output routing remain in place. Actual latency gains require a fresh export from the tablet.

# TAFA Device Bridge 1.2.6

- Native-only timing diagnostics for wakeword, manual, follow-up and Always on requests. Current GitHub 1.2.5 source is the base.
- Monotonic tablet timestamps from capture through Assist events, upload, audio job handoff, first byte/PCM, buffering, verified route and Android playback progress.
- Primary speech-end-to-output latency, per-run timeline, comparable P50/P95 cohorts, bounded local history and metadata-only JSON copy/share.
- No extra HA automation, diagnostic network traffic, audio recording files or transcript exports. Server intervals include transport/scheduling; extra acoustic Echo/Bluetooth latency is not measured.
- 68 JVM tests, Android lint, silent AudioTrack presentation checks and synthetic DE/EN diagnostic/UI checks on phone and tablet emulators. Real tablet/Echo timing must still be collected after installing.
- Signed update: TAFA-Device-Bridge-1.2.6.apk, original certificate, application ID de.jarvis.audio, version code 27. Install over the existing app.

# TAFA Device Bridge 1.2.5 — Immediate voice phases (source release)

**Build status:** New Android source version, version code **26**, unchanged app ID `de.jarvis.audio`. No signed 1.2.5 APK has been published yet. Updating the existing signed 1.2.4 installation requires the original release signing key; 1.2.4 remains the latest signed public download.

- Native wake detection and Assist pipeline transitions now push phase telemetry to the authenticated Home Assistant device API immediately instead of waiting for the 12-second reconciliation.
- Dedicated non-blocking worker coalesces obsolete phases under slow network conditions, without blocking audio recording or native UI.
- Periodic status sync remains as a fallback but shares the same ordered queue, preventing stale heartbeat writes from overwriting newer phases.
- Versioned source and unit tests cover coalescing, late transitions, exceptions, and close behavior. Build a release and sign with the original key before installing over 1.2.4; physical tablet latency must still be verified.

# TAFA Device Bridge 1.2.4

**Signed build:** TAFA-Device-Bridge-1.2.4.apk uses the existing signing certificate, application ID de.jarvis.audio and version code 25. Install over the current app. Validation: 49 JVM tests, Android lint without errors, DE/EN UI smoke tests on phone and tablet emulators, and 25 Python contract/documentation checks. Physical Bluetooth/tablet audio testing remains outstanding.

- Automatic audio output prefers a connected Bluetooth media device, otherwise uses the internal tablet speaker. Strict Bluetooth-only and tablet-only modes remain available.
- Both the streaming PCM path and buffered file playback verify the selected output before making speech audible. If routing changes during playback, that response stops; the next one chooses the current output.
- Compact collapsible settings, explicit Connect/Disconnect and start/stop actions. Per-device audio mode can be changed in the updated TAFA Control Center.
- Same package ID, version code 25 and original update-signing certificate. Physical audio tests are still required.

# TAFA Device Bridge 1.2.3

**Signed build:** TAFA-Device-Bridge-1.2.3.apk uses the existing signing certificate, application ID de.jarvis.audio and version code 24. Install over the current app. Validation: 46 JVM tests passed, Android lint without errors, UI-test compilation and three documentation checks. Physical tablet/Echo testing remains outstanding.

- **WebSocket diagnostics:** The app acknowledges each HA control revision after applying settings, allowing the Control Center to show measured HA-to-device-to-HA round-trip time.
- **Channel telemetry:** Reports WebSocket, authenticated 500-ms polling fallback, or inactive voice service. A working push socket does not send continuous 500-ms HTTP requests.
- **Follow-up diagnostics:** Reports the tablet's local follow-up ceiling so HA can show the effective restrictions. Unlimited follow-ups remain explicit opt-in in Android.
- **Upgrade:** Package `de.jarvis.audio`, version code 24. In-place upgrades require the same original release-signing certificate; a CI debug APK cannot overwrite it.
- Signed release; live end-to-end latency requires an installed Android 1.2.3 device.

# TAFA Device Bridge 1.2.2

**Signed build:** TAFA-Device-Bridge-1.2.2.apk uses the existing signing certificate, application ID de.jarvis.audio and version code 23. Install over the current app. Validation: 46 JVM tests passed, Android lint without errors, UI-test compilation and three documentation checks. Physical tablet/Echo testing remains outstanding.

- **Instant HA control:** An authenticated, per-enrolled-device Home Assistant WebSocket pushes microphone and conversation settings directly to the tablet.
- **500-ms fallback:** Fast REST reconciliation runs only while the push channel is unavailable; a connected tablet avoids constant HTTP requests.
- **Extended conversations:** Choose 1–100 or opt-in unlimited wakeword-free follow-ups. Silence, errors and mute end the session. HA may restrict each tablet's local ceiling.
- **Wake/continuous switching:** The local wakeword model loads on demand if switching out of Always on.
- **In-place upgrades:** Same Android package `de.jarvis.audio`, version code 23. Use the existing signing certificate to replace an installed release; do not install a separate debug app.
- Signed release; device latency must be tested in the field.

# TAFA Device Bridge 1.2.1

**Signed build:** TAFA-Device-Bridge-1.2.1.apk uses the existing signing certificate, application ID de.jarvis.audio and version code 22. Install over the existing app. Validation: 48 JVM tests passed, Android lint without errors and UI-test compilation. Physical tablet/Echo testing remains outstanding.

- Adds an opt-in native **Always on** speech-activity mode (no wakeword). Local microphone activity starts the existing HA Assist WebSocket, GPU Whisper, Qwen/Piper and Bluetooth output.
- Choose **Muted**, **Wake word** or **Always on** from the app or TAFA Control Center; Home Assistant stores the mode per tablet.
- No background recording files or stored transcripts. A single detected utterance is buffered only in volatile RAM until its end, then sent to Assist in full over the existing authenticated WebSocket. The monitor is stopped for GPU recognition and Bluetooth playback.
- This mode can react to background speech and increases microphone activity. Use Wake word in noisy rooms. Requires TAFA integration 0.4.26 or newer.
- Device Bridge update requires an APK signed with the same signing key as the currently installed app. CI debug builds are not in-place replacements for an existing release-signed APK.

# TAFA Device Bridge 1.2.0

- Status now offers Connect, Speak now, Start wakeword, Start camera and End conversation directly at the top, with a responsive button layout.
- Every question requires a fresh wakeword by default, including upgrades. Optionally choose 1–10 additional questions under Settings → Native Assist.
- The local limit is a hard ceiling. Home Assistant may reduce it, but unlimited server-side follow-ups cannot override it.
- Changing the local limit, ending the conversation or muting cancels queued follow-up recordings. The limit is checked again before opening the microphone.
- Speak now can start native Assist directly after the model, connection, permission and HA mute checks. No dashboard is required.
- Updated German and English setup guidance.

Example: a limit of 1 allows the original question plus one follow-up. Silence, an error or the exhausted limit returns to local wakeword detection. Background sounds can still be mistaken for speech during an explicitly enabled follow-up; use the wakeword-only default in noisy rooms. End conversation leaves local wakeword detection running. To release the microphone, stop or mute the wakeword service.

**Signed update:** TAFA-Device-Bridge-1.2.0.apk uses the existing certificate and application ID de.jarvis.audio, version code 21. Install over the current app to retain credentials, preferences and device identity.

Validation: 45 JVM tests; Android lint without errors; German/English UI smoke tests on phone and tablet emulator layouts. Real Echo/tablet audio and camera testing remains outstanding.
