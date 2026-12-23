# Changelog

## 6.14.10 – 2026-12-23

### Fixed

- OpenCCU-Meldungen: Fällt die Quelle aus, ist der Zähler nicht verfügbar statt 0. Eine bekannte Meldung wird weiter gezählt.
- Wartung: 0 erscheint nur, wenn alle maßgeblichen Quellen bekannt sind. Ist etwas offen und eine Quelle fehlt, steht die Zahl als Mindestwert da („nicht alle Quellen bekannt“, Badge „2+“). Handy, Watch, Klingel, Kamera, Wandtaster und Fernbedienung zählen nur, wenn sie warnen.
- Sicherheitsstatus: Fehlen die Servicemeldungen, gilt „prüfen“ statt „sicher“. „Jetzt wichtig“ nennt fehlende OpenCCU-Meldungen, wenn sonst nichts anliegt.
- Lichtzahl: Fehlt sie, steht auf der Startseite „Licht unbekannt“ statt „NaN an“ oder „0 an“, auf den Raumkarten „Lichtstatus fehlt“ statt „Licht aus“.

## 6.14.9 – 2026-12-23

### Fixed

- Sicherheit (Startseite, Sicherheit, System): Grün erscheint nur beim Status „sicher“. Ohne Wert ist die Karte grau und zeigt „Status nicht verfügbar“.
- Wartung (Startseite, System): Ohne Wert grau mit „Status nicht verfügbar“ statt grün „System gepflegt“.
- Funkauslastung und Funkstörung: Ohne Messwert grau statt grün.
- OpenCCU-Meldungen (Sicherheit, System): Fällt die Quelle aus, steht dort „Meldungen nicht verfügbar“ statt grün „Keine Meldungen“. Ein bekannter Alarm wird auch dann genannt, wenn die Servicemeldungen fehlen.

## 6.14.8 – 2026-12-22

### Fixed

- Abwesenheit: Ein ausgefallener Fensterkontakt schaltet die Warnung nicht mehr ab. Ein bekannt offenes Fenster oder ein eingeschaltetes Licht wird weiter gemeldet (Fehler aus 6.14.7). Sind Öffnungen unbekannt und ist sonst nichts auffällig, bleibt die Warnung nicht verfügbar.
- Öffnungen: Der Zähler ist verfügbar, sobald eine Öffnung bekannt offen ist oder alle bekannt sind. 0 erscheint nur, wenn alle bekannt geschlossen sind. Fehlt ein Kontakt, steht die Zahl als Mindestwert da („mind. 1 offen“, „nicht alle Öffnungen bekannt“).
- „Jetzt wichtig“ und die Spalte „Fenster & Türen“ nennen fehlende Kontakte, statt nichts zu zeigen.

## 6.14.7 – 2026-12-21

### Fixed

- Sicherheit: Ein nicht verfügbarer Alarm- oder Öffnungswert gilt als „prüfen“, nicht als sicher. Die Öffnungszahl wird nicht verfügbar, solange eine überwachte Öffnung unbekannt ist. Hero und Sicherheitskacheln zeigen dann keinen grünen „alles zu“-Zustand.
- Wohnzimmer: Gute Nacht und Filmabend schließen die Rollläden nur, wenn Fenster und Tür bekannt und geschlossen sind. Eine offene Öffnung bleibt offen, auch wenn die andere unbekannt ist.
- Abwesenheit: Die Bad-Leuchtringe zählen nicht als vergessenes Licht. Die Lichtgruppe schaltet sie weiter mit aus.
- Wartung: Eine niedrige Homematic-Batterie steht im Text, nicht nur in der Zahl.

## 6.14.6 – 2026-12-21

### Fixed

- Bad: Beim Einschalten prüft Home Assistant die Leuchtringe nach 300 ms statt nach 1,5 s. Beim Ausschalten regelt er sofort auf 5 % in der Nacht oder aus am Tag. Eine einmalige Nachkontrolle fängt späte Rückmeldungen ab und korrigiert nur abweichende Ringe.

## 6.14.5 – 2026-12-21

### Changed

- Schlafzimmer: Ein langer Druck auf Taste 1 schließt beide Rollläden unabhängig vom Zustand der Fenstertür. Die Routinenansicht zeigt die geänderte Regel. Fährt bereits ein Rollladen, stoppt ein erneuter langer Druck auf eine der beiden Tasten weiterhin beide.

## 6.14.4 – 2026-12-21

### Fixed

- Bad: 1,5 Sekunden nach dem Einschalten prüft Home Assistant beide Leuchtringe einzeln und setzt nur bei Bedarf einmalig Rot mit voller Helligkeit. Nachtlicht und Direktverknüpfungen bleiben unverändert.

### Added

- Schlafzimmer: Langer Druck oben öffnet beide Rollläden, unten schließt sie nur bei sicher geschlossener Fenstertür. Fährt bereits einer, stoppen beide. Die Routinenansicht zeigt die zwei neuen Regeln und die aktualisierte Badregel.

## 6.14.3 – 2026-12-21

### Fixed

- Esszimmer-Wandtaster T1 kurz schaltet jetzt auch das Küchenlicht aus. Nach den Hue-Gruppen in Wohn- und Esszimmer schaltet die Routine beide Homematic-Lichter in Esszimmer und Küche aus, auch wenn Hue einen Fehler meldet. Die Routinenansicht nennt alle drei Räume.

## 6.14.2 – 2026-12-20

### Fixed

- Wandtaster Esszimmer: T3 kurz schließt die vier Rollläden (Küche und Wohnzimmer links, Mitte, rechts), T4 kurz öffnet sie. Fährt einer, stoppen weiter alle vier. Automations-IDs und Aliase unverändert.

## 6.14.1 – 2026-12-20

### Changed

- Routinen (Tablet/Desktop): „Letzter Start je Routine“ und „Verlauf“ in zwei gleich breiten Spalten statt einer halben Leerzeile.
- Fenster & Türen (Klima, Sicherheit): feste Überschrift und, wenn nichts offen ist, die Zeile „Alle Fenster und Türen geschlossen“ statt einer leeren Spalte.
- Startseite Tablet/Desktop: „Als Nächstes“ über die volle Breite mit vier gleich breiten Kacheln; „Jetzt wichtig“ als eigene volle Zeile; rechte Spalte mit Überschrift „Status“, damit sie oben bündig mit „Wohnbereiche“ beginnt.

## 6.14.0 – 2026-12-20

### Changed

- Routinen-Listen: feste Zeitspalte, Name und Regel einzeilig mit Auslassung (kein Überlappen mehr), Status-Chip in beiden Listen, kürzere Regel für das Bad-Nachtlicht. Startseite ohne Verwaltungs-Skripte, Überschrift „Letzte Routinen“ wie alle anderen Abschnitte.
- Zustandstexte einheitlich: Rollläden „Offen“, „Geschlossen“, „Teilweise offen“, Gruppen „3 geschlossen“; Fenster „Offen“, „Gekippt“, „Geschlossen“. Bad-Raumkarte „Nachtlicht oben/unten“.
- Raumkarten einheitlich: eine Statuszeile (Licht · Fenster) statt „Raumklima/Raumsteuerung“, gleiche Höhe im Raster, Tablet-Startseite als 2×2 (Badezimmer ergänzt), „Alle Räume“ als kompakte Kachel unter den Räumen.
- Klima: Kennzahlen als Zeile unter dem Kopf, Heizungen über die volle Breite (auf breiten Bildschirmen 3 + 2), Verlauf und offene Fenster darunter.
- Energie mit eigenem Blitz-Symbol, Seitenkopf niedriger (96 px), Einheiten überall mit geschütztem Leerzeichen. Gestaltungssystem mit Farben und Symbolen je Seite in `docs/design.md`.
- Ansichten in der Reihenfolge der unteren Navigation (Zuhause, Räume, Routinen, Klima, Medien, Kalender, Sicherheit, Energie, System); Pfade unverändert, Dateien umbenannt.

