## 0.4.100

- HA-Integration 0.5.31: Uhrzeiten mit folgendem Satzpunkt behalten das Wort Uhr nur einmal. Regressionstests für Satzzeichen ergänzt.

## 0.4.99

- HA-Integration 0.5.30: Zentrale deutsche Sprachnormalisierung für Uhrzeiten, Ganzzahlen und Kommazahlen vor der TTS-Ausgabe (Streaming und Audiodatei). Dashboard-Werte und technische Kennungen bleiben unverändert. Kein neuer GPU-Worker erforderlich.

## 0.4.98

- HA-Integration 0.5.29: Kürzere gesprochene Automations-Rückfragen. Statt der wiederholten Tablet-Erklärung genügt die Aufforderung „Ja oder Nein?“. Lokale Freigabe, hörbare Frage, Aufnahmeindikator und zeitlich begrenztes Antwortfenster bleiben unverändert.

## 0.4.97

- HA-Integration 0.5.28: Neue Aktion `tablet_assist_for_alexa.ask` für interaktive Ja-/Nein-Rückfragen mit Antwortvariable, optionaler Zuordnung über vorhandene Hinweis-Ereignisse und genau einem passenden Tablet. Bestehende Alexa-MP3-Durchsagen bleiben unverändert.
- Android 1.3.6 (Quellcode): lokale, standardmäßig deaktivierte Freigabe; erst nach bestätigter Wiedergabe kurze lokale Vosk-Erkennung, keine zusätzlichen Audio- oder Transkriptübertragungen. Stummschaltung, Zeitlimit und Abbruch bleiben wirksam. Installation eines kompatibel signierten Builds erforderlich.

## 0.4.96

- **HA-Integration 0.5.27:** Multiroom-Morgenbegrüßung wird als eigener aufklappbarer Abschnitt in der bestehenden Control-Center-Seite **„Geräte & Multiroom“** verwaltet. **Kein neuer Navigationspunkt.** Die Navigation kann auf schmalen Displays umbrechen statt horizontal zu scrollen.
- Pro registriertem Tablet: separate Aktivierung, Uhrzeitfenster, bis zu drei Begrüßungen täglich, Wetterhinweis, Nutzung gemeinsamer HA-Familiennamen, unabhängiger Tagesmarker, Kamera-/Audio-Status und freiwilliger Live-Test. Der Tagesmarker wird nur bei vom Audio-Transport akzeptierter Ausgabe erhöht.
- Die bereits freigegebene Tablet-Kamera liefert das Bild über den bestehenden GPU-Vision-Worker; keine Bilder, Gesichter, Erkennungsmerkmale oder Audioinhalte werden im Begrüßungsstatus gespeichert. Namen sind nur grobe Kategorienzuordnungen und keine Gesichtsidentität.
- Die Begrüßung nutzt die vorhandene **raum- und tabletgebundene Audioausgabe**, samt lokal gewähltem Bluetooth-/Tablet-Ziel. Mehrere Tablets dürfen zum gleichen Home-Assistant-Bereich gehören, ihre Einstellungen bleiben an eindeutige Geräte-IDs gebunden. Der Sprachassistent und die Android Device Bridge benötigen dafür kein Update.
- **Sicherer Übergang:** Neue Begrüßungen bleiben für jedes Tablet zunächst ausgeschaltet. Die vorhandene aktive Wohnzimmer-Automation bleibt während der Installation unverändert. Sie muss erst nach dem Aktivieren und Prüfen der neuen Wohnzimmer-Instanz abgeschaltet werden, damit keine doppelten Begrüßungen stattfinden.
- Tests prüfen insbesondere Zeitfenster, getrennte Tageszähler, strenge Eingaben, Bild-Kategorie-Limit und die Einbettung in die bestehende Oberfläche.

## 0.4.95

- HA-Integration 0.5.26 / Device Bridge 1.3.5 (Quellcode): Zentrale Tablet-Einstellungen im bestehenden Control Center erweitert. Pro Gerät werden intelligente Anschlussfragen (Anzahl und Antwortfenster), Audio/Bluetooth-Keep-Alive, Kameraintervall, Bewegung und Annäherung, Schwellwert/Nachlauf, Kameraseite, Anzeige, App-Sprache und Sprachdiagnose verwaltet.
- Alle neuen Einstellungen sind als native Home-Assistant-Zahl-, Schalter- oder Auswahlentitäten verfügbar; der Tabletname ist zusätzlich über eine Textentität sowie im bestehenden Admin-Control-Center veränderbar.
- Das authentifizierte, gerätegebundene WebSocket-Abonnement synchronisiert die Einstellungen live mit Android; bei Verbindungsverlust wird per REST nachgeglichen. Auch ein Tablet mit laufendem Audio-Dienst und deaktiviertem Rufwortdienst kann Einstellungen empfangen.
- Bewusst gesetzte Anschlussfragenlimits in HA sind ab Device Bridge 1.3.5 maßgeblich; -1 behält den lokalen Altmodus bei.
- Android-Systemberechtigungen, Tokens und der Start bzw. automatische Start einer Kamera bleiben aus Sicherheitsgründen lokal. Kamera-Einstellungen starten keine Kamera. Die Android-Version benötigt einen separat signierten APK-Build; das Git-Update ersetzt keine installierte Device Bridge.

## 0.4.94

- HA-Integration **0.5.25**: Die bestehende Sprachdiagnose erfasst jetzt auch native Rufworterkennungen der Android Device Bridge (akzeptiert, abgelehnt, Sperrzeit, anderer Raum gewann), sowie **tatsächlich bestätigte Schaltaktionen** aus dem vorhandenen HA-Zustandswechsel-Bridge. Keine Geräteaktion wird allein aus gesprochenem Text als erfolgreich markiert.
- Gesprächsrouter-Diagnose zeigt an, welche beobachtete Route die Antwort lieferte (HA-Satztrigger, TAFA lokale Daten/Intent, Erinnerung, Durchsage oder KI); keine zeitbasierte Verknüpfung unzusammenhängender STT-, TTS-, Rufwort- und Zustandsereignisse.
- **Leerlauf-Anzeige korrigiert:** Wegen des 15-Minuten-Datenschutzlimits abgelaufene Einträge werden nicht mehr mit „seit Neustart keine Sprachereignisse“ verwechselt. Ein flüchtiger Zähler zeigt die Gesamtzahl seit dem Backendstart. Kontrollzentrum bietet einen manuellen Aktualisieren-Link und klare Bezeichnungen für Stufen, Laufzeiten und Ablehnungsgründe.
- Weiterhin keine Aufnahmen, Transkripte, gesprochene Antworten, externen URLs oder dynamischen Fehlertexte im Diagnosespeicher. Maximal 48 Ereignisse für höchstens 15 Minuten, Zähler nur im RAM. Native HA-Satzbefehle können den TAFA-Gesprächsrouter umgehen: bestätigte Schaltaktionen erscheinen daher als **eigenständige** Ereignisse, nicht als gefälschte komplette Gesprächstraces.
- Bestehendes Dashboard, Ambient-Modus und App-Einstellungen bleiben unverändert. Nach App-Installation HA-Integration aktualisieren und Home Assistant Core einmal neu starten; das Dashboard-JS hat aktualisierte Cacheversionen für die neue Integration.

## 0.4.93

- **Robustere TAFA-Loginfreigabe:** Administratoren und über die bestehende Checkbox berechtigte HA-Benutzer werden direkt anhand der vom Supervisor für die aktive Ingress-Session bestätigten `X-Remote-User-Id` und `X-Remote-User-Groups` geprüft. Es gibt keine zusätzliche `config/auth/list`-WebSocket-Abfrage für jeden Seiten-, Audio- und Dateizugriff mehr; damit entfällt die bisher beobachtete Fehlerquelle `HTTP 502`.
- Nur Anfragen über den festen Supervisor-Ingress-Peer `172.30.32.2` dürfen diese Kennungen verwenden; direkte externe Verbindungen und fehlende Identität werden verweigert. Der Administratorstatus wird nur durch die exakte Gruppe `system-admin` festgestellt, nicht durch einen Textteil.
- Bei normalem Benutzer prüft TAFA weiterhin die gespeicherte Checkbox gegen den Supervisor-Optionsspeicher; Fehler beim Lesen verweigern den Zugriff sicher. Die Freigabe muss nicht nach einem App-Neustart erneut gesetzt werden.
- **Keine neuen Menüs, kein Dashboard-Umbau.** Gleicher TAFA-Control-Center-Einstieg und der vorhandene Intent-Editor. HA-Integration bleibt **0.5.24**.
- Regressionstests prüfen die vertrauenswürdige Peer-/Header-Kombination, Administratorzugriff, deaktivierte Freigabe und Abwehr ungültiger/gefälschter Anfragen. App neu starten bzw. aktualisieren, ein HA-Core-Neustart ist für diesen App-Fix nicht erforderlich.

## 0.4.92

