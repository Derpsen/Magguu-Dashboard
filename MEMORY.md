# MEMORY.md

Helfer-Gedächtnis für Magguu-Dashboard. Regeln, Design, QA und die heutigen Guards stehen in `AGENTS.md`. Die datierte Historie (Runden 1–5, Rollbacks, Overhaul-Recherche, überholte Sync-Stände, alte Image-SHAs) steht vollständig in `docs/MEMORY-ARCHIVE.md` und `docs/AGENTS-ARCHIVE.md`. Archive nur bei einem datierten Beschluss lesen. Nichts Aktives steht nur dort.

## Stand

- Version `6.14.10` (`VERSION`, Sensor `magguu_dashboard_version`); letzter Update-Pin `v6.14.10`, kein automatisches Ausrollen von main.
- Stabile Home-Assistant-Version in der Recherche: **2026.12.2** (Release 2026-12-10). Quelle: https://github.com/home-assistant/core/releases/tag/2026.12.2 . Kein Kompatibilitäts-Claim. Abgleich: `python3 tools/ha-release-check.py`.
- Reines HA-YAML. Kein `package.json`, kein Docker-Image, kein Unraid-Pull. Jeder Merge ist **Actions-only**.
- Arbeitsrechner: Unraid-VM `Ubuntu`, machineId `3ff4cee8-7e7c-4cc9-a262-ebf10016d570`, Repos unter `~/Projekte`. Marcos PC (`f01cf815-a384-40fb-ac18-c8450b4d5889`) nur WoW-AddOns, darf aus sein.
- Pipeline: direkt auf `main`, no pre-review. Renovate-PRs mergen, wenn die CI grün ist. Nie force-push. Tag-Regel: `AGENTS.md`.

## Routinen

- `sensor.magguu_routinen` löst die zehn Automationen über `attributes.id` auf. Nur T3/T4 haben belegte Bestandsnamen als Fallback. T3 (ch3) schließt die vier Rollläden, T4 (ch4) öffnet sie (6.14.2); die Automations-Aliase heißen weiter „hoch“ bzw. „runter“. Ein Skript im Zustand off ist bereit, nicht deaktiviert. `last_triggered` ist kein Erfolg. `sensor.magguu_routinen_verlauf` sammelt nur Startzeit und Entitätsverweis für zwölf Starts; Wiederherstellung in HA live ungeprüft.

## Verhalten, das weiter gilt

- Doppelte Navigation (HA-Tabs oben und eigene untere Leiste) ist bewusst so, Marco 20.12.2026. Nicht erneut vorschlagen.

- Gestaltungssystem ab 6.14.0 in `docs/design.md` (Seitenfarben, Symbole, Zustandstexte, Einheiten mit geschütztem Leerzeichen). View-Dateien sind nach der unteren Navigation nummeriert; der Installer ersetzt den Dashboard-Ordner komplett, alte Dateinamen bleiben nicht liegen.

- Hinweise auf ein fehlendes Paket ohne `visibility` bauen, mit Jinja-Text; `state`/`state_not` auf fehlende Entitäten blendet sie aus.

- Gestaltung ab 6.13.0: Licht und Schalter in Räumen als kompakte Tiles (`columns: 6`, Tippen schaltet, Halten = more-info, `icon_tap_action` = `tap_action` inkl. Bestätigung), Stil `shared/styles/light.yaml`. Routinen über `routine_timeline_v1` (button-card, nur Anzeige). Deutsche Zahlen mit Komma. Tests: `tests/test_design.py`.

Kurzfassung; die erzwungenen Details und Tests stehen in `AGENTS.md`.

