# Magguu Dashboard – Arbeitsregeln für Assistenten

Datierte Historie (Runden, Rollbacks, Recherche, überholte Sync-Stände) liegt vollständig in `docs/AGENTS-ARCHIVE.md` und `docs/MEMORY-ARCHIVE.md`. Archive nur bei einem datierten Beschluss lesen. Alles heute Geltende steht hier und in `MEMORY.md`.

## Ziel

YAML-Dashboard für Handy, Tablet und Desktop, wie eine Smart-Home-App, nicht wie lose Lovelace-Karten. Version aktuell `6.14.10`. Quelle ist `VERSION` (Format `X.Y.Z` oder `X.Y.Z-dev`).

## Arbeitsort und Meldung

- Checkout: Unraid-VM `Ubuntu`, machineId `3ff4cee8-7e7c-4cc9-a262-ebf10016d570`, `~/Projekte/Magguu-Dashboard`. Marcos PC nur WoW-AddOns.
- Owner: Profil `dashboard`. MagguuBot gehört `magguu-bot`, die übrigen Repos und Profile stehen im Skill `magguu-repos`. Bericht nur an den Master: eine Abschlussmeldung, max. ~800 Zeichen, nie 1:1 an Marco.
- Ohne Standing-Order: kein Commit, Push oder Tag ohne Freigabe für genau diesen Schritt.
- Standing-Order: klare In-Scope-Fixes committen, pushen, auf `main` mergen. Nie force-push, nie fremdes dirty WIP. Eigene Arbeit direkt auf main, no pre-review. Einzige PRs: Renovate.
- Tags: Dashboard-Tags für den Update-Pin sind freigegeben (Marco, 2026-12-18), aber nur auf Auftrag des Masters. MagguuUI-Tags nur mit Marcos Ja.

## Unverhandelbare Regeln