## 6.13.1 – 2026-12-20

### Fixed

- Routinen-Karten (Seite und Startseite) zeigten live „ButtonCardJSTemplateError“: Das Template deklarierte `html` neu, das button-card bereits als Parameter übergibt. Neuer Test `tests/test_button_card_js.py` kompiliert jedes `[[[ ]]]`-Template mit den Parametern von button-card und verbietet deren Neudeklaration.
- Dienste ohne Paket: Der Hinweis ist jetzt immer sichtbar und berechnet seinen Text selbst; vorher blendeten die Sichtbarkeitsbedingungen auf fehlende Sensoren auch ihn aus.
- Rollladen-Regler in allen Räumen im ruhigen Blau-Grau statt kräftigem Blau.

## 6.13.0 – 2026-12-20

### Changed

- Heizungs-Kacheln ohne überlappendes Modus-Badge.
- Bad: Hauptlicht (Schalter) und Nachtlicht (Leuchtringe, „Nachtlicht oben/unten“) getrennt, Hinweis „Nachtlicht automatisch“. Hue-Lampe und Hue-Gruppe nur sichtbar, solange das Hauptlicht an ist.
- Licht und Schalter in allen Räumen als kompakte Kacheln (Handy zwei Spalten): Tippen schaltet, Halten öffnet Helligkeit und Farbe, dezenter Helligkeitsbalken statt voller Schieberegler. Bestätigungen der Steckdosen gelten jetzt auch für Tipps auf das Symbol. Küchenlicht als Schalter-Kachel.
- Routinen als Zeitachse: Freigabe-Karte für den CCU-Ersatz, je Eintrag Symbol nach Art (Taster, Sonne, Skript), Raum und Regel, farbiger Status, relative Zeit mit Uhrzeit, Gruppen Heute/Gestern/Älter. Nie gestartete Einträge eingeklappt unter „Noch nie gestartet“. Startseite zeigt die letzten drei. Weiterhin ohne Aktionen auf den Einträgen.
- Dienste ohne optionales Paket: eine Hinweiskarte statt vier leerer Statuskarten. Energie: ein Hinweis statt zweier Platzhalter.
- Kalender: leere Einträge zeigen „Kein Eintrag“ nur einmal.
- Deutsche Zahlen überall mit Komma (Startseite, System, Sicherheit), Funkwerte als „Funkauslastung“ und „Funkstörung“, Ladezustand auf Deutsch.
- Tablet: Wohnbereiche im Zweierraster, mehr Abstand über der schwebenden Navigation.
- Startseite kürzer: Raumkarten ohne Deko-Symbol und Leerfläche, kompaktere Kalender- und Schnellzugriffskacheln, Sicherheit im Normalfall als eine Zeile („Kein Alarm · alles zu“).

## 6.12.0 – 2026-12-20

### Changed

- Bad: Beide Tasterleuchten bilden das Nachtlicht. Bei ausgeschaltetem Hauptlicht nachts beide 5 %, tagsüber beide aus. Keine Farbvorgabe oder normale Lichtsteuerung durch HA. Freigabe und Zustände werden nach der Wartezeit erneut geprüft.
- Neue Seite **Routinen** und Direktzugriff auf den Startseiten. Die acht CCU-Regeln und zwölf Skripte zeigen Status und letzten bekannten Start, die letzten zwölf Start-Ereignisse stehen im Verlauf. Keine Schaltaktionen in der Übersicht.
- Struktur: fünf wiederkehrende Kartenstile nach `shared/styles` verschoben. Beide Dashboards lösen vor und nach dem Schnitt identisch auf. Inventur und Prüfkriterien: `docs/dashboard-schnitt.md`.
- Gestaltung: Mindestschrift 12 px, Warn- und Fehlertöne aus dem Theme (Hell und Dunkel). Fehlende Werte auf System und Sicherheit zeigen „Nicht verfügbar“ statt Rohzuständen, Backup-Status auf Deutsch. Test `tests/test_design.py`.

## 6.11.1 – 2026-12-20

### Changed

- Esszimmer-Wandtaster T3/T4 kurz steuern vier Rollläden gemeinsam: `cover.kuche_kuche_rollade` und `cover.wohnzimmer_wohnzimmer_rollade_links`, `_mitte`, `_rechts` (bisher nur Mitte). Fährt mindestens einer, stoppen alle vier; sonst alle hoch (T3) bzw. runter (T4). Automations-IDs unverändert. Test `tests/test_ccu_ersatz.py`.
- README „Release-Pin“: Der Updater in `/config` muss für einen neuen Pin ersetzt werden (wget-Zeile mit Pin-Commit und SHA-256); ein Klick auf **Dashboard aktualisieren** installiert nur das bisher gepinnte Release.
- Update ohne Handarbeit: `update-ha.sh` liest das neueste GitHub-Release (API, nie `main`). Ist der Tag höher, wird dessen Asset `magguu-dashboard-update.sh` geladen, gegen die von GitHub veröffentlichte SHA-256 geprüft und nur dann gestartet. Downgrade, fehlende Prüfsumme oder eine andere Adresse bleiben beim bisherigen Pin. `tools/release-pin.sh` lädt diese Datei als Asset hoch. Ein letztes manuelles Kopieren bleibt für den Updater `v6.11.0` in `/config` nötig. Test: `validate.py` summiert alle curl-Aufrufe und verlangt die Prüfung vor dem Start.
- Version `6.11.1`.

## 6.11.0 – 2026-12-20

Release `v6.11.0`. Erstes Release, das **Dashboard aktualisieren** über den Update-Pin bekommt.

### Added

- CCU-Programme in Home Assistant: neues Paket `packages/magguu_ccu_ersatz.yaml` mit Automationen für die bisherigen 11 OpenCCU-Programme (Bad-Nachtlicht am Leuchtring, Kinderzimmer-Rollladen, Esszimmer-Wandtaster). Alle hinter `input_boolean.magguu_ccu_ersatz` (Standard aus), damit nichts doppelt schaltet. Karte **CCU-Programme** auf der System-Seite. Der Installer kopiert und sichert das Paket. Tasten-IDs in `docs/entities.md`. Anleitung im README. Test `tests/test_ccu_ersatz.py`, `tests/test-install.sh`. Nicht im echten Home Assistant geprüft.
- Bad-Leuchtringe als eine Automation mit Sollzustand statt der CCU-Programme 1–4: Bad-Licht an → beide Ringe rot 100 %; aus und Nacht (`sun.sun` unter dem Horizont) → unten rot 5 %, oben aus; aus und Tag → beide aus. Läuft bei Schalter, Sonne, HA-Start und Einschalten des CCU-Ersatz-Schalters; nach dem Ausschalten 1 s Wartezeit. Behebt, dass das alte Programm 2 morgens den falschen Ring ausschaltete. `sun.sun` in `docs/entities.md`. Test `tests/test_ccu_ersatz.py` (Sollzustandstabelle).
- Esszimmer-Wandtaster nach Marco: T1 kurz schaltet die Hue-Räume Wohnzimmer und Esszimmer (`light.wohnzimmer_wohnzimmer`, `light.esszimmer_esszimmer`) und `switch.esszimmer_esszimmer_licht` aus; T2 kurz schaltet beide Hue-Räume auf 100 %, T2 lang auf 50 % (bisher nur Licht Fenster). T3/T4 unverändert.
- Version `6.11.0`. `update-ha.sh` ist auf das Release-Asset `magguu-dashboard-6.11.0.tar.gz` gepinnt (Commit nach dem Release, `tools/release-pin.sh v6.11.0`).