- Sicherheitsstatus `pruefen`, wenn Alarm- oder Öffnungszahl keine Zahl ist. `sensor.magguu_offene_fenster` (6.14.8): bekannt offen schlägt unbekannt. Verfügbar, wenn eine Öffnung offen ist oder alle bekannt sind; Attribut `unbekannt` > 0 heißt Mindestwert, jeder Verbraucher muss das kennzeichnen. Die Abwesenheitswarnung hängt nicht am Zähler; nicht verfügbar nur bei abwesend, Öffnungen unbekannt und kein Licht an. Wohnzimmer-Öffnung ist nur dann `off`, wenn Fenster und Tür bekannt geschlossen sind; sonst schließen Gute Nacht und Filmabend die Rollläden nicht. Abwesenheit zählt die Bad-Ringe ch8/ch12 nicht, die Lichtgruppe enthält sie weiter. Wartungstext nennt die Homematic-Batterien, die der Zähler schon enthielt. `sensor.magguu_openccu_meldungstext` und `sensor.magguu_wartung_offen` (6.14.10): 0 nur bei bekannten Quellen, Attribut `unbekannt` an der Wartung heißt Mindestwert. Maßgeblich für die Wartung sind die drei Zähler (Updates, nicht erreichbar, OpenCCU) und zehn Homematic-Batterien; Wandtaster, Fernbedienung, iPhone, Watch, Klingel und Kamera zählen nur, wenn sie warnen. Fehlende Servicemeldungen: Sicherheitsstatus `pruefen`, „Jetzt wichtig“ zuletzt `ccu`. Karten färben grün nur bei ausdrücklich gutem Wert, nie als Standardfall; ohne Wert grau mit Text (6.14.9). Ein Wächtertest prüft jede Karte mit grünem `icon_color`. Test `tests/test_status_truth.py`.
- Karte „Als Nächstes“: vier Karten unter `dashboard/magguu-dashboard/shared/cards/next-events/`. Getrennte Dateien, weil eine Liste nicht in die cards-Liste der Hülle darf und die Section je Gerät anders ist (Tablet: Untertitel und `column_span: 2`).
- Release-Pin: `update-ha.sh` lädt nur das Asset in `ARCHIVE_URL` mit passender `ARCHIVE_SHA256` (erster Pin `v6.10.4` = `002f170`, aktuell `v6.14.10`). Pin nur über `tools/release-pin.sh`. Der Updater in `/config` bleibt nach einer Installation erhalten (Archive tragen den vorherigen Pin). Ein neueres Release ersetzt ihn nur über das Asset `magguu-dashboard-update.sh` nach dem SHA-256-Digest von GitHub, nie über `main`, nie als Downgrade.
- `validate.py` lehnt `custom:grid-layout` und den View-Schlüssel `layout` ab. Theme-Tokens `--mag-space-page-*`, `--mag-content-max-width*` und `--mag-space-navbar-clearance` bleiben im Theme.
- button-card: ein `'` in einem YAML-Single-Quote beendet den String, der Rest wird still Kommentar, YAML bleibt gültig. Im JS nur Doppelquotes. `variables` kann beim Kaltstart fehlen (`variables?.x`). Dark-`secondary-text-color` `#9da1b4`, damit der Hero-Worst-Case 4.5:1 erreicht (gemessen 4.55).
- Sections: CSS-Grid zeilenweise, kein Masonry. Letzte ungerade Kachel als volle Zeile, nicht als leere gerahmte Zelle. Navbar unten auf allen Seiten. Hell-Modus braucht `modes.light`, sonst kollidieren dunkle Fallbacks mit dunkler Schrift. Akzente über `mag-room-accent-strength` / `mag-room-accent-ink` (bewusst ohne Präfix `mag-accent-`, den der Farbtest als Farbe liest).
- Ungesehene Medien und FAQ: nur lesend über `sensor.magguu_bot_status`. Admin-Gate über admin-only Script plus `input_boolean`, nicht über eine Kartenbedingung. Jinja: `u['items']`, `as_timestamp` mit Default, `Undefined` nicht mit `float(0)` fangen. Bericht max. 25 Zeilen und 6000 Byte (`clipped`). Tests offline mit jinja2; im echten HA nicht gesehen.
- `esc()` in Kalender- und Wetter-Templates (`next_event_v5`, `waste_event_v6`, `hero_v5`). Übrige Templates nur Zahlen oder fester Text.

## Bekannte Grenzen

- Nicht-Admins können `shell_command.magguu_dashboard_update` direkt aufrufen. Nicht in YAML schließbar. Marco hat einen Admin-User; die Karte muss nicht an eine User-ID gebunden werden, solange er keine ID ins Repo gibt.
- Neue Dateien und Paketänderungen erreichen HA über **Dashboard aktualisieren** erst mit einem neuen Release plus angehobenem Pin (README „Release-Pin“).
- `pipx run zizmor` in `quality.yml` hat keinen Hash-Pin (pipx kann das nicht; nur CI, gering).
- flock im HA-Container unbestätigt. mkdir-Lock: kleine TOCTOU-Lücke, kein Owner-Token, nur wenn flock fehlt.
- Update-Hinweis: unauthentifizierte GitHub-API (`releases/latest`, `target_commitish`), stündlich, bei Fehler `unbekannt`. Ein Release ohne `--target <volle sha>` liefert einen Branchnamen und damit `unbekannt`. Gibt es ein neueres Release, als in `/config` gepinnt ist, zeigt die Karte „Neues Release“, bis der Pin dort angehoben ist (README „Release-Pin“, Schritt 4).
- Von der Ubuntu-VM kein HA-`/config` und kein Token im Repo. `homeassistant.local:8123` antwortet, `/api/` ohne Token 401. Den installierten Stand sieht Marco nach „Dashboard aktualisieren“ und einem HA-Neustart (neuer REST-Sensor) auf der Karte.
- Frontend-Rasse `setConfig is not a function` nur beim Kaltstart der Overview: lazy `sections`, nicht die Dashboard-Config. Nicht gegen das echte Frontend nachgestellt.
- Im echten HA weiterhin ohne Sichtprüfung: Flex-Umbruch, Navbar-Abstand, Hell-Modus, Kamera-Kachel, Wetter-Kachel.

## CI-Merkpunkte

- `DOCS_DRIFT_MODE=warn`. Konkrete Image-SHAs nicht in `AGENTS.md`; alte Stände nur im Archiv. Live-Website über https://ui.magguu.xyz/api/health , ohne SHA in diesen beiden Kurzdateien.
- CI-Alarm nur Actions, Secrets nie loggen. Issue-Routing liest nie den Issue-Body.
- `magguu-drift.py` nicht übernehmen: die Checks zielen auf Addon/Node/Docker und melden hier einen falschen Button-Fehler. `tools/drift-check.sh` bleibt. `quality.yml` ignoriert Markdown nicht, damit der Drift-Check auch bei reinen Doku-Änderungen läuft.

## Hard-refactor ROI backlog

Stand 6.14.10, kein weiterer Schnitt ohne Beleg:

- Hue-Raumgruppe und Einzelmitglied werden in `magguu_lichter_an` und den Raumzählern beide gezählt. `expand` klappt Hue-Gruppen nicht auf. Nicht geändert: ohne die live `entity_id` der Gruppen wäre das Weglassen der Gruppe ein Unterzählen.
- `taste_kurz` und `taste_lang` prüfen keinen neueren Zeitstempel. Der Schlafzimmer-Schutz bleibt die engere Fassung. Kein Beleg, dass die anderen Tasten einen wiederhergestellten Druck auslösen.
- Fünf Hue-Lichter im Esszimmer stehen nicht in `docs/entities.md`. IDs fehlen, nicht geraten.