- Vor Änderungen das ganze betroffene Modul lesen. Entitäts-IDs nie raten oder still ändern; neu nur aus `docs/entities.md` oder als TODO.
- Tags `!include`, `!include_dir_merge_list`, `!include_dir_merge_named` erhalten. Keine unnötigen HACS-Abhängigkeiten, kein WoW-/ElvUI-Code, fremde Autorennamen nie entfernen.
- Gemeinsame Logik nur über Templates, kein Copy-and-paste Mobile/Tablet, nach Layoutänderung beide prüfen. Keine funktionierende Seite ohne Ersatz und Changelog-Eintrag entfernen. Keine Secrets, Tokens, Hostnamen, privaten URLs. Änderungen klein und rückrollbar.
- button-card-JS (`[[[ ]]]`) läuft als Funktion mit den Parametern `hass, states, entity, user, variables, html, helpers`: diese Namen nie neu deklarieren (`tests/test_button_card_js.py` kompiliert jedes Template so). Statische Vorschauen ersetzen keine Live-Abnahme.
- button-card-JS (`[[[ ]]]`) wird HTML. Externe Strings mit `esc()` (`&<>"'`); nur festes Markup und Zahlen roh. In YAML-Single-Quotes nur Doppelquotes im JS, sonst endet der String still. `validate_button_card_js`: Klammern, Ende `]]]`, nur `variables?.x`, `states?.[…]`, `entity?.…`. Test `tests/test_security.py`.
- `script.magguu_dashboard_aktualisieren` bleibt admin-only. Erster Schritt `homeassistant.reload_custom_templates` (`is_admin` des Aufrufers; sonst Unauthorized, bevor etwas passiert). `condition: user` braucht Marcos HA-User-ID; steht nicht im Repo, nicht raten.
- `shell_command` kann jeder HA-User direkt. Nur `sh /config/magguu-dashboard-update.sh`, keine Templates (`{{ }}`, `{% %}`, `{# #}`), keine weiteren Einträge. `update-ha.sh` ignoriert Argumente und Umgebung (`CONFIG_DIR=/config`, Archiv fest auf ein Release-Asset von Derpsen/Magguu-Dashboard plus `ARCHIVE_SHA256`, nie ein Branch). Prüfsumme vor dem Entpacken; der gepinnte Updater in `/config` wird nach der Installation wiederhergestellt, weil jedes Release-Archiv den vorherigen Pin trägt. Pin nur per `tools/release-pin.sh` (Asset einmalig hochladen, nie ersetzen); Ablauf und Rückfallweg in `README.md` („Release-Pin“, „Rückfallweg“). Releases mit `gh release create <tag> --target <volle sha>`, sonst zeigt der Update-Hinweis „unbekannt“. Tag-Regel: „Arbeitsort und Meldung“. Erzwungen von `validate_shell_commands` und `validate_updater`; `tests/test-install.sh` biegt per `sed`. Restrisiko akzeptiert (ein Admin-User): Nicht-Admin kann nur das gepinnte Release neu installieren, keinen eigenen Code. In YAML nicht schließbar.
- Sperre: `flock -n` auf `/config/.magguu-dashboard-update.lock`, sonst `mkdir`-Lock `.lockdir` (älter als 10 min = veraltet). Parallellauf: eine Zeile, Exit 0, keine Wirkung. Nur die 5 neuesten Backups `magguu-dashboard-YYYYMMDD-HHMMSS` in `/config/backups/` (echte Verzeichnisse, aktuelles bleibt). Läuft als `main; exit $?` (Installer überschreibt die Datei). POSIX-sh. flock im HA-Container unbestätigt, kein Stale-Timeout; mkdir-Fallback hat eine enge TOCTOU-Lücke.
- Version/Commit/Hinweis (System, „Dashboard-Version“): `VERSION`, Sensor in `packages/magguu_dashboard.yaml` und `tests/test-install.sh` zusammen (`validate.py` prüft Drift; hier muss `aktuell` plus die Version in Backticks stehen). Installer stempelt Version und 40-stelligen Hex-SHA nach `sensor.magguu_dashboard_version` / `sensor.magguu_dashboard_commit` (sonst `unbekannt`; tar-pax oder `git rev-parse HEAD`, nie aus der Umgebung). `sensor.magguu_dashboard_main_commit`: öffentliche GitHub-API, kein Token, `scan_interval` >= 3600. `sensor.magguu_dashboard_update_hinweis`: `aktuell` / `verfuegbar` / `unbekannt` (SHA per `regex_match`). Danach `template.reload` und `homeassistant.update_entity` (`continue_on_error`). Grenzen: 60 anonyme Requests/Stunde/IP, Hinweis bis 1 h alt, REST nur bei Neustart oder `rest.reload`. Test `tests/test_update_hint.py`.
- Download nur HTTPS (`CURL_PROTO='=https'`, `--proto` / `--proto-redir`). Archiv: `--retry 1 --retry-delay 2 --retry-max-time 25 --connect-timeout 10 --max-time 15`; Release-Abfrage und neuer Updater je `--retry 0 --max-time 5`. Summe max. 42 s, ein Zeitlimit endet als „Fehlgeschlagen“; HA bricht `shell_command` nach 60 s ab, Validator summiert alle curl-Aufrufe und erzwingt <= 45 s. Schritt `continue_on_error: true`; Bedingung `update_result is defined`, sonst bleibt „Aktualisierung läuft“. Tests setzen `CURL_PROTO` per `sed` auf `=file`. Ein HA-Neustart mitten im Lauf setzt den Status auf Fehlgeschlagen (Automation im Paket, nur wenn der Status noch „Aktualisierung läuft“ ist).
- Lizenz MIT (`LICENSE`, `Copyright (c) 2026 Magguu`). Rechteinhaber Magguu; Owner und Git-Identität Derpsen. Fremdkarten nur per HACS, nicht bündeln (sonst THIRD-PARTY-Hinweis). Meldung nur über `SECURITY.md`. Scorecard BranchProtection/CodeReview sind won't-fix, weil Push auf main gewollt ist.

## Design

Midnight, ruhige Flächen, große Raumkarten. Aktiv mit Farbe und dezentem Glow: Licht Gold, Klima/Wasser Blau/Türkis, Erfolg sparsam Grün, Warnung Orange, Fehler Rot, inaktiv neutral. Abstände, Radien und Typografie über Theme-Tokens. Keine Daueranimation ohne Informationswert.

## Layout und Validierung