### Changed

- Update an Release gebunden: **Dashboard aktualisieren** lädt nicht mehr `main`, sondern das gepinnte Asset `magguu-dashboard-6.10.4.tar.gz` von Release `v6.10.4` (Commit `002f170`) und installiert es nur bei passender SHA-256. Der gepinnte Updater in `/config` bleibt nach der Installation erhalten. Neues Werkzeug `tools/release-pin.sh` (Asset bauen, einmalig hochladen, Pin schreiben; `--check`). Ablauf und Rückfallweg in `README.md`. `validate.py` verlangt Pin, Prüfsumme vor dem Entpacken und Wiederherstellung des Updaters. Tests `tests/test_update_hint.py`, `tests/test-install.sh` (falsche Prüfsumme installiert nichts, Updater bleibt).
- Update-Hinweis: vergleicht den installierten Commit mit dem neuesten Release (`releases/latest`, `target_commitish`) statt mit `main`. Text „Neues Release“ / „aktuell mit Release“. Entitäts-ID `sensor.magguu_dashboard_main_commit` unverändert.
- Entitätsprüfung: `states()`, `is_state()`, `is_state_attr()` und `state_attr()` zählen wie `entity:`. `input_text` ebenfalls. Ein Tippfehler in diesen Aufrufen fällt lokal auf. Test `tests/test_validate.py`.
- Update-Status: Ein Home-Assistant-Neustart mitten im Lauf setzt „Aktualisierung läuft“ auf „Fehlgeschlagen“. Steht der Status woanders, bleibt er. `validate.py` verlangt die Automation. Test `tests/test_update_hint.py`.
- Ein lokales Gate `tools/check.sh`, aufgerufen von `.githooks/pre-push`. Es enthält zusätzlich den Installer-Test und `tools/drift-check.sh`, die bisher nur in der CI liefen. Test `tests/test_local_gate.py`.
- Recherchestand Home Assistant **2026.12.2** (2026-12-10), kein Kompatibilitäts-Claim. Abgleich `tools/ha-release-check.py`. Addon-Stand in den Kurzregeln: **v12.1.10**. Forever-Optional ist 7, ohne HandyNotes und MapNotes. MapNotes ist nicht Teil der Forever-QoL.

- Docs: `AGENTS.md` und `MEMORY.md` auf die geltenden Regeln gekürzt; der vollständige bisherige Text liegt bytegleich in `docs/AGENTS-ARCHIVE.md` und `docs/MEMORY-ARCHIVE.md`. `tools/drift-check.sh` nimmt die AGENTS-Archivkopie vom Namens-Check aus, damit die Historie bytegleich bleiben kann.

- „Nicht erreichbar“ hat eine Quelle: `sensor.magguu_nicht_verfuegbar` zählt genau die Geräte, die die Liste auf der System-Seite zeigt (Attribut `entity_ids`, Liste per auto-entities-`template`), damit Wartung, Navbar-Badge, „Jetzt wichtig“ und Liste übereinstimmen. Wetter und `unknown` zählen nicht mehr mit; Text „Gerät(e) nicht erreichbar“.

- Home „Als Nächstes“: die vier Kalenderkarten (Arbeit, Abfuhr, Privat, Termine) stehen einmal in `dashboard/magguu-dashboard/shared/cards/next-events/` statt doppelt in den Mobile- und Tablet-Hüllen; aufgelöstes Dashboard-YAML byte-identisch (Vergleich vorher/nachher).

- Update-Zeitlimit: Der Download in `update-ha.sh` bleibt sicher unter HAs 60-s-Grenze für `shell_command` (`--max-time 20`, 1 Retry, schlimmster Fall 42 s); das Script „Dashboard aktualisieren“ endet bei Zeitlimit oder fehlender Antwort mit „Fehlgeschlagen“ und einer Benachrichtigung statt dauerhaft „Aktualisierung läuft“. `validate.py` erzwingt Zeitbudget und Fehlerpfad (`validate_update_script`); Tests in `tests/test_update_hint.py` und `tests/test-install.sh`.

- `validate.py`: Altlast layout-card entfernt – `custom:grid-layout` ist weder erlaubter View-Typ noch erlaubte Karte, der View-Schlüssel `layout` und die nur für grid-layout-Hüllen geltende Prüfung `validate_view_shell_tokens` entfallen (kein View nutzt das seit der Sections-Umstellung). Tests angepasst: ein grid-layout-View wird jetzt abgelehnt.

- `docs/optional/magguu_dienste.yaml`: Die beiden GitHub-Abfragen „letzter Deploy“ (MagguuBot, MagguuUI-Website, beide öffentlich) laufen ohne Token; das Secret `github_status_auth` entfällt (kann aus `secrets.yaml` entfernt und der Token widerrufen werden). Test `tests/test_optional_dienste.py`.

- `renovate.json` aufgeräumt: tote npm-Regeln entfernt (kein package.json im Repo), pip-Regel nur noch für `pip-compile` (`pip_requirements` ist abgeschaltet), Gruppe `npm 0.x minor` → `0.x minor` (gilt für alle Manager, heute nur zizmor-action; weiter ohne Automerge). Geprüft mit `renovate-config-validator --strict` (renovate 44.234.1).

- CI `validate.yml`: `timeout-minutes` (yaml 15, updater 10) und `concurrency` pro Ref (nur überholte PR-Läufe werden abgebrochen; Pushes auf main und der Wochenlauf laufen immer zu Ende). Pflicht-Check-Namen `yaml`/`updater` unverändert.

- Docs-Drift: README nennt keine veraltete „V6.4-Basis“ mehr (Versionsquelle bleibt `VERSION`), Layout Card aus den Voraussetzungen entfernt (seit der Sections-Umstellung nicht mehr genutzt; validate.py lässt `custom:layout-card` ohnehin nicht zu); TASKS: Installations- und Updatetest abgehakt (automatisiert in `tests/test-install.sh` / CI-Job `updater`).

- Docs: aktuelle stabile Home-Assistant-Versionsangabe in MEMORY.md auf **2026.11.1** (Release 2026-11-09; Frontend `20261028.5`). Kein Kompatibilitäts-Claim.

- Docs: hard-refactor inventur 2026-11-09 — no Dashboard cut (validate.py under LOC trigger); ROI backlog refreshed.