- **Gleicher TAFA-Menüpunkt für normale Home-Assistant-Benutzer:** Das vorhandene Control Center ist über Supervisor Ingress sichtbar (`panel_admin: false`). Es entsteht kein zweites Dashboard oder Seitenmenü.
- Die bereits bestehende Checkbox `allow_user_tablet_settings` wurde im Control Center präzisiert zu **„TAFA Control Center für normale Benutzer freigeben“**. Bei aktiviertem Haken dürfen normale HA-Benutzer alle TAFA-Control-Center-Funktionen nutzen, insbesondere neue Sprachbefehle und Intents anlegen. Der bereits gespeicherte Wert wird übernommen.
- **Sicherheit:** Die App liest die vom Supervisor verifizierte `X-Remote-User-Id` und bestätigt den Benutzerstatus über Home Assistant, bevor sie eine HTTP-Seite oder einen API-Aufruf ausführt. Fehlende/ungültige Benutzerinformationen sperren den Zugriff. Bei deaktivierter Freigabe dürfen nur Administratoren hinein. Alle Funktionen, auch POST-Aktionen und Audio-APIs, folgen derselben Berechtigungsprüfung.
- Die Freigabe ist bewusst weitreichend: Benutzer können innerhalb TAFA auch GPU-Verbindungen, Geräte, Hintergrunddienste und Installationsfunktionen bearbeiten. Sie macht das HA-Konto **nicht** zum HA-Administrator. Nur für vertrauenswürdige Konten aktivieren.
- HA-Integration **0.5.24** bleibt unverändert. Nach App-Update die TAFA-App neu starten bzw. die aktualisierte Ingress-Ansicht öffnen; ein HA-Core-Neustart ist für diesen reinen App-Zugriffswechsel nicht vorgesehen.

## 0.4.91

- Home-Assistant-Integration **0.5.24**: Sicherer Infobox-Vorlageneditor im Control Center unter **Funktionen & Datenquellen**. Titel (optional), Anzeigedauer 5–180 Sekunden und für Standard-Sensorboxen das Ein-/Ausblenden von Zusatzwerten sind zentral, dauerhaft und ohne Core-Neustart nach dem ersten Update editierbar.
- Der Editor bietet eine schematische Vorschau für Dashboard und Ambient. Gespeicherte Einstellungen erreichen TAFA-Infobox-Hinweise, Ring-/Kamera-Hinweise und visuelle Sprachantworten. Bereits vorhandene Benutzerkonfiguration bleibt erhalten, wenn kein eigenes Profil gespeichert ist.
- Öffentliche Ambient- und Dashboard-Renderer bleiben getrennte Komponenten; ihre aktuellsten Stände unter `infoboxes/` müssen in privaten `/config/www/tafa/infoboxes/`-Installationen gesondert aktualisiert werden. Die App installiert oder überschreibt diese privaten Dateien **nicht** automatisch.
- Read-only Legacy-Audit zeigt jetzt pro HA-Gesprächsgruppe mögliche vorhandene Sensor-/Helfer-Quellen aus dem passenden Aktionszweig, ohne dynamische Datenflüsse als sicher migriert zu kennzeichnen.
- Frontend-Caches für Dashboard, Ambient und die visuelle Antwortschicht werden über die neue Integrationsversion entwertet; zusätzliche Vertrags-/Regressionstests.
- **Migration:** Erst App und Integration aktualisieren, dann Home Assistant Core einmal neu starten. Legacy-Gruppen, eigene Dashboards und Automationen werden nicht geändert.

## 0.4.90

- HA-Integration **0.5.23**: zeitlich begrenzte, admin-only Sprachdiagnose mit klarer Trennung nicht korrelierbarer STT-/TTS-Ereignisse; keine Transkripte oder Audiodaten werden gespeichert.
- Neuer Intent-Muster-Tester, schreibgeschützte Analyse bisheriger TAFA-Konversationsgruppen und aktuelle Sensorzustands-/Aktualitätsindikatoren.
- Benachrichtigungen: begrenzte Zustellversuchs-Historie (Annahme durch HA ist keine Alexa-Wiedergabebestätigung) und ausdrücklicher Testversand mit Sicherheitsabfrage sowie Sperrzeit.
- Multiroom-Isolationstests, reduzierte CPU-Last der versteckten Ambient-Sphere, gemessene Draw-/FPS-Werte und ein erster Infobox-Vorlagenkatalog.
- Konsolidierter Release-Qualitätsworkflow mit erzwungenem Frontend-Cacheversionstest; Integration und App-Bundle werden synchron gehalten. Bestehende Intents, HA-Automationen und persönliche Dashboards werden nicht automatisch überschrieben.
- **Migration:** Im produktiven HA sind ein App-Update, die Übernahme der Integration und ein einmaliger HA-Core-Neustart erforderlich; Legacy-Satzgruppen werden zunächst nicht deaktiviert.

## 0.4.89

- **Spoken phrase alternatives:** custom sensor intents now accept Home Assistant-style `(A|B)` required choices, `[optional]` optional words and `[A|B]` optional choices, compatible with the existing `{zeitraum}` slot.
- Strict bounded phrase expansion (192 per row / 1024 distinct per intent), collision detection and read-only safety remain enforced. Existing custom intent data is unchanged and all edits remain live after a one-time Core restart to load integration **0.5.22**.
- Control Center's guided editor explains the pattern syntax. The same syntax enables safe migration of more legacy sentence triggers without manually listing each utterance.

## 0.4.88

- Redesigned **Sprachbefehle & Intents** as a compact, searchable overview: existing intents appear immediately in a two-column list; creation is an opt-in expandable card rather than a large empty form.
- A guided **three-step editor** separates spoken phrases, Home Assistant sensor/helper selection and reply templates. Optional period mappings, state rules and stale-data settings stay collapsed until requested.
- Clearer active/paused indicators, utterance counts, responsive layout, and accessible instant local search. The existing admin CRUD protocol, data model, saved intents and speech runtime remain unchanged.
- UI-only release: no HA Core restart required.

## 0.4.87

- **HA helper-first intent editor**: custom voice requests can select existing read-only Home Assistant sensor and helper entities (binary sensors, input numbers/selects/booleans, counters and read-only numbers/selects). A navigation link opens Home Assistant's helper management.
- Optional **exact state-based responses** (on/off/Boost/Standby), **unavailable text** and **maximum data age** with a stale-reading warning. Normalized voice aliases, period-specific mappings and multi-value replies remain compatible with existing saved intents.
- Data processing stays in Home Assistant template/history/statistics/utility helpers; TAFA only reads result states with HA user permissions. No arbitrary Python/Jinja/regex, no hidden script executions or mutation from a sensor query.
- The standard dashboard and ambient infoboxes now also accept read-only helper entities.
- HA Integration **0.5.21**; one Home Assistant Core restart after updating the App is needed to load the Python additions. Future intent edits apply immediately.

## 0.4.86

- **Period-aware custom sensor intents**: a single `{zeitraum}` phrase covers common German variants for today, this week, this month and this year. Up to two explicitly selected HA sensors per period allow consumption + cost in one spoken response and primary/secondary infobox.
- Control Center includes a collapsible responsive period editor and supports `{wert2}`, `{einheit2}`, `{name2}`, `{zeitraum}` response placeholders. Custom intent changes remain live without restarts.
- Requires existing HA-aggregated period sensors; never extrapolates monthly/yearly values from instantaneous W measurements or permits arbitrary code/regex. Old single-sensor intents and backend aliases are compatible.
- TAFA HA integration **0.5.20**. One Core restart after updating the App is needed to load these new Python components.

## 0.4.85

- New **Sprachbefehle & Intents** tab in TAFA Control Center: create, edit, enable/disable or delete custom read-only sensor queries. Choose an existing Home Assistant sensor, enter up to 12 exact voice variants, customize spoken text with {wert}, {einheit} and {name}, and optionally display the standard sensor infobox.
- All user-created entries are stored in Home Assistant's separate sensor-intent Store, validated by an admin-only TAFA WebSocket API and applied immediately. No new YAML automation, Python edit or Home Assistant restart is needed to add or change an entry.
- Custom matches are checked before legacy sentence triggers and the native intent/LLM fallback; per-user Home Assistant read permissions are retained. Duplicate phrases, mutations and executable templates are rejected.
- Existing system intents, dynamic data sources, speech routing, private dashboards and existing automations are preserved.
- Integration **0.5.19**. Core restart is required only once to load this new integration feature after the App update.

## 0.4.84

- Native TAFA read-only intent recognition now handles "Wirkleistung", "Netzleistung" and common household watt/power questions directly through the configured `netz` source, without an LLM fallback.
- Device-specific queries (washing machine, heat pump, solar) and ambiguous or explanatory questions remain separate; regression coverage added.
- Integration version 0.5.18. Existing dashboard resources, entity mappings and automations are preserved; restart Home Assistant Core after updating the TAFA App to activate the refreshed Python backend.

## 0.4.83

- New read-only, permission-scoped TAFA `waste_collection_read` service. Home Assistant automations and scripts can use the same configured sources and collection date logic as the TAFA speech router.
- Distinct waste collection infobox backend event type for the TAFA dashboard and Ambient renderers, without an automatic Alexa notification.
- Automatic-notice cards now come from the user's actual linked Home Assistant automations rather than six frontend-coded types; each event has its own opt-in settings and Alexa recipients.
- Existing German private automations and legacy sentence handling remain compatible. Integration version 0.5.17.