- Alle Seiten `type: sections`. Inhalt einmal in `dashboard/magguu-dashboard/shared/sections/` (Listen per `sections: !include`, Maps nie Liste-in-Liste). Mobile `max_columns: 1`, Tablet `max_columns: 3`, nur die Hülle unterscheidet sich. `custom:layout-card` und `custom:grid-layout` nicht wieder einführen (Validator lehnt den View-Typ und den Schlüssel `layout` ab).
- Raum-Subviews: `max_columns: 2`, Hero `column_span: 2`. Titel nur `type: heading` (`heading_style: title` oder `subtitle`), nie `custom:mushroom-title-card`.
- Hero/Navbar: `columns: full`, `rows: auto`. Verschachtelte `type: grid`-Karten in Sections ebenso, sonst halbe Breite. Navbar in der ersten Section jeder Seite inkl. Räume, unten zentriert. mushroom-template, conditional, stack immer `rows: auto` (sonst 56 px). Fehlende Entities per `visibility` oder `conditional` ausblenden.
- Sections sind CSS-Grid, `grid-auto-flow: row`, kein Masonry. Rechte Spalte = dieselbe Section. Dreierreihen per Flex (`dashboard/magguu-dashboard/shared/sections/sicherheit.yaml`), nie starres `columns: 3` ohne Umbruch.
- Akzente nur `color-mix` mit `var(--mag-room-accent-strength)` und `var(--mag-room-accent-ink)`. WCAG in `tests/test_theme.py`. Keine doppelten YAML-Schlüssel.
- Theme `themes/magguu_midnight.yaml`: `modes.dark` und `modes.light`, gleiche `mag-*`-Tokens, keine festen dunklen Farben. Jedes genutzte `var(--mag-*)` muss im Theme stehen. Tokens `--mag-space-page-*`, `--mag-content-max-width*`, `--mag-space-navbar-clearance` bleiben.
- Kameras: `entity_picture` ist auch bei defektem Proxy gesetzt. Bild nur bei `streaming` oder `recording`, sonst kompakte Kachel. Ein gültiges Standbild in `idle` entfällt; HTTP 500 am Proxy ist nicht per Config lösbar, die Ursache liegt bei Ring/Integration.
- `validate.py` prüft View/Section/Heading/Tile-Features, Pfade, Navigationsziele, erlaubte Karten. Neue Custom-Karten nur mit Begründung in `ALLOWED_CUSTOM_CARDS`. Test `tests/test_dashboard_schema.py`. Echte HA-Sichtprüfung bleibt Pflicht (bis dahin „ungetestet“). `setConfig is not a function` nur beim Kaltstart ist eine HA-Rasse, nicht die Config.

## Seiten

Start, Räume, Routinen, Kalender, Klima, Medien, Sicherheit, Energie, System. Routinen bleiben lesend: Automationen per YAML-id, Skripte per dokumentierter ID, Freigabe und Startzeit getrennt. Test `tests/test_routinen.py`. Subview Magguu-Dienste. Räume: Wohnzimmer, Esszimmer, Küche, Badezimmer, Schlafzimmer, Kinderzimmer.

Raumkarte in einer Karte: Name, Symbol, Temperatur, Feuchte, Fenster/Tür, Lichter, Aktionen, Navigation, aktive Zustände hervorgehoben.

## Dienste und gleiche Quellen