- Action-Pins einzeilig mit verifiziertem Tag (`@<sha> # vX.Y.Z`, 12 von 14 korrigiert); Rulesets für main (kein Force-Push/Löschen; Pflicht-Checks mit Admin-Bypass) und `v*`-Tags nur für Admins; tote h3/satori-Renovate-Regeln entfernt.
- GitHub-Repo-Einstellung „Require actions to be pinned to a full-length commit SHA“ eingeschaltet (2026-11-02); alle externen Actions waren bereits auf volle SHAs gepinnt, Renovate pinnt weiter per `helpers:pinGitHubActionDigests`.
- `SECURITY.md`: Hinweise zu Erstreaktion (7 Tage) und koordinierter Offenlegung (nach Fix, spätestens 90 Tage) ergänzt, damit Scorecard „Security-Policy“ volle Punktzahl bekommt. Meldeweg unverändert.
- Docs-Drift: Repository-Variable `DOCS_DRIFT_MODE=warn` gesetzt (Marco, 2026-10-26); manueller Lauf grün, kein Issue.
- Docs-Drift: `tools/docs-sync.py` + `.github/docs-sync.txt` (Pfade in README/AGENTS/TASKS/`docs/design.md` müssen existieren), zusätzlich `TASKS.md`/`docs/design.md` und Regel „kein npm“ in `.github/docs-drift-rules.txt`, `docs-drift.yml` mit Modi `issue` (Standard, dedupliziertes Issue mit Label) / `warn` / `fail` über `DOCS_DRIFT_MODE`, beide Skripte im Pre-push-Hook, `tests/test_docs_sync.py`. `validate.py` und `drift-check.sh` bleiben unverändert zuständig (Version, Entitäten, Namen).
- Renovate: Sperr-Regeln `@types/node <25` und `typescript <7` entfernt (Marco hat die Majors am 2026-10-26 freigegeben; dieses Repo hat kein package.json, die Majors werden im Bot umgesetzt); Docs-Drift-Regeln für TS 7 / @types/node 26 entfernt. Majors werden weiter nie automerged; h3/satori-Regeln (Website) bleiben.
- Laufzeitlimits (Marco-Regel 2026-10-25): neues `tools/run-limited.sh <sek> <befehl…>` (hartes Limit per `setsid timeout -k 5 -s KILL`, `nice -n 19`, `ionice -c3`, räumt Kindprozesse per Session ab; Test `tests/test_run_limited.py`); `.githooks/pre-push` läuft darüber.

- `quality.yml`: `paths-ignore: ['**/*.md']` entfernt, damit `tools/drift-check.sh` auch bei reinen Doku-Änderungen läuft. `magguu-drift.py` bewusst nicht übernommen (siehe MEMORY).

- Renovate: `helpers:pinGitHubActionDigests` ergänzt; satori-Sperre von `~0.41.0` auf `<0.48` aktualisiert (>=0.48 gesperrt); h3/TS/@types/node-Sperren unverändert.

- `issue-route.yml`: Issues werden bei opened/assigned per Titel-Stichwort gelabelt (bug, security, dependencies, documentation); unklare Issues lösen höchstens einen JSON-Aufruf an den Escalation-Webhook aus (ohne Body, nur https, idempotent, Marker-Label `needs-triage`). Minimale Rechte, keine Drittanbieter-Actions.

- Renovate: Automerge jetzt als PR (`automergeType: pr`, ohne Platform-Automerge; Renovate wartet auf alle Checks), nur patch/pin/digest und stabile (nicht 0.x) minor, 0.x-minor und Majors manuell, Gruppen nur non-major, `internalChecksFilter: strict`, 3 Tage Release-Alter auch für github-actions minor/patch und pip; `fileMatch` → `managerFilePatterns`. Gesperrte Majors unverändert.

- CI-Fehleralarm, Redaction verschärft: Log-Zeilen werden vor dem Versand auch von nackten Tokens (`ghp_`/`gho_`/`ghs_`/`github_pat_`), JWTs, URLs, Bearer-Werten und langen Hex/Base64-Strings bereinigt (nicht nur per Keyword-Zeile); Test `tests/test_ci_alarm_redact.py` führt die echte Funktion mit Fake-Werten aus.
- CI-Fehleralarm (nur Actions, kein Dashboard-Code): wiederverwendbarer Workflow `.github/workflows/ci-alarm.yml`, aufgerufen von `validate` und `quality` (nur Push auf main, nur bei `failure()`). Sendet Repo, Workflow, SHA, Run-URL und die letzten ~20 geschwärzten Logzeilen als JSON an das Repo-Secret `ESCALATION_WEBHOOK_URL` (`Authorization: Bearer` aus `ESCALATION_BEARER`, nur per env, nie ausgegeben). Leeres Secret oder kein https = stilles Überspringen, `continue-on-error`, 10 s Timeout, kein Alarm bei Re-Runs, `Idempotency-Key` = sha256(repo|workflow|sha).

## 6.10.4-dev – 2026-10-25

Code-Review-Nachbesserung zur Ungesehene-Medien-Karte (Rollback-Branch `rollback/pre-reviewfix-fe40542`, kein Tag). Nur offline validiert und gerendert, nicht im echten HA gesehen:

- CI: `jinja2` (3.1.6) und `markupsafe` (3.0.4) stehen jetzt gehasht in `requirements-dev.in`/`.txt`; der bestehende `pip install --require-hashes --no-deps`-Schritt in `validate.yml` installiert sie, die Render-Tests laufen damit in der CI statt übersprungen zu werden (Workflow und Actions-Pins unverändert).
- Karte: `as_timestamp` immer mit Default (fehlendes/ungültiges `generatedAt` oder `lastPlayedAt` → „Stand unbekannt“/„letzte Sicht: unbekannt“ statt Template-Fehler); Bibliotheksname wird wie der Titel von Markdown-/HTML-Zeichen bereinigt; falsches/fehlendes Attribut oder Items → „Keine Daten“/leere Liste, höchstens 25 Zeilen; neuer Hinweis, wenn der Bot die Liste wegen der Attribut-Größe gekürzt hat (`clipped`).
- Der Bot begrenzt den Bericht auf 6000 Byte, damit der HA-Recorder die Sensor-Attribute (Grenze 16 KB gesamt) weiter speichert.
- Tests: neue Render-Tests (ungültige/fehlende Zeitstempel, Bibliotheksname, kaputtes Attribut, Obergrenze 25, `clipped`); der Test-`as_timestamp` verhält sich wie HA (ohne Default → Fehler), damit ein fehlender Default rot wird.
- Version `6.10.4-dev` (`VERSION` + `magguu_dashboard_version`).

## 6.10.3-dev – 2026-10-25

Bericht über ungesehene Plex-Medien (Rollback-Branch `rollback/pre-unseen-card-4c7fe5f`, kein Tag). Nur offline validiert und gerendert, nicht im echten HA gesehen:

- Dienste-Seite: neue Admin-Karte „Ungesehene Medien (Bericht)“ mit dem deutlichen Hinweis „Nur Bericht – nichts wird gelöscht“: Top 25 nach Größe mit Bibliothek und letzter Sicht („nie“ = nicht im Tautulli-Verlauf). Rein lesend, kein Löschpfad.
- Admin-Gate wie beim Update-Script: Die Liste öffnet sich nur über `script.magguu_ungesehen_bericht_anzeigen` (erster Schritt admin-only `homeassistant.reload_custom_templates`, Nicht-Admins bekommen Unauthorized) für 5 Minuten über `input_boolean.magguu_ungesehen_bericht_offen` (nach HA-Neustart zu).
- `docs/optional/magguu_dienste.yaml`: `sensor.magguu_bot_status` übernimmt das neue Attribut `unseen` aus `GET /api/status` (gleicher Bearer-Weg, kein neuer Endpoint). Fehlt es (älterer Bot, Bericht aus), zeigt die Karte „Keine Daten“.
- Version `6.10.3-dev` (`VERSION` + `magguu_dashboard_version`).