## 0.4.82

- TAFA automatic notice management discovers linked UI-managed HA automations dynamically by their real TAFA notice script/service calls and event keys; no fixed list of six types in the dashboard.
- Arbitrary validated event identifiers have independent opt-in, time window, priority and Alexa recipients in TAFA integration options.
- Newly authored event types cannot send until enabled and configured. Existing German notice helpers and speech routes keep their behavior.
- New dashboard setting source under /config/www/tafa/modules/notice-settings.js is independent of the Alexa device registry.

## 0.4.81

- Automatisch erkannte Alexas verwenden nach Möglichkeit denselben `speak`-Kanal, der bereits für TAFA MP3-Audio funktionierte. Falls ein Gerät nur `announce` unterstützt, wird dieser genutzt.
- Vorhandene Raumzuordnungen (z. B. Büro) werden damit in die neue Empfängerauswahl übernommen. Nichts wird automatisch eingeschaltet.
- App 0.4.81 / Integration 0.5.15.

## 0.4.80

- Automatische Alexa-/Echo-Erkennung über Home-Assistant-Registrierungen (Integration `alexa_devices`, Durchsage-Entitäten). Neu hinzugefügte Geräte werden bei jedem Laden neu angeboten; keine fest programmierten Gerätenamen.
- Administratoren können pro automatischem Hinweis eigene Alexa-Zielgeräte wählen. Die Auswahl wird dauerhaft in den TAFA-Integrationsoptionen statt in begrenzten Input-Text-Helfern gespeichert.
- Durchsagen prüfen die aktuell registrierten Geräte, Nicht-stören und verfügbare Ruhezeitpläne, bevor sie wie bisher die konfigurierte MP3-Sprachausgabe verwenden. Für noch nicht migrierte Ereignisse bleibt die alte Raumzuordnung als Fallback.
- Integrationsversion 0.5.14; App-Bundle und Integrationsdateien synchron.

## 0.4.79

- Native Assist-Schaltzustände werden als validiertes Ereignis `tafa_switch_confirmed` an eine separate Home-Assistant-Automation übergeben. Die Automatisierung bestimmt Infobox-Inhalte und Dauer, ohne Geräte selbst zu schalten.
- Nach einem bestätigten Zustand und bei aktivem Automations-Listener gibt es keine parallele direkte Infobox aus dem Backend; Raum und gekoppelte Gerätekennung bleiben erhalten.
- Öffentliche Neuinstallationen ohne eigene Automatisierung behalten die bisherige Schalt-Infobox über einen kompatiblen Fallback. Integration 0.5.13; beide Quellspiegel identisch.

## 0.4.78

- Eigener, datenschutzbewusst validierter TAFA-Infobox-Typ `heating` für Heizung und Heizöl. Nur freigegebene Sensorquellen werden dem jeweiligen berechtigten Tablet zugestellt.
- Die bestehende Schalt-, Kamera- und Wissensinfobox bleibt unverändert. Die neue Vorlage kann per `script.tafa_infobox` aus einer dedizierten Hausautomatisierung angesteuert werden.
- App-Bundle und öffentliche Home-Assistant-Integration bleiben auf demselben Quellstand.

## 0.4.77

- Synchronisiert die vom Control Center gemeldete App-Version mit dem Supervisor-Paket und beseitigt den Versionskonflikt in der CI-Releaseprüfung.
- Übernimmt unverändert die Schalt-Infobox-Korrektur aus 0.4.76 (HA-Integration 0.5.11).

## 0.4.76

- Die native Android-Spracherkennung meldet "detected: ..." über den Gerätebericht, nicht über die ältere Wake-API. Die TAFA-Integration leitet die bestätigte, gerätegebundene Erkennung jetzt an die bestehende Schaltkarten-Zuordnung weiter; kein neues APK erforderlich.
- Schaltkarten erscheinen erst bei einer wirklichen Home-Assistant-Zustandsänderung (on/off), niemals schon beim Dienstaufruf. Raum- und Gerätezuordnung sowie die Entdoppelung bleiben erhalten.
- Gleichzeitige Aktualisierung von App-Bundle und Integrationsquelle; Regressionstests für native Rufwortphasen und bestätigte Zustände.

## 0.4.75

- Repariert die Ambient-Schaltinfobox bei nativen HA-Licht-Intents: Zusätzlich zu expliziten Dienstaufrufen werden bestätigte on/off-Zustandsänderungen mit dem authentifizierten Rufwort-Kontext korreliert.
- Keine Änderung an Assist-Pipelines, Lichtsteuerung, Android-App oder vorhandenen Automationen; bereits gemeldete Schaltaufträge werden entdoppelt.

## 0.4.74

- Native Home-Assistant-Assist-Schaltbefehle erzeugen nach einem gerätegebundenen TAFA-Rufwort automatisch die bereits vorhandene Ambient-Schaltkarte, auch wenn lokale Intents den Gesprächsrouter umgehen.
- Der Koppelkanal gleicht das berechtigte HA-Benutzerkonto und ein kurzes Aktivierungsfenster ab. Es werden ausschließlich explizit benannte Licht-/Schalter-Entitäten angezeigt, keine Schaltung ausgeführt und keine Automatisierung umgestellt.
- Raumzuordnung und Schaltbestätigung bleiben getrennt; die angezeigte Zielzustandsbestätigung stammt weiterhin vom jeweiligen Gerät.

## 0.4.73

- Neuer typisierter TAFA-Schaltauftrag für Ambient-Infoboxen: sichere Übertragung von Entität, Zielzustand und optionaler Tablet-/Raumzuordnung über den bestehenden Gerätekanal.
- Der visuelle Schaltstatus wird ausschließlich durch den live gemeldeten Home-Assistant-Zustand bestätigt. Demo-Aufträge schalten keine Geräte.
- Erweitert `infobox_anzeigen` um einen optionalen Schaltkarten-Vertrag. Bestehende Kamera- und Wissenskarten bleiben unverändert.

## 0.4.72

- Stimmvarianten verwenden ab sofort TAFA-Header und TAFA-Audio-Cache-Optionen. Ältere Qwen-Worker und bestehende Cache-Parameter bleiben lesbar, damit Streaming und ausgewählte Stimmen während der Geräteumstellung funktionieren.
- Gleiche TAFA-Dateinamen und bestehende Geräte-/Sensoreinstellungen bleiben erhalten. Ein Home-Assistant-Core-Neustart aktiviert den integrierten Python-Code.

## 0.4.71

- **TAFA statt Jarvis:** Vereinheitlicht die HA-Integrationsdienste und Wakeword-Ereignisse; frühere parallele Jarvis-Audio-/Android-Integrationen werden nicht mehr benötigt.
- **Bestehende Installation erhalten:** Zugeordnete Geräte, Räume, Sprach- und Sensoreinstellungen bleiben beim Update bestehen. Das Rufwort „Jarvis“ bleibt weiterhin auswählbar.
- **Frontend und Tests:** Stabile Dateinamen für die privaten Dashboard-Module, bereinigte Worker-Artefakte und aktuelle Prüfungen für Android, Multiroom, Import und Kamera.
- **Aktivierung:** Nach Aktualisierung der App kann eine einmalige Übernahme der HA-Integrationsdateien und ein kontrollierter Home-Assistant-Core-Neustart nötig sein.

## 0.4.70

- Stimmenverwaltung unter **Einstellungen → Stimme und Klang**: Qwen-Varianten 1–9 werden als vorhanden/fehlend angezeigt, mit den Aktionen Erstellen und Hörprobe.
- Variantenstatus kommt direkt vom konfigurierten GPU-Worker und zeigt Nicht-Fixed-Modus, Fallback und Erstellungsfehler ausdrücklich.
- Gesicherte Ingress-Proxy-Endpunkte für Inventar, gezielte lokale Erstellung und kurze WAV-Hörproben. Kein zusätzlicher Token, keine frei eingebbaren Worker-Ziele, kein Upload von Sprachaufnahmen.
- GPU-Worker 2.2.8 ergänzt unterschiedliche synthetische Stimmcharaktere und eine Vorbereitung mit vorübergehender Freigabe des Qwen-TTS-Modells. Bestehende Referenzen bleiben erhalten. Worker separat aktualisieren.
- Ergänzende Regressionstests; Home-Assistant-Dashboards, bestehende Automationen und Gerätezuordnungen bleiben unverändert.

## 0.4.68

- Zwei neue automatisch mit jedem TAFA-Tablet bereitgestellte Home-Assistant-Sensoren: **Tabletname** (`device_name`) und **Gerätekennung** (`device_id`). Beide sind bei offline befindlichen, weiterhin registrierten Tablets verfügbar.
- Tabletname übernimmt den in der Android-App oder im TAFA Control Center gespeicherten Namen und aktualisiert sich über das bestehende Geräte-Änderungssignal; die Gerätekennung liefert die vollständige, unveränderliche Installations-ID.
- Die eindeutigen HA-Sensor-IDs werden aus der Installationskennung, nicht aus dem frei änderbaren Namen erzeugt. Keine neuen Android-Berechtigungen, keine zweite Gerätekennung, keine manuellen Helfer und keine Änderungen an Audio- oder Raumzuordnungen.
- Integrationsversion 0.5.5; die bestehende Android Device Bridge 1.3.0 oder neuer funktioniert unverändert.