- Subview `dienste`: Website, Bot-Laufzeit/Build, letzter Deploy (Bot und Website), letzter Webhook, FAQ, ungesehene Medien. Datei `dashboard/magguu-dashboard/shared/views/dienste.yaml`. Paket `docs/optional/magguu_dienste.yaml`, Secrets nur `!secret` (`magguu_bot_status_url`, `magguu_bot_status_auth`, `magguu_website_status_url`). Öffentliche GitHub-Deploy-Abfragen ohne Token. Test `tests/test_optional_dienste.py`. TODO in `docs/entities.md`. Unraid kopiert nach `/config/packages/`, wenn die Secrets existieren. Bot `GET /api/status` (Bearer). Website: `/api/health`; öffentlicher Status auch unter `/api/v1/status` (anderes JSON, noch nicht angebunden).
- FAQ: Attribut `faq` (anonym, 7 Tage), Markdown `content: |-`. Fehlt es: „Keine Daten“.
- Ungesehen: Attribut `unseen`, nur Bericht, kein Schreibpfad. `conditional` auf `input_boolean.magguu_ungesehen_bericht_offen`; nur `script.magguu_ungesehen_bericht_anzeigen` (admin-only, `mode: restart`) für 5 Minuten. Attribut ist für jeden HA-User lesbar; Per-User nur mit Marcos ID. Jinja: `u['items']` nicht `u.items`; `as_timestamp(x, 0)` mit Default; `float(0)` fängt `Undefined` nicht. Max. 25 Zeilen, Hinweis bei `clipped`, Bot kürzt auf 6000 Byte (Recorder-Limit 16 KB). Test `tests/test_unseen_card.py`.
- Nicht erreichbar: `sensor.magguu_nicht_verfuegbar` und die Liste teilen sich `unavailable` auf light/switch/climate/cover/media_player, ohne `light.badezimmer_licht_bad` und `light.sonstiges_festavia_string_lights`. IDs in `entity_ids`. Wetter und `unknown` zählen nicht. Jinja-Filter vor `+` in `{% set %}`. Test `tests/test_unavailable_source.py`. Im echten HA ungetestet.
- CCU-Ersatz: `packages/magguu_ccu_ersatz.yaml` (10 Automationen, IDs `magguu_ccu_*`, IDs nie umbenennen (sonst verwaiste Automationen in HA); T1 kurz schaltet zuerst beide Hue-Raumgruppen aus, danach auch bei Hue-Fehler (`continue_on_error` nur am Hue-Schritt) beide Homematic-Lichter in Esszimmer und Küche; T2 kurz/lang = Hue Wohn- und Esszimmer 100/50 % (Hue-Raumgruppen, keine CCU-Virtuellen); T3 (ch3) schließt die vier Rollläden Küche/Wohnzimmer, T4 (ch4) öffnet sie, erneut drücken stoppt; Bad-Ringe als eine Sollzustands-Automation `magguu_ccu_bad_leuchtringe`, Tabelle im README), installiert und gesichert vom Installer. Jede Automation beginnt mit der Bedingung `input_boolean.magguu_ccu_ersatz` = `on`; der Helfer hat kein `initial` (übersteht Neustarts, neu = aus). Tasten nur über `event.*` mit Prüfung `from_state` vorhanden, nicht `unavailable`, und `event_type`; lang immer `press_long_start` (einmal pro Druck), nie `press_long`. RC8- und Bad-Tasten nicht belegen ohne Auftrag. BSL: Licht an → Rot 100 % nach 300 ms prüfen, einmal nach weiteren 900 ms. Licht aus → sofort nachts 5 % (12/13 von 255), tagsüber aus, einmal nach 1,2 s prüfen. Grund für die Nachprüfung: Direktmeldungen kamen bis +944 ms; `mode: restart`. Vor jedem Befehl Freigabe, Schalter, Ring und bei Licht aus Sonne prüfen, nur Abweichungen korrigieren. Schlafzimmer: lang oben (CH2) öffnet beide Rollläden, lang unten (CH1) schließt beide ohne Türbedingung; Stopp hat Vorrang. Physische Kanalzuordnung Schlafzimmer ungeprüft. Test `tests/test_ccu_ersatz.py`. Im echten HA ungetestet.
- Karte „Als Nächstes“: je eine Datei in `dashboard/magguu-dashboard/shared/cards/next-events/` (`arbeit.yaml`, `abfuhr.yaml`, `privat.yaml`, `termine.yaml`). Eine Liste geht nicht (Liste-in-Liste); die Section unterscheidet sich je Gerät.

## Qualität und Arbeitsweise

Nach jeder Änderung: `bash tools/check.sh` (unittest, `validate.py`, `tests/test-install.sh`, `tools/drift-check.sh`, Docs-Drift, Docs-Sync, über `tools/run-limited.sh`). Entitäten gegen `docs/entities.md`, Mobile/Tablet, `CHANGELOG.md`. In-Scope nach Standing-Order selbst pushen.

Erst analysieren, dann Plan, dann Umsetzung. Offenes nach `TASKS.md`. Limits: `setsid timeout -k 5 -s KILL`, bwrap `--die-with-parent`, `nice -n 19 ionice -c3`, keine Watch-Modi. Danach keine übrig gebliebenen `node`/`tsx`/`bwrap`, Temp `/tmp/mut*` und `~/.cache/tmp/rv-*` weg. `tools/run-limited.sh` räumt die Session (Exit 124/137 = Limit), Test `tests/test_run_limited.py`. Cron `~/bin/kill-stuck-tests.sh` nicht anfassen.

## Produktfakten (Pointer)

Kanonisch Website/Bot, hier nur der Kurzstand:

- MagguuUI **v12.1.10**, ein Paket Retail + Forever. Optional: Whisper Messenger (replaced WIM), HandyNotes und MapNotes nur Retail. Forever-Starter 5 (mit BigWigs Forever), Forever-Optional 10, ohne Northern Sky, HandyNotes und MapNotes. Forever-QoL: Smart Tab, Klassen-Keybinds, Boost, BigWigsStyle. Zygor/RXP nie öffentlich. Button **Apply Magguu profiles**. Kein WindTools, kein KeystoneLoot. Two-tone Namen, Schlüssel `SPLIT_NAMES` unverändert.
- Node 26 ist live (Bot `>=26`, Website `>=26.12.0`, LTS Lithium seit 2026-10-28, v26.13.0, Maintenance 2027-10-20, Ende 2029-04-30). Hier kein `package.json` und kein npm. Container uid 99, Cosign keyless. Impressum: nicht-kommerziell, Schweiz, `contact@magguu.xyz`, kein Name, keine Adresse. Keine konkreten Image-Digests in dieser Datei.
- Gesperrte Majors (u. a. h3 2, js-yaml 5 in Bot und Dashboard, satori >=0.48, Website-TypeScript 7, `@types/node` 27) nur mit Marcos Ja und nie nebenbei einführen. Gültige Liste: Skill `magguu-regeln` → „Gesperrte Majors“. `renovate.json` hier hat keine npm-Sperren.