## 6.10.2-dev – 2026-10-25

FAQ-Nutzung vom MagguuBot (Rollback-Branch `rollback/pre-faqstats-6a105d4`, kein Tag). Nur offline validiert, nicht im echten HA gesehen:

- Dienste-Seite: neue Karte „FAQ-Nutzung“ (Bot-Webhooks-Abschnitt) zeigt die letzten 7 Tage: Abrufe gesamt, aufgeteilt nach /faq-Suche, Auswahl und Auto-Antwort, plus Top-5-Fragen. Rein lesend, Titel werden von Markdown-Zeichen bereinigt.
- `docs/optional/magguu_dienste.yaml`: `sensor.magguu_bot_status` übernimmt das neue Attribut `faq` aus `GET /api/status` (gleicher Bearer-Weg, kein neuer Endpoint). Der Bot liefert dort nur Zähler, keine Nutzer-/Kanaldaten. Fehlt das Feld (älterer Bot), zeigt die Karte „Keine Daten“.
- Version `6.10.2-dev` (`VERSION` + `magguu_dashboard_version`).

## 6.10.1-dev – 2026-10-24

Hotfix zu 6.10.0-dev (Rollback-Branch `rollback/pre-hotfix-a25fc4b`, kein Tag). Offline validiert, nicht im echten HA gesehen:

- `quick_v5` (button-card): der Default `|| '#9b8cff'` stand in einem YAML-Single-Quote-String, das innere `'` beendete ihn (Rest wurde stillschweigend Kommentar), das Template war abgeschnitten, Akzent-Hintergrund und Icon-Farbe der 19 quick_v5-Kacheln fielen weg. Jetzt Doppelquotes. Es gab genau 2 betroffene Stellen (`img_cell` background, `icon` color); alle YAML-Dateien wurden geparst, weitere kaputte Templates gibt es nicht
- `validate.py` prüft jetzt die GEPARSTEN Template-Strings: `[[[`/`]]]` müssen paarweise vorkommen, ein Template muss mit `]]]` enden; zusätzlich Meldung für `variables["x"]` und `hass?.states[…]`. Tests mit gutem/schlechtem Fall
- Dark-Theme: `secondary-text-color` `#989caf` → `#9da1b4` (4.55:1 auf dem Hero-Worst-Case); WCAG-Latte im Wetter-Test wieder 4.5 für beide Modi

## 6.10.0-dev – 2026-10-24

Fünfte Runde nach Marcos Live-Prüfung von 6.9.0-dev (Rollback-Branch `rollback/pre-round5-29338f2`, kein Tag). Alles nur offline validiert, nicht im echten HA gesehen:

- System Handy, „Bereiche & Erweiterungen“: die Kacheln brechen per Flex-Umbruch um (min. 150 px); die letzte Kachel (Energie) füllt die Zeile, bei sichtbarer Dienste-Kachel 2 + 2
- button-card-JS-Templates defensiv (Kaltstart-Fehler `ButtonCardJSTemplateError: Cannot read properties of undefined (reading 'accent')`): `variables?.x`, `states?.[…]`, `entity?.…`, Default-Hex für den Raumakzent; `validate.py` meldet ungeschützte Zugriffe in `[[[ … ]]]` (Tests mit gutem/schlechtem Beispiel)
- Kinderzimmer-Kamera (`camera.kinderzimmer_live_ansicht`): Bild nur noch bei `streaming`/`recording`, sonst eine kompakte Kachel („Tippen für die Live-Ansicht“ bzw. „Kamera nicht erreichbar“, Tipp öffnet more-info). Begründung in MEMORY.md: attribute-Bedingungen gibt es zwar, `entity_picture` ist bei Kameras aber immer gesetzt und erkennt den 500er nicht
- Theme-Test Wetter-Kachel: Kontrast über dem Hero-Verlauf (Glow über `mag-surface-strong`) statt über dem Seitenhintergrund, Alpha-Minimum 0.6 und Luminanz > 0.9 im Hell-Modus; lokaler Mutationstest mit Alpha 0.3/0.5 wird rot (nicht committet)

## 6.9.0-dev – 2026-10-24

Vierte Runde (kleine Politur) nach Marcos Live-Prüfung von 6.8.0-dev (Rollback-Branch `rollback/pre-round4-4b59979`, kein Tag; Reverts nur ab dem neuesten Commit rückwärts). Alles nur offline validiert, nicht im echten HA gesehen:

- Handy Sicherheit: die dreikachligen Reihen (Hausstatus, Vordereingang, Kinderzimmer) brechen per Flex-Umbruch um; die letzte Kachel füllt die Zeile (2 + 1 volle Breite) statt halbbreit allein; Mindestbreite 160 px (auf dem Tablet nicht mehr „Letzte Ak…“)
- System: Untertitel der Bereichs-Kacheln Medien/Energie brechen um (`multiline_secondary`) statt „Wiedergabe und S…“
- Tablet-Übersicht: HA legt Sections zeilenweise ins Raster, die eigene Section „Szenen & Modi“ landete deshalb unter den Räumen in Spalte 1. Sie liegt jetzt als Stack in der Schnellzugriff-Section (rechte Spalte, gleiche Zeile wie „Wohnbereiche“); `modes-compact.yaml` entfällt. Navbar-Bottom-Padding 86 → 112 px (Medien-Leiste 90 → 118), live waren nur ~7 px Abstand
- Hell-Modus: Wetter-Kachel im Hero nutzt das neue Theme-Token `mag-weather-surface` (hell: weiß, 72 %) statt des Overlay-Grautons; WCAG-Test deckt Text darauf ab. Küche: Raumkarte nutzt wie die anderen Räume das Standard-Label (Beschreibungs-Override entfernt); eine Farbhervorhebung von „Licht“ war in den Vollbild-Screenshots nicht nachweisbar (vermutlich Skalierungsartefakt)
- Kinderzimmer-Kamera (`camera.kinderzimmer_live_ansicht`): bei `unavailable`/`unknown` erscheint statt des kaputten Bildes (HTTP 500) eine Kachel „Kamera nicht erreichbar“. Gewählt, weil Conditions nur den Zustand prüfen können; `idle` ohne Bild lässt sich nicht erkennen (dann bleibt die Kamera sichtbar, Dokumentation in MEMORY.md)
- Konsolenfehler `this._layoutElement.setConfig is not a function` beim Kaltstart: Befund in MEMORY.md (stammt aus dem HA-Frontend `hui-view`, nicht aus layout-card; keine Config-Änderung nötig/möglich)
- Version `6.9.0-dev`; Tests jetzt 86

## 6.8.0-dev – 2026-10-24

Dritte Runde nach Buddys Prüfung von 6.7.0-dev im echten HA (Rollback-Branch `rollback/pre-round3-ce7de7a`, kein Tag; Reverts nur ab dem neuesten Commit rückwärts). Alles nur offline validiert (Unit-Tests, `validate.py`), nicht im echten HA gesehen:

- Übersicht: Raumkarten mit ungerader Kachelzahl enden mit einer vollbreiten Kachel statt einer leeren Zelle (Wohnzimmer Soundbar, Esszimmer Heizung, Küche, Schlafzimmer Heizung; Flur hat eine dynamische Anzahl). Auf dem Tablet liegt „Szenen & Modi“ (`shared/sections/modes-compact.yaml`, eine Spalte) in der freien rechten Spalte; die Räume-Seite nutzt weiter die zweispaltige `modes.yaml` als Füller (beide teilen `modes-cards.yaml`)
- Handy: Wetter-Karte kürzt lange Zustände, Kachel-Texte der button-card brechen um bzw. werden mit `min-width: 0`/Ellipsis begrenzt (Wettertitel, „5km run Decksteiner“), System-Untertitel gekürzt („Wiedergabe und Szenen“, „Verbrauch und Messquellen“)
- Sicherheit/System: verschachtelte Grid-Karten hatten Standardbreite 12 und füllten in 2-Spalten-Sections nur die Hälfte; jetzt `grid_options.columns: full`, die dreispaltigen Kachelreihen in Sicherheit passen sich per `auto-fit` (min. 140 px) an („Letzte A…“, „Lautstär…“ entfallen). Test sichert alle verschachtelten Grids ab
- Navbar-card: unten zentriert (`desktop.position: bottom`, floating) statt links neben dem Inhalt, und in der ersten Section aller Seiten inkl. der sechs Raumseiten (einheitlich)
- Dienste: bleibt optionale Unterseite (nicht in der Navbar, Link nur sichtbar, wenn das Paket `docs/optional/magguu_dienste.yaml` Sensoren liefert); Hero-Untertitel markiert sie als „Optional“. Begründung: ein View lässt sich nicht per Entitätszustand ausblenden, Löschen würde die Funktion verlieren
- System: „Nicht erreichbar“ ignoriert `light.badezimmer_licht_bad` und `light.sonstiges_festavia_string_lights` (optional/dauerhaft unavailable); Backup-Karte zeigt bei `unknown` „Noch kein Backup“
- Räume-Seite: Abschnitt „Szenen & Modi“ (`shared/sections/raeume.yaml`, Füller mit den Modi-Kacheln aus Runde 2) ist hier nachgetragen
- Doppelter `card_mod`-Schlüssel in `shared/rooms/schlafzimmer.yaml` entfernt (der zweite überschrieb den ersten still); `validate.py` lehnt doppelte YAML-Schlüssel jetzt ab (Merge-Keys/Anker erlaubt)
- Theme: Raumakzente (Hex wie `#ffd166`, ca. 1,5:1 auf Weiß) laufen im Hellmodus über `mag-room-accent-strength`/`-ink` (Mischung zum Text-Ton); Dunkelmodus unverändert (100 %). WCAG-Test prüft alle verwendeten Akzent-Hex in beiden Modi (≥ 4,5:1 auf Karte und Seite)
- Version `6.8.0-dev`; Tests jetzt 83

## 6.7.0-dev – 2026-10-24

Zweite Runde nach Marcos Prüfung im echten HA 2026.10.2 (Rollback-Branch `rollback/pre-round2-3528f6c`, kein Tag; Reverts nur ab dem neuesten Commit rückwärts):

- Alle neun Seiten (Home, Räume, Klima, System, Kalender, Sicherheit, Medien, Energie, Dienste) in Mobile und Tablet sind native `type: sections`-Views; die Inhalte liegen einmal in `dashboard/magguu-dashboard/shared/sections/` (Mobile `max_columns: 1`, Tablet `max_columns: 3`, `column_span` wird von HA automatisch auf die sichtbare Spaltenzahl begrenzt). `custom:grid-layout`/`layout-card` werden nicht mehr benutzt (Handy-Überlauf durch das Grid-Layout entfällt)
- Hero ist breit über alle Spalten (`grid_options.columns: full`), Navbar-card liegt als Karte in der ersten (immer sichtbaren) Section mit `grid_options` full/auto (feste Positionierung in Sections im echten HA ungetestet; Alternative wäre eine eigene Section am Ende)
- Karten mit `rows`-Standardhöhe (mushroom-template, conditional, stack) bekommen `rows: auto`, damit nichts bei 56 px abgeschnitten wird; `validate.py` erzwingt das
- Überschriften der Entities-/auto-entities-Karten (Updates, Batteriewarnungen, Nicht erreichbar, Klingel-Lautstärke) nutzen per card_mod die Schrift der Heading-Karten; Szenen-Untertitel gekürzt, `quick_v5`-Labels brechen um, Telefonnamen kürzer
- Fehlende Entities blenden sich aus statt Fehler zu zeigen: `calendar.erinnerungen`, Dienste-Link/-Karten, Bad-Licht, Festavia, „Tür öffnen“, Lichterkette (Conditions/`visibility`, kein Konsolenfehler); leere Zellen mit Füllkarten (Modi) geschlossen
- Theme: `modes.light` ergänzt (helle Palette, dieselben `mag-*`-Tokens); `modes.dark` optisch unverändert. Fest verdrahtete dunkle Flächen/Pill-Farben in den button-card-Templates laufen jetzt über Tokens (`mag-surface-strong`, `mag-overlay`, `mag-overlay-border`, `mag-hero-glow`, `mag-accent-*`). WCAG-AA per Rechnung (`tests/test_theme.py`: Text ≥ 4,5:1, Akzente ≥ 4,5:1, Zustandsfarben ≥ 3:1, Dark/Light-Parität)
- Tile-Features (Helligkeit, Rollladen-Position, Zieltemperatur) per Test abgesichert; Heizungen auf der Klima-Seite mit Zieltemperatur-Feature
- Version `6.7.0-dev`; README-Version wird von `validate.py` geprüft; Tests jetzt 70

## 6.6.0-dev – 2026-10-24

- Überholung auf den Stand Home Assistant 2026.10 (kleine Commits, Reverts nur ab dem neuesten rückwärts; Rollback-Branch `rollback/pre-overhaul-fcf36c1`, kein Tag):
  - `validate.py` prüft offline die Dashboard- und Theme-Struktur (View-/Section-Schlüssel, eindeutige View-Pfade, Navigationsziele, Theme-Name und `modes`, Tile-Features, Heading-Karten, erlaubte Kartentypen, `column_span`, definierte `--mag-*`-Tokens); 18 neue Unit-Tests (`tests/test_dashboard_schema.py`), insgesamt 55
  - Theme „Magguu Midnight“ nutzt `modes.dark` (Standard-Dark als Basis, sonst unveränderte `mag-*`-Tokens); `mag-accent-danger` und `mag-accent-media` ergänzt (waren nur als Fallback verwendet) – Optik im echten HA ungetestet
  - 40 `custom:mushroom-title-card` durch native Heading-Karten ersetzt (Titel + Untertitel als zwei Heading-Karten); Mushroom-Titelkarte nicht mehr erlaubt
  - Die sechs Raumdetailseiten (Mobile + Tablet gemeinsam) nutzen native Sections (`max_columns: 2`, Hero über zwei Spalten, eine Section je Bereich); Entitäten, Bestätigungsdialoge und Funktionen unverändert, Layout im echten HA ungetestet. Kehrt die frühere Umstellung Sections → `custom:grid-layout` nur für diese Seiten bewusst um
  - Version `6.6.0-dev` (`VERSION` + Package-Sensor)
- Update: „Dashboard aktualisieren“ ausführen, HA neu laden bzw. Browser/App neu laden (Theme neu laden)

## 6.5.0-dev – 2026-10-24