## 0.4.67

- **Tabletname** statt technischem Raumlabel: pro Gerät im Control Center editierbar und in HA als Gerätename sichtbar. Die Android-App 1.3.2 zeigt dieselbe Bezeichnung.
- Mehrere Tablets dürfen einem vorhandenen Home-Assistant-Bereich zugeordnet werden. Jeder Teilnehmer behält seinen eigenen authentifizierten Audio- und Kamerakanal; kein zweites Tablet überschreibt das erste.
- HA-Bereichsdurchsagen werden bei expliziter Bereichswahl an alle darin zugeordneten Player verteilt; Sprachantworten gehen weiterhin nur an den anfragenden Player.
- Pro Tablet ist weiterhin ein eigenes aktives Nicht-Admin-HA-Konto für getrennte Audiokanäle erforderlich. Bestehende IDs, Bereiche und Kamerafreigaben bleiben erhalten.
- Integrationsversion 0.5.4, Android 1.3.2.

## 0.4.66

- Korrigiert die blockierte Aktualisierung einer früher manuell bearbeiteten TAFA-Integration: neue **standardmäßig deaktivierte** Option `migration_adopt_backend_once` für eine einmalige Übernahme.
- Nur eine anhand von Domain, Projekt-Codeowner und Dokumentationsquelle verifizierte TAFA-Installation darf übernommen werden. Ihre komplette bisherige Version wird atomar in `/config/.tafa/rollback` gesichert, dann erst die neuere verwaltete Version aktiviert.
- Ohne ausdrückliches Opt-in werden alle manuell verwalteten oder bearbeiteten Komponenten weiterhin geschützt. Nach der Übernahme die Option wieder deaktivieren und HA Core neu starten.

## 0.4.65

- Geräte & Multiroom zeigt Home-Assistant-Bereiche als einzige Raumquelle; pro Tablet eine Zuordnung mit vollständiger Gerätekennung.
- Beim Zuordnen wird das interne TAFA-Audiorouting automatisch provisioniert und das Tablet auch im HA-Geräteregister dem Bereich zugewiesen.
- Kamera-/Zurücksetzen-Aktionen liegen unter Erweitert. Keine zweite sichtbar anzulegende TAFA-Raumliste; kein Übertragungs-Häkchen für Gerätebesitz.
- Integration 0.5.3: bisherige Standardbezeichnung im HA-Integrationsbereich wird zu TAFA migriert; benutzerdefinierte Namen bleiben unverändert.
- Android 1.3.1: Gerätename wird ausdrücklich nicht als Raumzuordnung bezeichnet, vollständige Installationskennung sichtbar.
- Bestehende Gerätekennungen, Anmeldungen, Raumzuordnungen, Automationen und Kamerafreigaben bleiben bei der Aktualisierung unverändert.

## 0.4.64

- Bundle TAFA integration 0.5.2: recover stale Android tablet bindings after a reinstall, resubscribe Ambient visual replies once the per-tablet profile is resolved, and preserve per-room isolation of admin desktops.
- No user dashboard or automation is overwritten. Existing Ambient profile settings are retained, and each new registered tablet can receive its own profile.

## 0.4.63

- Bundle HA integration 0.4.67 with the per-tablet local proximity entity and authenticated approach reporting used by Android 1.2.9.
- Existing wakeword, greeting motion and camera upload settings remain separate.

# TAFA App changelog

## 0.4.62 — Release-Metadatenabgleich

- Die Anzeige des TAFA App Control Centers nennt wieder die in
  `tafa_app/config.yaml` enthaltene Version 0.4.62.
- Keine Änderung an bestehenden Daten, Gerätezuordnungen oder Automatisierungen.

## 0.4.59 — Release-Metadaten und Modell-Diagnose

- Laufende App und Versionsanzeige verwenden dieselbe Versionsnummer; Modellverwaltung und Ollama-Ein-Modell-Betrieb aus 0.4.58 bleiben bestehen.
- Keine Änderungen an bestehenden Automationen, Tablet-Einstellungen oder Sprachrouten.

## 0.4.58 — Gemeinsames dauerhaft geladenes Vision-Modell

- Wissensfragen und Bildprüfung verwenden ausschließlich `qwen3-vl:4b-instruct` in Ollama.
- Modellverwaltung findet auch App-verwaltete Ollama-Agenten; `keep_alive=-1` ist für das gemeinsame Modell vorgesehen.
- Neues Worker-JSON darf keine zweite Qwen3-Textmodell-Installation mehr vorschlagen; bestehende andere Modelle werden nicht gelöscht.
- Die Android-App, Sprachsynthese und vorhandenen Home-Assistant-Automationen bleiben unverändert.

## 0.4.40 — Audioausgabe pro Tablet

- Automatisch, nur Bluetooth oder nur Tablet im Control Center auswählbar.
- Einstellung wird pro Gerät gespeichert und über den authentifizierten Gerätekanal synchronisiert. Benötigt Device Bridge 1.2.4 für die native Wiedergabe.

## 0.4.39 — SearXNG-Diagnose und Rezept-Fallback

- Suchdiagnose unterscheidet gelieferte Ergebnisse, darstellbare HTTPS-Treffer und nicht antwortende Suchmaschinen.
- Folgefragen bleiben auch mit älteren lokalen Gesprächsschlüsseln stabil.
- Rezept- und Artikelquellen dürfen bis zu zwei geprüfte öffentliche HTTPS-Weiterleitungen verwenden.
- Artikel-Abfragefehler werden verständlicher angezeigt, ohne fremde Inhalte einzubetten.

## 0.4.38 — Internetsuche, Trefferwahl und Rezept-Lesemodus

- Die lokale SearXNG-Suche zeigt wieder nummerierte Treffer mit einer Anschlussfrage, welcher geöffnet werden soll.
- Sprachfolgen wie „Öffne Nummer eins“ bleiben derselben Suchsession zugeordnet; bei erneuerter Conversation-ID wird nur beim gleichen authentifizierten Gerät wieder angeknüpft.
- Treffer öffnen direkt im TAFA-Dashboard einen sicheren Lesemodus statt einer fremden eingebetteten Webseite.
- Rezeptseiten mit schema.org-Originalangaben zeigen Zutaten und Zubereitung getrennt. Fehlende Angaben werden nicht erfunden.
- Neue TAFA-Artikel-WebSocket-Schnittstelle ersetzt den entfernten Jarvis-Dienst. Die private Jarvis-Suchoberfläche nutzt denselben TAFA-Suchweg.
- SearXNG bleibt optional; nicht erreichbare Suchserver werden ausdrücklich als Fehler gemeldet statt durch andere Trefferquellen verdeckt.

## 0.4.37 — Sichere Sensor-Fallbacks

- Die grafische TAFA-Funktionsverwaltung und die bestehenden Datenzuordnungen werden gemeinsam ausgeliefert.
- Ist eine persönlich gewählte Dashboard-Entität nicht verfügbar, nutzt die integrierte Dashboard-Ansicht einen gültigen, zentral konfigurierten TAFA-Sensor als Laufzeit-Fallback.
- Die ursprünglich gespeicherte Kachelzuordnung und die Automationen bleiben unangetastet.

## 0.4.36 — Funktionskatalog ohne JSON

- Neuer Reiter **Funktionen & Datenquellen** mit Such- und Auswahlfeldern für vorhandene HA-Entitäten samt Werte- und Einheitenanzeige.
- Optionale Funktionen lassen sich nachträglich hinzufügen, auch wenn notwendige Integrationen oder Sensoren bei der Installation noch fehlen.
- Eine Datenquelle dient sowohl als TAFA-Sprachquelle als auch als Fallback für das integrierte Dashboard; persönliche Kachelbindungen haben Vorrang.
- Alexa-Announce-Räume inklusive eigener Namen sind nun ohne JSON einzurichten. Native TAFA-Multiroom-Geräte bleiben davon getrennt.
- Bestehende Module, Sensorbindungen, Reihenfolge und Anzeigeeinstellungen werden beim Laden alter Dashboard-Konfigurationen individuell übernommen.
- Vor dem Überschreiben einer gespeicherten Dashboard-Konfiguration wird die vorherige Version in einem eigenen HA Store gesichert.
- Interne JSON-Felder bleiben erhalten, sind aber aus den regulären KI-Einstellungen ausgeblendet; bestehende Automationen und private Lovelace-Dashboards werden nicht verändert.

## 0.4.35 — Heizölbestandsabfragen und Legacy-Übergang

- Sobald `heizoel` in TAFA konfiguriert ist, werden reine Heizölbestandsfragen zuerst durch den sicheren TAFA-Datenleser beantwortet.
- Vorhandene ältere Home-Assistant-Konversationsautomationen bleiben erhalten; deren veraltete Bestandsensoren werden bei solchen TAFA-Abfragen nicht mehr verwendet.
- Tests für typische Formulierungen wie „Wie viel Heizöl ist noch im Tank?“ und „Wie hoch ist mein Heizölbestand?“ ergänzt.