## CI, Renovate, Security

Kein App-Image, kein Unraid-Pull. Berichte: **Actions-only**.

- `validate.yml`: Push, PR, wöchentlich `17 4 * * 1`; Timeouts 15 (`yaml`) und 10 (`updater`); `concurrency` bricht nur überholte PRs ab. IDs `yaml` und `updater` nie umbenennen. `codeql.yml`: python und actions, SHA-pin, Push/PR `main` plus wöchentlich.
- Renovate (`renovate.json`, ersetzt Dependabot, App seit 2026-10-16): Montag Europe/Berlin. Gruppen github-actions non-major und pip non-major. `automergeType: pr`, `platformAutomerge: false`, `ignoreTests: false`, `internalChecksFilter: strict`. Automerge nur patch/pin/digest und minor nicht-0.x, erst bei grünen Checks. 0.x-minor eigene Gruppe ohne Automerge. Majors nie, und nie mit non-major gruppiert. `minimumReleaseAge` 3 Tage. `configMigration`, `vulnerabilityAlerts` (Label `security`), monatliche `lockFileMaintenance`, `helpers:pinGitHubActionDigests`. Kein npm; `pip_requirements` aus; nur `pip-compile`. Quelle `requirements-dev.in`, txt nur generiert (`pip-compile --generate-hashes --strip-extras --allow-unsafe --no-emit-index-url`), CI `--require-hashes --no-deps`, txt nie von Hand. Das Addon-Drift-Skript nicht nutzen; `tools/drift-check.sh` bleibt.
- Actions: `uses: owner/action@<40-stellige sha> # vX.Y.Z` in einer Zeile. Repo verlangt volle SHAs. Ausnahme `.github/workflows/ci-alarm.yml`. Rulesets: `26363132` main ohne Force-Push/Löschen; `26363134` Pflicht-Checks `yaml`, `updater`, `quality`, `Analyze (python)`, `Analyze (actions)` (Admin-Bypass); `26363137` Tags `v*` nur Admins.
- `.githooks/pre-push` (einmal `git config core.hooksPath .githooks`) ruft `tools/check.sh`: unittest, `validate.py`, `tests/test-install.sh`, `tools/drift-check.sh`, Docs-Drift, Docs-Sync, actionlint und shellcheck.
- `scorecard.yml` (SARIF; upload-sarif-SHA zusammen mit CodeQL) und `dependency-review.yml` (fail ab moderate). Secret Scanning und Push Protection an. `quality.yml`: Drift, actionlint, zizmor medium+, shellcheck, osv-scanner, Checkout `persist-credentials: false`. `.github/workflows/zizmor.yml` loggt alles, `continue-on-error`, nie Pflicht-Check. Archiv `docs/AGENTS-ARCHIVE.md` ist im Namens-Check ausgenommen (`*AGENTS-ARCHIVE.md`); `docs/MEMORY-ARCHIVE.md` fällt unter `*MEMORY*`.
- Docs: `tools/docs-drift.sh` mit `.github/docs-drift-rules.txt` (keine konkreten Image-Digests in `AGENTS.md`). `tools/docs-sync.py` mit `.github/docs-sync.txt` prüft Pfade in `README.md`, `AGENTS.md`, `TASKS.md`, `docs/design.md`. `configuration.yaml` ist HAs Datei und erlaubt. Workflow `.github/workflows/docs-drift.yml`, `DOCS_DRIFT_MODE=warn` (`fail` nur nach sauberem Lauf und nur durch Marco). Kein eigener Health-Endpunkt.
- `.github/workflows/issue-route.yml`: Label nach Titel (`bug`, `security`, `dependencies`, `documentation`), Body nie lesen, Titel nur per `env:`. Unklar: ein https-POST an `ESCALATION_WEBHOOK_URL`, danach `needs-triage`. CI-Alarm `.github/workflows/ci-alarm.yml` nur bei `failure()` auf main, Log über `redact_log` (Test `tests/test_ci_alarm_redact.py`).

## Hard-Refactor (nicht von selbst)

`validate.py` erst ab etwa 1200 Zeilen teilen (vorher `wc -l`), bei neuer Check-Familie oder neuem Installer-Bug; Unittests bleiben das Netz. Shell-Helfer erst bei einem dritten Skript teilen. Keine Plugin-API, bis MagguuBot-Admin-Routen nach einem Split stabil sind.