- Neu: Die System-Seite zeigt unter „Dashboard-Version“ die installierte Version samt Commit-SHA (7 Zeichen) und einen Update-Hinweis (aktuell / neuer Stand auf main / unbekannt). Der Installer (`update-ha.sh`, `install.sh`) stempelt die SHA in `sensor.magguu_dashboard_commit`; `sensor.magguu_dashboard_main_commit` fragt höchstens stündlich die öffentliche GitHub-API ab (ohne Token/Secret, bei Fehlern „unbekannt“ statt Fehlermeldungen). Nach einem erfolgreichen Update lädt das Script die Template-Sensoren neu und aktualisiert den main-Commit. `validate.py` erzwingt den Aufbau (feste URL, keine Secrets, mindestens 3600 s Intervall, SHA-Format, Fallbacks)
- Version auf `6.5.0-dev` angehoben (`VERSION`, Package-Sensor, Test); `validate.py` prüft das Format `X.Y.Z[-dev]`
- Updater: Download nur per HTTPS (`--proto`/`--proto-redir =https`) und mit Zeitlimit (`--max-time 120`, `--retry-max-time 300`), damit ein Lauf die 10-min-Sperrgrenze nicht erreicht; `validate.py` erzwingt das
- Sicherheit (seit 6.4.0-dev, siehe unten): HTML-Escaping in button-card-Templates, Admin-Gate für „Dashboard aktualisieren“, gehärteter `shell_command` + Updater, Update-Sperre + Backup-Rotation, zizmor-Workflow, shellcheck-Fixes (SC1007, SC2317)
- Updater: Sperre gegen Parallelläufe (`flock`, sonst `mkdir`-Lock mit 10-min-Stale-Übernahme; zweiter Lauf endet mit Exit 0 ohne Wirkung) und Backup-Rotation (nur die 5 neuesten `magguu-dashboard-YYYYMMDD-HHMMSS`-Backups in `/config/backups/`, andere Dateien bleiben unberührt)
- Sicherheit: `shell_command.magguu_dashboard_update` bleibt ein fester Befehl ohne Templates; `update-ha.sh` liest keine Argumente/Umgebungsvariablen mehr (feste Pfade, festes Repo-Archiv). `validate.py` prüft beides
- Sicherheit: Kalendertitel, nicht parsebare Startzeiten und Wetter-/Sensor-States in button-card-Templates werden HTML-escaped (kein Markup aus Kalendern/Entities mehr; Darstellung für normalen Text unverändert)
- Sicherheit: „Dashboard aktualisieren“ nur noch für HA-Admins (erster Script-Schritt ist der admin-only Core-Service `homeassistant.reload_custom_templates`; Nicht-Admins scheitern mit Unauthorized, bevor etwas geändert wird)
- CI: beratender zizmor-Workflow (`.github/workflows/zizmor.yml`, blockiert nie, kein Required Check)
- Neue Unterseite „Magguu-Dienste“ (Mobile + Tablet über ein gemeinsames Include, Einstieg von System): Website-Status, MagguuBot-Uptime/Build, letzter Docker-Deploy (Bot + Website) und letzter Bot-Webhook je Quelle. REST-Sensoren als optionales Paket `docs/optional/magguu_dienste.yaml` (nur `!secret`, TODO in `docs/entities.md`); Website-`/api/status` steht noch aus, vorläufig `/api/health`
- Dependabot durch Renovate ersetzt (`renovate.json`: Montag, Europe/Berlin, Gruppen github-actions/pip, Automerge nur Minor/Patch nach grüner CI)
- Dependabot-Gruppen (github-actions, pip); AGENTS.md auf Stand 2026-10-12 (u. a. Whisper Messenger, übernimmt PR #7)

- Mobile-/Tablet-View-Shells: Navbar-Clearance und schmale max-width auf Theme-Tokens (--mag-space-navbar-clearance, --mag-content-max-width-narrow); Overview-Reststyles auf Surface/Border-Tokens; Validator sichert Shell-Token-Vertrag
- Home-Overview Mobile/Tablet: Layout-Abstände und max-width auf Theme-Tokens (--mag-space-page-*, --mag-content-max-width) mit denselben Fallbacks wie die übrigen Views
- Licht, Klima, Rollläden, Medien und Schalter nutzen HA-Tile-Cards statt Bubble/Mushroom-Spezialkarten (HA 2026.8 / Mushroom 5)
- OpenCCU-Servicemeldungen zeigen den Gerätetext; Sabotage wird ignoriert (defekter Kontakt, Fehlalarme)
- Homematic-Batterien aller Räume, iPhone, Watch, Klingel und Kamera sind in der Wartung und den Batteriewarnungen
- Mobile-Home zeigt die Küche und denselben Schnellzugriff wie das Tablet (Licht, Rollläden auf/zu, Fernseher)
- Räume-Seite steuert Flur, Lichterkette und sonstige Lichter
- Lichtzähler nutzt `group.magguu_alle_lichter` statt einer unvollständigen Teilliste
- Wohnzimmer- und Küchen-Öffnungen fallen auf die dokumentierten Binärsensoren zurück; ein fehlender Sensor macht den Raum nicht mehr komplett unsichtbar
- Durchschnittstemperatur und -luftfeuchte sind `unavailable`, wenn keine Messwerte vorliegen, statt `0`
- Klingel- und Kamera-Akkus unter 20 % zählen zur Wartung und erscheinen in den Batteriewarnungen
- 7-Tage-Kalender enthält `calendar.erinnerungen`
- Home-Overview: Wohnzimmer/Esszimmer/Küche über gemeinsame Raumkarten-Includes statt Inline-Duplikate
- Navbar um Medien und Energie ergänzt (Views waren schon vorhanden)
- `VERSION` als Versionsquelle; Package-Sensor und Validator bleiben synchron
- `docs/audit.md` als historischer Snapshot gekennzeichnet
- `install.sh` ergänzt fehlende packages/themes/lovelace-Blöcke in `configuration.yaml` per Merge mit Backup, ohne vorhandene Keys zu überschreiben

- POSIX-`install.sh` und `update.sh` ohne Bashisms; HA-OS-ash-tauglich
- Ring verdrahtet: Klingel Vordereingang (`event.*`, Türöffnen mit Bestätigung) und Kinderzimmer-Kamera
- README: primärer Updateweg ist die System-Aktion (Tarball); Git-`update.sh` nur optional mit Klon
- `CODEX_MASTER_PROMPT.md` entfernt; AGENTS/Buddy bleibt die einzige Arbeitsquelle
- README-Updatepfade zu einem Abschnitt „Aktualisieren“ zusammengeführt (`update.sh` oder System-Seite)
- klargestellt: YAML+Packages-Layout ist kein HACS-Dashboard
- unverdrahtete Nuki-, Unraid-, Plex- und AdGuard-Platzhalterkarten ausgeblendet; `docs/entities.md` listet sie ehrlich als nicht verdrahtet
- Nuki-Entriegeln-Bestätigung als Confirm-Muster vorbereitet (ohne Fake-Entity-IDs)
- gemeinsame, POSIX-kompatible Installationslogik für Erstinstallation und Self-Update eingeführt
- lokale Regressionstests für Installation, Legacy-Migration, Backup und Update ergänzt
- Dashboard-Prüfung um Include-Ziele und nicht dokumentierte Entitätsreferenzen erweitert
- reproduzierbare Python-Testabhängigkeit und Unit-Tests für den Validator ergänzt

## 6.4.0-dev – 2026-07-23

- priorisierte „Jetzt wichtig“-Karte für Alarm, Abwesenheit, Heizverlust, Wetter, Abfuhr, Geräte, Akku, Updates und Öffnungen ergänzt
- gemeinsamen Sicherheitsstatus und eine eigene responsive Sicherheitsseite für Mobile und Tablet eingeführt
- Wartungszähler aus Updates, OpenCCU-Meldungen, nicht erreichbaren Geräten und Akkustatus ergänzt
- Systemseite um zentrale Einstiege für Sicherheit, Medien, Energie sowie vorbereitete Server- und Netzwerkdienste erweitert
- eigene Medienseite mit Soundbar, sicheren Steckdosenaktionen, Filmabend und Gaming ergänzt
- Energie-Einstiegsseite mit direkter Navigation zum integrierten Home-Assistant-Energie-Dashboard ergänzt
- Ring, Nuki, Plex, Unraid, Docker, AdGuard und Energiemessung ohne erfundene Entitäten als noch nicht verbundene Erweiterungen gekennzeichnet
- kontextabhängige Morgenroutine sowie Modi für Kochen, Besuch und Gaming ergänzt
- alte, doppelte Einzelwarnkarten durch die zentrale Prioritätslogik ersetzt

## 6.3.0-dev – 2026-07-23

- bedingten Medienbereich mit Wiedergabe- und Lautstärkesteuerung ergänzt
- Abfuhrkarte erkennt Bio-, Wertstoff-, Papier-, Rest- und Glasmüll und passt Icon sowie Farbe an
- alle sechs Raumdetailseiten auf einen gemeinsamen Statuskopf mit Klima, Licht und Öffnungen umgestellt
- doppelte Statuskarten aus den Raumdetailseiten entfernt und die vorhandenen Bedienbereiche beibehalten
- Heizverlust und nicht verfügbare Öffnungssensoren direkt im Raumheader hervorgehoben

## 6.2.0-dev – 2026-07-23

- sichere Modi für Gute Nacht, Haus verlassen und Filmabend ergänzt
- Rollläden in Szenen werden bei geöffneten Fenstern raumweise übersprungen
- nicht verfügbare Öffnungssensoren werden sicher als ungeklärt statt als geschlossen behandelt
- situative Wetter-, iPhone-Akku- und Abwesenheitswarnungen ergänzt
- Warnkarten dezent animiert und `prefers-reduced-motion` berücksichtigt
- gemeinsame Modus- und Heizwarnkarten für Mobile, Tablet und Klima eingeführt

## 6.1.0-dev – 2026-07-23

- Abfuhrkarte um Countdown und Hervorhebung für „heute“ und „morgen“ erweitert
- situative Warnungen für gleichzeitig geöffnete Fenster und aktiv heizende Thermostate ergänzt
- Dashboard-Updater zeigt nun Version, aktuellen Status und Zeitpunkt der letzten erfolgreichen Aktualisierung

## 6.0.0-dev – 2026-07-16

- Systemseite nach dem Overview-Prinzip in Status, kompakte Hinweise und gleich große Verwaltungskarten gegliedert
- Bereich „Medien & Raumklima“ von der Tablet-Home-Seite entfernt
- irreführenden roten Lichtzähler-Badge an der Räume-Navigation entfernt
- Tablet-Wetter kompakt rechts in die Begrüßungskarte integriert und Schnellzugriff sowie Hinweise nach oben verschoben
- Luftfeuchtigkeit in den Raumkarten größer und kontrastreicher dargestellt
- Raumkarten visuell verdichtet und Klimawerte ruhiger in den Kartenkopf integriert
- verschachtelte responsive Raster auf die korrekte Layout-Card-Syntax migriert, damit Systemstatus, Dashboard-Updater, Klima-, Kalender- und Raumkarten zuverlässig dargestellt werden
- Temperatur und Luftfeuchtigkeit als gut sichtbare Klima-Anzeige direkt in die Raumkarten integriert
- Klima, Kalender und System auf gemeinsame responsive Inhaltsmodule umgestellt
- alle sechs Raumdetailseiten vom alten Sections-Layout auf das moderne Midnight-Raster migriert
- einheitliche Seitenheader, Inhaltsbreiten, Abstände und Breakpoints für Mobile, Tablet und Desktop ergänzt
- Rooms-Seite an den neuen Seitenheader angeglichen
- Home und alle Hauptseiten auf eine gemeinsame relative Navbar umgestellt und doppelte Navbar-Dateien entfernt
- Klima um kompakte Kennzahlen, Öffnungshinweise und gemeinsame Temperatur-/Luftfeuchteverläufe erweitert
- Kalender um gemeinsame nächste Termine und eine 7-Tage-Agenda erweitert
- fehleranfällige Clock-Weather-Card auf der Home-Seite durch die eingebaute Wettervorhersage ersetzt
- offene Fenster und Türen auf Mobile und Tablet einzeln anklickbar gemacht
- Bestätigungen für hausweite Licht- und Rollladenaktionen ergänzt
- Bestätigungen für Fernseher- und Computer-Steckdosen an allen Bedienpunkten ergänzt
- direkte Rollladen-Toggles auf der Home-Seite durch sichere Detailbedienung ersetzt
- technische Pfade vollständig von `magguu-flux`/`magguu_flux.yaml` auf `magguu-dashboard`/`magguu_dashboard.yaml` migriert
- bestehende Installationen werden inklusive `configuration.yaml` automatisch und mit Backup auf die neuen Pfade umgestellt
- sicheren Dashboard-Updater mit Bestätigung, Backup und Ergebnismeldung auf der System-Seite ergänzt
- containerkompatibles Update über `curl`, `tar` und POSIX `sh` ergänzt
- Phase 2: zentrale Design-Tokens für Flächen, Farben, Abstände, Radien und Schatten ergänzt
- Phase 2: Room-Header und Room-Actions auf defensive gemeinsame Templates umgestellt
- Phase 3: Mobile und Tablet auf eine gemeinsame Rooms-Kartenbasis migriert
- Phase 3: sechs große Raumkarten mit Status, Warnungen, Lichtzähler und beschrifteten Direktaktionen umgesetzt
- gemeinsame relative Navbar für die Rooms-Seite ergänzt
- generierte Package-Entitäten in der verbindlichen Entitätsdokumentation ergänzt
- Phase-1-Audit mit Architektur-, Abhängigkeits- und Migrationsübersicht ergänzt
- drei fehlerhafte Referenzen auf Öffnungs-Template-Sensoren korrigiert
- nicht dokumentierten Leistungsgraphen aus Mobile und Tablet entfernt
- funktionierenden V5-Stand als Repository-Basis übernommen
- Codex-Regeln in `AGENTS.md` ergänzt
- verifizierte Entitätsliste angelegt
- Designbriefing und Roadmap ergänzt
- GitHub-taugliche Installations- und Update-Skripte hinzugefügt
- automatischen YAML-Basischeck ergänzt
- vollständigen Codex-Master-Prompt beigefügt

## 5.0.0

- Midnight Theme
- neue Home- und Rooms-Basis
- Kalenderintegration
- responsive Mobile- und Tablet-Ansichten

### Changed
- Docs: MagguuUI v12.1.9 Forever QoL/Pack facts mirrored (Smart Tab, Keybinds, Boost, BigWigsStyle, MapNotes; no Zygor/RXP in public copy).