## 0.4.34 — Gemeinsame Darstellung und kontextbezogene Navigation

- Neue Hausdaten- und Wissens-Infoboxen nutzen denselben TAFA-Antwortkanal wie die native Android-App.
- Interaktive Hausdaten öffnen optional die passende Ansicht mit Rückkehr zum gewählten Ziel.
- Die Internetsuche ist direkt in den TAFA-Sprachdiensten verfügbar.
- Frontend-Ladeversionen sind über Dashboard, Sprachdienste und App hinweg konsistent.

## 0.4.33 — Suchstabilität und gemeinsame Sprachdienste

- Lokale Sprachsuche und nummerierte Folgefragen funktionieren mit optionalem SearXNG; Abfragen sind zeitlich und größenmäßig begrenzt.
- Größere JSON-Ergebnisse und kurzfristige Suchserver-Ausfälle werden robuster behandelt.
- Suchbefehle lassen sich ohne optionale HTTP-Abhängigkeiten erkennen; TAFA bleibt auch ohne SearXNG installierbar.
- Die TAFA-Sprachdienste erhalten ein eigenes optionales Suchfeld mit Ergebnis-Infobox.

## 0.4.32 — Gemeinsame TAFA-Dashboards

- Native Assist-Antworten werden als kurzlebige Ereignisse an das Dashboard übergeben.
- Gemeinsame Infoboxen: Live-Hausdaten, Wissensantworten, optionale Wikipedia-Bilder und optionale Internetsuche über einen privaten SearXNG-Server.
- Anzeige- und Navigationsoptionen werden zentral und geräteübergreifend in Home Assistant gespeichert.
- TAFA Control Center erhält optionale Familiennamen und SearXNG-Einstellungen.
- Datenquellen sind optional und können nach der Installation jederzeit ergänzt werden; nicht vorhandene Sensoren blockieren die Einrichtung nicht.
- Bestehende private Automationen und Gerätezuordnungen werden bei der Aktualisierung nicht verändert.


## 0.3.52 — explicit vision preference migration before legacy removal

- Administrator one-shot `migrate_legacy_vision` copies valid saved Qwen-Vision model, keep-alive and context values from the old Jarvis Tablet Audio config entry to TAFA once, without overwriting newer TAFA settings.
- Does not require a running GPU worker or an Ollama conversation integration. Does not change camera ownership, active audio sessions or automations.


## 0.3.51 — migration pairing diagnostics

- Admin-only `camera_diagnostics` one-shot WebSocket command reports whether an enrolled tablet has a valid active owner and which audio room is assigned, without exposing user IDs or access credentials.
- No automatic user transfer or reassignment of an active audio room.


## 0.3.50 — tablet camera migration into the unified TAFA device

- Integrated camera and image-motion platforms are now available during the legacy `jarvis_tablet_audio` migration. Previously they were disabled whenever the old integration was installed.
- TAFA room camera + motion entities share the **same HA Device Registry identifiers** as the registered TAFA Device Bridge, so they appear alongside the tablet's battery, microphone and Bluetooth sensors.
- Legacy coexistence uses new namespaced camera HTTP paths and TAFA service names; unrelated legacy automations and configurations remain untouched until they are explicitly migrated and checked.
- Admin-only `tablet_assist_for_alexa/device_admin` adds the `camera_setup` action: explicitly pair an enrolled tablet to a matching room using its existing HA owner, enable camera upload, and refuse cross-owner/cross-room transfers.
- The Vision worker host fallback reads the existing TAFA `gpu_base` configuration in integration options.
- Image streams remain opt-in and memory-only, with strict freshness; an unavailable entity means no fresh authenticated frames.
- German and English native-camera setup guidance updated. Root README is unchanged.


## 0.3.49 — Native WebSocket confirmations, measured control RTT and dashboard API guide

- The Android Device Bridge 1.2.3 acknowledges the applied microphone configuration using authenticated, device-owned REST, including the HA-assigned control revision and active channel. Home Assistant measures the round trip with its own monotonic clock, distinguishes WebSocket push from 500-ms polling fallback, and discards stale acknowledgments.
- The Control Center **Speak now** view shows channel status, pending/confirmed command, application time, last measured command RTT, and explicit HA follow-up ceiling. It also shows the app's local follow-up limit when the updated Android app reports it.
- Extended dialogue remains opt-in at the tablet; HA can only lower its number of follow-up questions. No recordings or transcripts are uploaded for diagnostics.
- Device-control APIs and standard HA entity controls are documented in English/German under `docs/en/dashboard-voice-control.md` and `docs/dashboard-voice-control.md`.
- Main README, automations, dashboard storage and other HA pipelines are untouched.


## 0.3.48 — Instant native microphone push and follow-up settings

- Native Device Bridge 1.2.2 subscribes to a private, device-scoped, authenticated HA WebSocket control stream. Mute, wake-word, continuous, and follow-up changes reach the tablet without periodic HTTP waits.
- A 500-ms failover check runs only when the WebSocket is offline; a healthy channel uses a 12-s configuration/health reconciliation without continuous polling.
- Device page exposes the HA follow-up ceiling, while the Android app offers 0–100 and explicitly opt-in unlimited questions until silence/errors/mute; Home Assistant may lower that limit at any time.
- Control Center refreshes its visible device status every second; no second browser wakeword loop.
- The README, personal dashboards, Assist pipelines and HA automations are unchanged.


## 0.3.47 — Native Device Bridge microphone controls, native Always-on mode and diagnostics

- Replace the Control Center browser wakeword/continuous Whisper loop with administrator-only controls for an enrolled native Android TAFA Device Bridge. Stumm/Rufwort sets the existing device's `muted` state through the authenticated HA WebSocket device-admin API; no synthetic wakeword request or duplicate browser capture.
- Show online/offline state, selected room, native microphone/wakeword stage, Bluetooth/audio telemetry, and latest actual HA STT/TTS router metrics. Poll only while the Voice tab is visible. Never expose room users, tokens or private configuration in the device-status response.
- Keep one explicit browser Speak once action, typed question and browser-local audio replay as separate diagnostic tools. Stopping/hiding the browser diagnostics never mutes the native Android service.
- Android Device Bridge 1.2.1 adds a native always-on speech-activity mode. TAFA HA integration 0.4.26 saves `voice_mode` per device alongside `muted`; Control Center switches atomically between Muted / Wake word / Always on. The Always on button stays disabled for older installed APKs. No automations, private dashboards or Assist pipelines changed.
- Reject legacy browser wake-only HTTP requests and add regression tests for the native control path, allowlists and read-only status.

## 0.3.46 — Voice test JavaScript delivery hotfix

- Serve `/assets/voice-test.js` through the existing allowlisted Ingress asset handler. This fixes HTTP 404 in the Control Center's "Jetzt sprechen" tab even though the file was packaged in the Docker image.
- Add an actual HTTP handler regression test that checks the JavaScript response, MIME type, and missing-file behavior; no broader asset exposure or configuration change.
- Existing TAFA installation settings, integrations, dashboard entries, Assist pipelines and automations remain unchanged by this patch.

## 0.3.45 — Voice test dashboard in the Control Center

- Add a right-aligned **Speak now** action, opening a dedicated Voice test tab with an explicit microphone switch (Muted / Wake phrase / Continuous).
- Keep microphone capture browser-local and limited to the visible page. Browser wake mode uses local Whisper STT to recognize a spoken "Jarvis" / "Hey Jarvis" / "Alexa" phrase; it does not change Android wake-word settings.
- Run the existing **TAFA Lokal** Assist pipeline (STT → conversation → TTS) through authorized Supervisor WebSocket calls. Add push-to-talk, text questions, live status, in-page conversation log, safe TTS audio replay and measured stage timings.
- Show actual HA router entity IDs and backend telemetry when available; unknown values remain blank. No recordings or transcripts are persisted, and no existing automations or pipelines are edited.
- Reject arbitrary pipelines, external audio destinations and oversized recordings; maintain administrator-only Ingress and CSRF protection.

## 0.3.44 — GPU-first connections and discoverable CPU/GPU Wyoming entities
- Keep **JSON quick setup at the top of Connections**, including file-only import and explicit review before apply.
- Reorganize Connections into **1. GPU / AI (preferred), 2. CPU fallback, 3. Alexa (optional)**. Place the existing `gpu_stt_host` fast-check IP first, with explicit **Wyoming TCP :10300 / 0.8 s** explanation. Keep the independent Qwen TTS health check.
- Move both dynamically discovered Wyoming `stt.*` provider selectors and the optional Ollama/conversation entity ID into Connections next to the relevant services, instead of hiding them in AI Settings.
- Show last actual STT backend (GPU vs CPU and duration) in Connections, not only in the formerly collapsed Settings area.
- Save connection addresses and entity IDs in one form with strict HA registry validation, distinct CPU/GPU STT roles, preservation of existing options and missing-entity warnings. Separate AI Settings now holds only operating mode, routing behavior, voices and advanced features.
- Live GPU Wyoming check uses 0.8-second TCP timeout, matching the actual STT router. A listening port is not proof of successful transcription. GPU speech output keeps its own Qwen readiness check and Piper fallback.
- No changes to HA integration 0.4.25, Android Device Bridge, automations or Assist pipelines.



## 0.3.43 — Quick setup and grouped settings

- Put JSON quick setup first in Connections; group manual addresses by GPU, CPU fallback and Alexa.
- Explain the existing quick GPU detection host and show both Wyoming roles in expanded settings groups. Preserve all option keys and routing behavior.

## 0.3.42 — Fix browser-side live connection diagnostics
- Allow same-origin AJAX requests in the Control Center page CSP (`connect-src 'self'`). Version 0.3.41 accidentally inherited `default-src 'none'`, which blocked every new live probe and showed “Prüfung nicht möglich” even when the target service was healthy.
- Keep network requests limited to the TAFA Ingress origin: no wildcards, no permissions to connect directly from the browser to remote IPs, and no loosened restrictions for scripts, frames or forms.
- The server-side address constraints and read-only live checks remain unchanged; HA backend integration stays at 0.4.25. No Android app or HA automations need changes.


## 0.3.41 — Device management and simplified connections
- Control Center navigation is **Overview → Connections → Settings → Devices & Multiroom → Maintenance**. All IP/domain fields are editable in Connections and absent from Settings, which contains only speech/AI behavior and profiles.
- Live, debounced field checks: private Piper/Qwen/MP3 HTTP /health, GPU Whisper TCP port 10300, and Alexa public HTTPS DNS/certificate verification (not a guaranteed external Alexa download). Checks are read-only, destination restricted, and never submit credentials or media.
- Proxmox/GPU JSON import is now in Connections with **Choose JSON file → Check configuration → Review → Apply**. No large raw JSON editing textarea; confirmed import behavior is preserved.
- Neutral navigation text, headings, status descriptions and footer.
- Server addresses and AI settings remain in the one existing Supervisor options file. Changing either form preserves unrelated values.
- HA users, scripts and automations remain unchanged.

## 0.3.41 — Remove, unpair, and recreate rooms and tablets
- Add **Unpair tablet**, **Remove tablet**, and **Delete room** controls to the Devices & Multiroom page, with explicit confirmation, CSRF protection, and HA administrator-only authorization.
- Unpairing stops active room audio/camera sessions and frees the matching device for reassignment; both the room and tablet stay registered.
- Removing a tablet deletes its TAFA settings and telemetry, releases its room assignments, and cleans up its TAFA-owned HA entities. The tablet can enroll again using the same installation ID.
- Deleting a room revokes the room-user audio session, clears room camera frames and permissions, and removes the room camera/motion entities. The HA room user is **not** deleted and can be reused in another room.
- HA users, scripts and automations are not deleted or edited. Automations referencing intentionally removed entities may require reconfiguration.
- Because the native app automatically re-enrolls active tablets, stop its audio player and wakeword before using **Remove tablet** if a lasting removal is intended. No Android app update is needed.


## 0.3.40 — Native TAFA camera stream in each opted-in room
- Add room camera enable/disable controls under Apps → TAFA → Devices & multiroom, even before a tablet enrolls; default is off.
- Grant access only to the dedicated room user on the authenticated HA room-camera endpoint. Disabling access expires cached frames and prevents new uploads.
- Android Device Bridge 1.0.6 switches its camera upload to the namespaced TAFA room camera endpoint; the old Jarvis receiver is neither needed nor shipped separately.
- No recordings, camera auto-start, or changes to personal HA automations.


## 0.3.39 — Fix empty room-user list on clean installations
- Repair "Geräte & Multiroom": query native tablets, HA room users and rooms through a single authenticated HA-admin WebSocket API rather than two Supervisor-proxied REST endpoints that returned HTTP 400.
- Keep existing Android audio/wakeword REST endpoints and other personal automations unchanged.
- The native TAFA admin command validates room creation, explicit pairing, device setting changes and rejects non-admin users; Supervisor credentials remain server-side.
- First install: update App, restart Home Assistant Core once to load integration 0.4.23, then refresh TAFA and choose a newly created non-admin user.


## 0.3.38 — Guided multiroom creation on clean HA servers
- Create a native room before a tablet enrolls, then assign the enrolled tablet to that existing room.
- Give fresh installations a four-step setup guide: dedicated non-admin HA user, room, native tablet registration, pairing.
- Require explicit admin checkbox to transfer ownership of a device enrolled under another user; never silently replace room owners or active player sessions.
- Keep existing automations and dashboards unchanged. Private/test HA servers need their own app and integration updates.


## 0.3.37 — Keep tablet controls visible when multiroom API fails
- Query native tablet enrollment and room administration independently; an error in one no longer hides the other.
- Show redacted endpoint status codes (for example HTTP 403/404) and log only sanitized status; never return bearer tokens or backend response bodies.
- Disable the pairing form if the room administrator API is unavailable. Preserve existing HA automations, settings and tablet registrations.


## 0.3.36 — native-only Control Center and per-tablet Home Assistant controls
- Remove the automatically registered TAFA sidebar dashboard, leaving all private dashboards and existing HA automations alone.
- Add devices and multiroom management to the Supervisor TAFA Control Center; administrator-only validated changes use the existing HA backend.
- Expose dynamic per-tablet microphone, wakeword, brightness controls and diagnostic sensors through Home Assistant entities.
- Android Device Bridge 1.0.3: no follow-up count cap, HA-owned microphone parameters, read-only status telemetry and opt-in brightness-only system permission.
- Keep HA's existing Assist pipeline for STT, local AI and TTS. No browser or legacy microphone conversation route is registered.
- Backup before development: HA c53f26c6; Git backup/native-only-base-20261126.


## 0.3.35 — avoid duplicate camera entities during old Jarvis → TAFA native audio migration
- Keep the new TAFA audio/wake endpoints and read-only imported multiroom pairing while the old Jarvis camera integration is still installed.
- Only register camera/binary-sensor platforms when TAFA owns the camera relay. Do not initialize orphan camera entities with a null relay; unload the same platform set that was actually loaded.
- Existing automations, the legacy camera path and all HA Assist pipelines remain untouched.


## 0.3.34 — native tablet voice and Bluetooth multiroom as sole conversation transport
- Authenticated, TAFA-owned REST endpoints receive native microphone settings and return per-room audio; stored legacy HA room/device pairings are read-only imported on first run.
- Per-device HA setting followup_limit=0..100 or -1 (unlimited until silence) replaces the fixed Android app cap.
- Dashboard microphone control now remotely mutes/unmutes Android wakeword capture; for multiple registered tablets, a room must be chosen first.
- Android Device Bridge 1.0.2 uses only native capture → HA Assist „TAFA Lokal“ → tablet Bluetooth Multiroom. Old browser and input_text command/status audio modes are removed.
- Camera and existing automations are left unchanged. Android CI builds a debug APK; a drop-in update of the signed production APK still requires the original signing key.


## 0.3.33 — TAFA voice management integrated into the original dashboard layout
- Selecting the existing TAFA bottom/side navigation item now opens all TAFA voice service controls inside the dashboard's existing header, clock, theme and navigation, without switching to an unrelated full-page control center.
- Reuse the original household dashboard design tokens for responsive status, device management, announcements, learning, setup and voice-service sub-navigation; no duplicate header or fixed-width light Home Assistant cards.
- Preserve the optional standalone voice management URL (`/tablet_assist_for_alexa?view=voice`) with the same visual styling, reachable through a link in the embedded voice view.
- Keep the voice component instance across regular Home Assistant state and dashboard clock updates so text, microphone and device interactions are not interrupted.
- Existing automations, Jarvis backups, device bindings, native TAFA routers and voice pipelines remain unchanged.


## 0.3.32 — use the original TAFA dashboard navigation instead of a second toolbar
- Remove the redundant dark top toolbar from the built-in Dashboard landing. Its only visible header, quick-action settings gear and bottom navigation now belong to the main dashboard, like the original local Kiosk view.
- The existing TAFA bottom navigation entry opens the Voice services view directly. The existing settings gear opens the admin-only, centrally persisted Dashboard configuration. Secondary Voice and Edit views show only a compact back/save/cancel strip while active.
- Keep prior user bindings, Alexa/Assist settings, all automations and old Jarvis pipelines unchanged. Dashboard frontend cache bumped to HA integration 0.4.17.


## 0.3.31 — no collision with local TAFA Home Lovelace preview
- The bundled panel uses its own component names `tafa-integrated-dashboard` / `tafa-integrated-dashboard-editor` to prevent interference with older `tafa-home-dashboard` resources already loaded by users.
- Keep the original Lovelace preview available, and do not register a redundant Lovelace custom card globally. Integration 0.4.16 version-busts the bundled frontend assets.
- No automations, private Lovelace settings or Jarvis pipelines are modified by the public release.


## 0.3.30 — Dashboard-only initial HA configuration
- New HA integration 0.4.15 allows an explicit dashboard-only first setup without a reachable Piper /health endpoint. Normal voice setup continues to require a healthy Piper service.
- TAFA Dashboard and its admin-controlled HA storage mappings can now be initialized while the separate Proxmox/CPU speech server is configured later.
- No existing automations or Jarvis Assist pipelines are changed.


## 0.3.29 — built-in, portable TAFA Dashboard replaces the Voice Center landing
- The real household dashboard was inspected via HA MCP. Instead of publishing its private 20-module Kiosk resources and site-specific entity IDs, the portable TAFA Home Dashboard v0.2 visual architecture (energy, solar, battery, EV, heating, heatpump, fuel, appliances, cameras, waste, shopping, weather, lights and Assist) now ships directly inside the HA custom integration.
- HA integration 0.4.14 opens TAFA Dashboard as its default sidebar panel. The former Voice Center continues inside Dashboard → Sprachdienste, retaining its device controls, learning, room announcements and pairing tools.
- Administrator-editable Dashboard settings, section selection and per-role entity pickers are persisted centrally via Home Assistant's Store helper and admin-only WebSocket command. No hard-coded private entity IDs, external JavaScript resources, YAML edits or automation changes.
- Built-in SVG icon, DE/EN UX, theme/fullscreen and built-in Home Assistant entity detail controls remain available. The bundle includes all dashboard JavaScript and is mirrored between standalone and App-managed integrations.
- Legacy Jarvis dashboards and automation references are left unchanged for a gradual, testable migration.


## 0.3.28 — reconcile Wyoming roles at final Supervisor write
- Fix duplicate CPU/GPU Wyoming STT validation that could still fail after a confirmed JSON import: the Supervisor App options are re-read inside the last write function, so role reconciliation must also happen there, on the freshest values.
- Preserve the imported GPU/Proxmox role; remove only its exact duplicate in the opposite role. Unrelated and genuinely separate CPU/GPU STT entities remain unchanged; manual settings still reject duplicate assignments.
- Show pre-existing role cleanup in the import confirmation preview, add actionable guidance, and test configurations that change between preview and persistence.


## 0.3.27 — automatically resolve conflicting CPU/GPU Wyoming mappings
- JSON import assigns the verified Wyoming STT entity to the role of the imported worker (GPU) or speech CT (CPU). If an old opposite-role field points to that exact same entity, TAFA clears only that stale field; distinct providers remain intact.
- Validate the repaired proposed options before HA configuration, even if the current saved options have a conflicting CPU/GPU STT pair. This also applies to deferred HA entity resolution and import resume after HA Core restarts.
- Integration 0.4.13 no longer picks the explicitly selected GPU Wyoming as CPU merely because it is the only provider; initial migration does not resurrect a CPU alias for the GPU.
- TAFA Lokal external Proxmox setup does not substitute GPU Whisper as its CPU fallback provider.


## 0.3.26 — recover stale Wyoming mappings even when HA still runs old code
- Compatibility retry for HA Core processes still running integration 0.4.11: when the backend reports exactly "Previously mapped integration missing; review first", TAFA retries the approved manifest after dropping only the stale recorded mapping(s).
- Never retry for connectivity errors, invalid JSON, missing backend or other provisioning failures; keep existing unrelated HA entries untouched.
- On success, the importer saves the newly returned Wyoming/Ollama entry IDs so the next import is clean. The installed integration 0.4.12 still provides the permanent fix; HA Core restart is recommended to load that version.


## 0.3.25 — recover deleted Wyoming and explain JSON setup errors
- Re-importing a previously approved GPU/Proxmox JSON now recreates a Wyoming integration that was explicitly deleted in Home Assistant; a stale mapped config-entry ID no longer blocks provisioning.
- Also recover deleted previously linked Ollama integration entries when an enabled server is reachable; never overwrite or delete unrelated integrations.
- Display bounded Home Assistant provisioning error details (for example, Wyoming cannot_connect) instead of only provision_failed, so connection issues can be diagnosed without server logs.
- Keep the same private manifest validation and device-ID mapping; no worker JSON update required.


## 0.3.24 — import-first setup, resumable HA provisioning and Android-brand UI
- Fresh installations start in setup mode without loading or downloading local CPU speech models. Existing installs keep their saved local/external source; importing GPU JSON enables CPU fallback, while Proxmox JSON selects external speech.
- Administrator-approved JSON import provisions Wyoming/Ollama when possible. If HA Core needs to load the newly staged custom integration, the approved import is queued and can optionally trigger an explicitly authorized Core restart; provisioning and delayed entity mapping resume afterwards.
- TAFA Lokal is created when its Assist entities are available, and the Control Center shows an actual read-only readiness check and links to HA voice assistant selection. No default assistant is changed.
- Control Center and HA Sprachzentrale both display the original teal/mint Android launcher vector as a shared SVG asset. No Android binary modifications.


## 0.3.23 — JSON worker and speech CT setup import
- Add a compact JSON file/paste wizard to Settings: preview first, explicitly confirm changes, and store a stable worker/CT identity for future IP reimport.
- Provision Home Assistant Wyoming and optional Ollama through a separate admin-only TAFA backend command; preserve unrelated integration entries and existing Assist pipelines. Never auto-download an Ollama model.
- Apply imported IPs and discovered STT/conversation entity IDs to Supervisor's existing App options, without creating a parallel settings store. A Home Assistant Core restart may be needed after installing the new backend.
- Worker 2.2.4 exports `tafa-worker.json`; Proxmox installer exports `tafa-speech.json` with the same schema.


## 0.3.22 — redesigned Control Center with clear tabs and refreshed colors
- Redesigned the admin-only Control Center with four accessible responsive tabs: Overview, Settings, Connections, Maintenance & help, replacing the long scrolling page.
- New restrained slate/navy/teal palette, light/dark modes, compact status dashboard, distinct endpoint cards, keyboard-accessible navigation and reduced-motion support.
- Preserve settings form contents when switching tabs, retain the selected tab after submitting forms and when switching languages; keep all content usable without JavaScript. Local CSS and JS use a restrictive same-origin content security policy.
- Existing App options, GPU worker, Home Assistant integration, Android Bridge and speech routing remain unchanged.


## 0.3.21 — endpoint-aware setup diagnostics
- Show safe read-only connection status beside configured private Piper, Qwen, MP3 and GPU-Whisper TCP addresses; do not confuse an open Wyoming port with successful GPU transcription.
- Display the last actual Home Assistant STT router backend (GPU versus CPU) when available; show an optional GPU Whisper host suggestion derived from the configured private Qwen IP.
- Explain that Ollama URL belongs in HA Devices & services while TAFA only selects its conversation entity. Public HTTPS audio links are never probed by the App.
- Existing Supervisor option storage, integration and Android application unchanged.

## 0.3.20 — one guided Control Center settings page
- TAFA Control Center now provides one bilingual settings form for speech mode, Piper/Whisper, GPU Qwen, Ollama agent, speech routing, Alexa and optional advanced mappings. The previous separate Wyoming picker becomes part of this page.
- Saving writes only validated changes to the existing Supervisor-managed App options; no second configuration store or changes to user Assist pipelines. Restart TAFA to apply. The native Home Assistant App Configuration stays as an advanced recovery editor.
- All fields are checked server-side, rendered with HTML escaping, and protected by Ingress authorization and CSRF. Add integration tests for settings preservation and validation.
- HA integration, GPU Worker and Android Device Bridge unchanged.

## 0.3.19 — Wyoming picker Docker startup hotfix
- Bundle `wyoming_picker.py` so the TAFA App does not crash with `ModuleNotFoundError` on startup after 0.3.18.
- Check the import during the container build and test that all local Python server imports are copied into the image.
- Existing configuration, HA integration 0.4.9, GPU Worker and Android Device Bridge unchanged.

## 0.3.18 — live Wyoming STT dropdowns in the Control Center

- New admin-only **TAFA Control Center → Automatically discover Wyoming STT** panel lists currently registered enabled `stt.*` entities directly from Home Assistant. Explicitly assign the CPU Proxmox and GPU Windows Whisper roles via dropdown instead of typing IDs.
- Save persists the selected distinct entity IDs in the Supervisor-managed TAFA App options without changing unrelated options; restart the App once to synchronize the HA routing. Disabled, stale, unregistered and non-Wyoming entries cannot be selected for a new mapping.
- Displays a clear missing-Wyoming explanation and setup link. Built-in HA Apps Configuration keeps its existing backward-compatible string fields because its static schema cannot dynamically populate choices.
- The GPU Worker 2.2.2 connection TXT documents the companion Wyoming, Ollama and TAFA setup steps; no existing Android or HA service endpoints change.

## 0.3.17 — first Ollama question no longer blocked
- Fix TAFA conversation router incorrectly rejecting Home Assistant ConversationEntity state `unknown` (the normal state before its first message). The first voice question now reaches the selected Ollama agent.
- Hardware profile `cpu` selects Piper TTS and must not independently disable an otherwise configured Ollama text agent.
- A missing/self-referencing agent and `unavailable` state continue to report setup/unavailability; no silent network probing or automatic model downloads.
- App 0.3.17 bundles integration 0.4.9; Android Device Bridge APK remains unchanged. Tested with isolated availability regressions.



## 0.3.16 — complete native Assist pipeline readiness for Proxmox users
- External Proxmox mode no longer reports `external_ready` when the `TAFA Lokal` Assist pipeline is missing; it retries configuration after Wyoming STT/entities become available (with automatic selection of a single Wyoming STT provider).
- Existing `TAFA Lokal` pipeline is preserved; an incomplete STT/conversation/TTS configuration shows `pipeline_needs_review` rather than false success.
- Under TAFA → Devices → Voice test, the setup checks the full Assist pipeline and guides enabling the optional native Android 1.0.1 capture mode (DE/EN).
- App 0.3.16 / integration 0.4.8; Android APK signing/version unchanged by this Home Assistant change.



## 0.3.15 — Audio-only device self-test works from private HTTP
- TAFA → Devices → Voice test now offers **Test speech output** with editable phrase; generate via the selected HA TTS engine (Qwen/Piper), queue to the selected authenticated tablet room, and display player-confirmed progress.
- Does not require browser microphone or HTTPS, so LAN HTTP setups can verify the full TTS-to-Android playback path after first installation.
- Full Speak once/Whisper microphone test requires trusted HTTPS. Hide its controls on insecure HTTP and show a clear explanation instead of a misleading error.
- No Android update, credentials, Home Assistant helper entities or network exposure changes.



## 0.3.14 — First-run speech and tablet playback self-test
- Built-in **TAFA → Devices → Speak once** guided microphone test reuses the user's proven room Assist implementation: browser microphone → Whisper STT → conversation → Qwen/Piper TTS → paired Android/Bluetooth audio player.
- Automatically choose TAFA Lokal when configured, allow selection of another complete STT+TTS pipeline, and show actionable errors for missing pipelines, insecure microphone origins and offline room players.
- An HA administrator may test a specifically paired tablet via a scoped room-audio API; non-admin accounts test their own room. No new HA helper entities, tokens or Android APK updates.
- Recording stops when closing/leaving the test. Full physical HA/tablet verification remains required before stable release.


## 0.3.13 — Device audio pairing in the TAFA Devices page
- Administrators can choose a non-admin HA user, assign or update an audio room, and see online/ready status for each registered tablet without developer tools or YAML.
- Each room has a separate opt-in camera permission toggle in TAFA → Devices. Camera uploads remain off by default, must be started on the tablet, and use the room account rather than an administrator token. Disabling permission revokes and clears buffered frames.
- Existing room connections and quiet-hours settings are preserved when saving the same mapping. An ownership transfer or user reassignment requires explicit administrator confirmation; never transmit tokens through the dashboard.
- Admin-protected room management API; Android Device Bridge 1.0.0 unchanged. Restart HA after updating the bundled component; new App version is 0.3.13 / integration 0.4.5.
- Confirm end-to-end on a physical HA OS and tablet before promoting to stable.

### Included Alexa Devices MP3 setup clarification
- The DE/EN description for **Alexa rooms (JSON)** explicitly recommends the **Speak** Notify entity (`notify.…_sprechen`) for Qwen MP3 playback with Alexa Devices. The **Announce** entity can play a chime without the MP3.
- Add tested example mappings and chime-without-voice troubleshooting to both setup guides and App documentation. No runtime behavior, API or existing room mappings are changed.

## 0.3.12 — Single-source App configuration
- Consolidate CPU Wyoming STT, GPU, LLM, Alexa mapping, data sources, reminders and audio preferences under **Apps → TAFA → Configuration**.
- Apply App settings automatically to existing App-owned HA integrations via authenticated Supervisor-to-HA WebSocket; no customer API tokens.
- Preserve legacy advanced settings during the first migration; subsequent App settings are authoritative. A lone Wyoming STT entity can be auto-selected.
- The Devices & services option and reconfiguration screens redirect App-managed installations rather than offering conflicting fields. Marketplace-only users retain the classic configuration flow.
- Production configurations and existing Assist pipelines are not deleted or replaced. Restart Home Assistant after the managed backend update.



## 0.3.11 — Central App setup, service diagnostics and model cleanup
- App Configuration now offers named DE/EN settings for Proxmox Piper, Qwen GPU, automatic Piper fallback, voice variant, sound profile and Alexa MP3/HTTPS.
- The built-in Ingress Control Center checks Qwen, Piper and MP3 health with bounded private-LAN requests, and shows the expected voice route; no audio is generated by diagnostics.
- App-owned Piper/Whisper cache size is visible and deletable only when bundled speech is stopped via external mode, with explicit deletion confirmation.
- First-time HA integration setup uses the configured App values. Existing user-owned integrations are not silently overwritten.
- All extra TAFA worker API tokens remain disabled. Home Assistant Supervisor authorization remains in place.


## 0.3.10 — Existing Proxmox speech-server mode
- New App Configuration fields: `speech_mode=external` and `external_piper_base=http://PRIVATE-IP:5000`.
- In external mode, bundled Piper/Faster-Whisper processes and model downloads are skipped entirely; local is the unchanged default.
- Auto-configure the TAFA HA integration only after private Piper /health is ready. Require explicit Wyoming STT configuration in HA (port 10300) before creating an Assist pipeline; no silent STT endpoint substitution.
- Ingress displays external-mode readiness and no longer offers a retry for disabled local models; Windows GPU Worker and public MP3 HTTPS proxy remain separate.
- Added tests for private endpoints, invalid addresses, no local model startup and external onboarding.

## 0.3.9 — No additional service tokens on private LAN
- Removed GPU and MP3 generator API-token fields from the new Home Assistant integration.
- Supports token-free GPU Worker 2.2.1 and token-free LAN MP3 generator.
- Added Windows BAT helpers, connection-report TXT and token-free .env templates for the worker.
- Home Assistant authentication and the public MP3-only HTTPS proxy remain unchanged.
- Private GPU and generator ports MUST NOT be forwarded to the Internet. Existing configs preserved.


## 0.3.9 — Guided first-run setup (release candidate)
- Guided TAFA-local CPU, external Proxmox, Qwen GPU routing and optional Alexa MP3/HTTPS instructions in Control Center.
- HA Options split into Speech servers & GPU, Alexa announcements & HTTPS, and Data sources & reminders.
- Public integration panel links directly to TAFA settings, with bilingual setup documentation.
- Saved GPU/MP3 keys are retained when password fields are blank; the bundled CPU processes are not yet stopped by selecting external services.
- Integration updated to 0.4.3. Android Device Bridge and private dashboard unchanged.
- End-to-end HA OS hardware verification pending.


## 0.3.7 — Automatic Qwen/Piper voice routing as default
- New automatically created **TAFA Lokal** Assist pipelines select the unified Stream TTS provider instead of Piper-only.
- If Qwen is unavailable or not configured, Stream TTS falls back to Piper automatically.
- Qwen worker URL and API token must still be configured explicitly in the HA TAFA integration; no automatic scanning or exposure of private machines.
- Existing user-owned pipelines are not silently rewritten. Select **Tablet Assist Stream** as TTS engine in the existing TAFA Lokal pipeline to enable the router.
- Android Device Bridge and private dashboard remain untouched.


## 0.3.6 — CPU compatibility hotfix
- Fix failed updates on virtual CPUs without x86-64-v2: pin NumPy 1.26.4 instead of automatically selecting NumPy 2.5.5.
- Validate the resolved NumPy version and imports of Piper/Faster-Whisper during both amd64 and arm64 container builds.
- Run pip dependency checks and add a regression test for the CPU-safe NumPy pin.
- No changes to Device Bridge or the private dashboard.


## 0.3.5 — CPU speech startup repair
- Updated Piper to 1.8.0 and supplied missing Debian espeak-ng runtime/data.
- The Docker image now validates imports for both Piper and Faster-Whisper during builds.
- Ingress now distinguishes model download, model load, runtime errors and HA setup waiting for speech services.
- Add model-retry action and a full startup traceback in App logs, without logging speech or transcripts.
- Device Bridge 1.0.0 and private dashboards are unchanged.


## 0.3.4 — Release-candidate documentation correction
- Clarifies that unchanged Device Bridge 1.0.0 emits wake events only; a separate microphone-capable Assist client must capture the spoken question.
- Ingress guidance no longer asks users to select a pipeline inside Device Bridge.
- No Android/APK modifications.


## 0.3.3 — Release-candidate hardening
- Add Device Bridge configuration to the public TAFA sidebar (mute, wake words, room names).
- Add real HA Core integration checks for native relay, multiroom, camera and motion.
- Add mocked Core API and Ingress CSRF tests; supervise the CPU speech subprocess.
- Versioned backend integration 0.4.1; Android Device Bridge 1.0.0 unchanged.

 
## 0.3.2 — Unified backend release candidate
- One integrated Home Assistant component; CPU Piper and Faster-Whisper run inside the App container.
- Automatic Core config flow and TAFA Lokal pipeline creation, without replacing existing pipelines.
- Safe, checksum-verified managed upgrades with rollback copies; HACS and manual installs untouched.
- Administrator-only Ingress Control Center, model and HA setup status, bounded in-memory CPU speech APIs.
- Android Device Bridge and the private TAFA dashboard are unchanged.
- Clean HA OS and physical Android multiroom/audio tests are still required before a stable designation.

## 0.1.1 — Early developer preview
- Initial HA App bundle and guarded installation.

## 0.1.0 — Initial prototype
- HA Apps repository, Ingress setup page and public integration packaging.
