# Magguu Dashboard

Modulares Home-Assistant-Dashboard für Smartphone, Tablet und Desktop.

## Aktueller Stand

Diese Repository-Version (siehe `VERSION`) enthält die moderne Basis mit gemeinsamem Midnight-Design für Home, Räume, Klima, Kalender, Sicherheit, Medien, Energie, System und alle sechs Raumdetailseiten plus Flur/Sonstiges. Mobile und Tablet teilen sich die zentralen Inhaltsmodule; gerätespezifisch bleiben nur die responsiven View-Hüllen. Eine priorisierte „Jetzt wichtig“-Logik, Sicherheits- und Wartungsstatus, kontextabhängige Modi, ein bedingter Medienbereich, eine dynamische Abfuhrkarte und gemeinsame informative Raumheader sind integriert. Die Ring-Klingel am Vordereingang und die Kinderzimmer-Kamera sind verdrahtet. Nuki, Unraid, Plex und AdGuard bleiben bewusst ausgeblendet, bis "Unraid & Server" echte Entitäts-IDs liefert; Platzhalter stehen nur in `docs/entities.md`.

## Voraussetzungen

Installierte Frontend-Erweiterungen:

- Mushroom
- Button Card
- Card Mod
- Mini Graph Card
- Auto Entities
- Navbar Card
- Stack In Card

## Struktur

- `dashboard/magguu-dashboard/` – aktives YAML-Dashboard
- `dashboard/magguu-dashboard/shared/sections/` – gemeinsame Sections (Inhalte aller Seiten) für Mobile und Tablet; nur `max_columns` unterscheidet sich
- `dashboard/magguu-dashboard/shared/cards/` – gemeinsame Inhalte für Home, Räume, Klima, Kalender, Sicherheit, Medien, Energie und System
- `dashboard/magguu-dashboard/shared/rooms/` – gemeinsame responsive Raumdetailseiten
- `dashboard/magguu-dashboard/shared/templates/button_card.yaml` – zentrale UI-Templates
- `packages/` – Template-Sensoren und Hilfslogik
- `VERSION` – einzige Versionsquelle; `packages/magguu_dashboard.yaml` muss denselben Stand haben
- `themes/` – Magguu Midnight Theme
- `docs/entities.md` – verifizierte Entitäts-IDs
- `docs/design.md` – Designanforderungen
- `AGENTS.md` – verbindliche Regeln für Assistenten (Buddy-Hub)
- `TASKS.md` – Roadmap

## Installation in Home Assistant

Das Repository nach `/config/repos/Magguu-Dashboard` klonen und anschließend ausführen:

```bash
cd /config
mkdir -p repos
git clone https://github.com/Derpsen/Magguu-Dashboard.git repos/Magguu-Dashboard
cd repos/Magguu-Dashboard
sh install.sh
```

`install.sh` ergänzt fehlende `packages`-, `themes`- und Magguu-Dashboard-Einträge in `configuration.yaml` (legt vorher ein Backup an und überschreibt vorhandene Keys nicht). Wenn `homeassistant`, `frontend` oder `lovelace` selbst ein `!include` sind, denselben Block manuell setzen:

```yaml
homeassistant:
  packages: !include_dir_named packages

frontend:
  themes: !include_dir_merge_named themes

lovelace:
  dashboards:
    magguu-mobile:
      mode: yaml
      filename: /config/dashboard/magguu-dashboard/mobile/dashboard.yaml
      title: Zuhause Mobile
      icon: mdi:cellphone
      show_in_sidebar: true

    magguu-tablet:
      mode: yaml
      filename: /config/dashboard/magguu-dashboard/tablet/dashboard.yaml
      title: Zuhause Tablet
      icon: mdi:tablet-dashboard
      show_in_sidebar: true
```

## Aktualisieren

**Primär:** Auf der System-Seite **Dashboard aktualisieren**. Das lädt das in `update-ha.sh` gepinnte Release-Archiv (`ARCHIVE_URL`, ein Asset eines Releases dieses Repos) und installiert es nur, wenn die SHA-256 mit `ARCHIVE_SHA256` übereinstimmt; sonst bleibt alles unverändert. Danach Backup und Neuinstallation (`sh`/`curl`/`tar`/`sha256sum`). Das ist der HA-OS-Weg – kein Git-Klon und kein Terminal-Add-on nötig. `main` wird über diesen Weg nicht mehr geladen.

Danach Home Assistant neu starten und die App vollständig neu laden.

Auf der System-Seite zeigt die Karte **Dashboard-Version** die installierte Version mit Commit (z. B. `6.14.10 · 002f170`) und ob es ein neueres Release gibt („Neues Release“). Der Vergleich nutzt die öffentliche GitHub-API (`releases/latest`, ohne Token, höchstens stündlich); ist sie nicht erreichbar, steht dort „Update-Prüfung unbekannt“. Ein Update gilt als eingespielt, wenn dort `aktuell mit Release` steht.

### Release-Pin

Der Button installiert das gepinnte Release, geprüft per SHA-256. Liegt auf GitHub ein neueres Release `vX.Y.Z`, lädt der Updater vorher dessen Release-Asset magguu-dashboard-update.sh (nicht `main`), prüft die SHA-256, die GitHub zum Asset veröffentlicht, und startet nur diese Fassung. Die muss denselben Tag in `RELEASE_TAG` und `ARCHIVE_URL` tragen. Ältere Tags, fehlende Prüfsumme oder eine andere Adresse werden ignoriert; dann bleibt der bisherige Pin. Ein Release-Archiv enthält den Updater des vorherigen Pins, deshalb stellt der laufende Updater sich nach der Installation selbst wieder her.

Neues Release (nur von grünem `main`):

1. `git tag -a vX.Y.Z <sha> -m "Magguu-Dashboard X.Y.Z"`, `git push origin vX.Y.Z`
2. `gh release create vX.Y.Z --target <volle sha> --title X.Y.Z` (die volle SHA ist nötig, der Update-Hinweis liest `target_commitish`)
3. `sh tools/release-pin.sh vX.Y.Z` baut `magguu-dashboard-X.Y.Z.tar.gz` per `git archive`, lädt das Archiv und die gepinnte `update-ha.sh` einmalig als Assets hoch (vorhandene Assets werden nie ersetzt) und schreibt Tag, URL und Prüfsumme in `update-ha.sh`. Committen, CI grün abwarten.
4. Einmalig, nur solange in `/config` noch ein Updater ohne Release-Wechsel liegt (Pin `v6.11.0` und älter): die neue `update-ha.sh` nach `/config/magguu-dashboard-update.sh` bringen. Danach genügt **Dashboard aktualisieren**; der Updater holt sich neuere Fassungen selbst. Auf Home Assistant OS im Terminal-Add-on, mit der vollen SHA des Pin-Commits aus Schritt 3 und der SHA-256 von dessen `update-ha.sh` (`sha256sum update-ha.sh`):

   ```sh
   wget -O /tmp/magguu-update.sh https://raw.githubusercontent.com/Derpsen/Magguu-Dashboard/<pin-sha>/update-ha.sh && echo "<sha256>  /tmp/magguu-update.sh" | sha256sum -c - && cp /tmp/magguu-update.sh /config/magguu-dashboard-update.sh
   ```

   Im Klon geht es auch mit `sh install.sh` bzw. `sh update.sh`. Danach **Dashboard aktualisieren** und Home Assistant neu starten.

`sh tools/release-pin.sh --check vX.Y.Z` vergleicht das hochgeladene Asset mit dem Pin.

### Rückfallweg

- **Letzter Stand zurück:** Jede Installation legt ein Backup unter `/config/backups/magguu-dashboard-<Zeit>/` an (Dashboard-Ordner, Package, Theme). Inhalt zurückkopieren, Home Assistant neu starten.
- **Älteres Release:** `update-ha.sh` mit `sh tools/release-pin.sh vA.B.C` auf ein früheres Release pinnen (Asset existiert, Prüfsumme wird von dort übernommen) und wie Schritt 4 installieren.
- **Asset fehlt oder Prüfsumme passt nicht:** Der Button meldet „Fehlgeschlagen“ und ändert nichts. Mit `--check` prüfen, ob das Asset verändert wurde; nie die Prüfsumme an ein verändertes Asset anpassen, sondern ein neues Release erstellen.
- **Ohne Release (Notfall):** im Klon `sh update.sh` oder `sh install.sh` installiert den Stand des Klons direkt.

**Optional (nur mit Git-Klon):** Im geklonten Repository `sh update.sh` (Fast-Forward, danach Backup und Neuinstallation). Auf Home Assistant OS ohne Klon ist dieser Weg nicht verfügbar.

Dieses Repository ist **kein HACS-Dashboard**: YAML-Dashboards und Packages liegen unter mehreren `/config`-Zielen; HACS verwaltet Frontend-JavaScript unter `www/community`. Installation und Updates laufen über die Skripte bzw. die System-Aktion oben.

## Routinen

Über **Routinen** oder **Letzte Routinen** auf der Startseite. Die Übersicht startet nichts. Sie zeigt für die zehn CCU-Regeln und die zwölf Skripte Raum, Regel und letzten Start in HA-Ortszeit. Die neuesten stehen oben, gruppiert nach Heute, Gestern und Älter, mit relativer Zeit und Uhrzeit. Einträge ohne gültige Startzeit stehen eingeklappt unter **Noch nie gestartet**. Die Startseite zeigt die letzten drei. **Bereit** heißt bei Skripten: gerade nicht in Ausführung. **Gesperrt** betrifft eingeschaltete Automationen bei ausgeschaltetem CCU-Ersatz, **Inaktiv** die separat deaktivierten. Bei fehlender Zuordnung oder unbekannter Freigabe steht **Nicht verfügbar**.

**Verlauf** sammelt ab Installation bis zu zwölf Starts, auch wiederholte. Grundlage sind `automation_triggered` und `script_started`, nicht die letzte Zustandsänderung. Der Sensor speichert nur Zeitpunkt und Entitätsverweis. Ohne restaurierte Daten oder vor geladener Zuordnung bleibt der Verlauf leer. Ein Start ist kein Nachweis für eine Schaltung oder deren Erfolg. Die Übersicht nennt die Regel, nicht einen geratenen Auslöser des letzten Laufs.

## CCU-Programme in Home Assistant

`packages/magguu_ccu_ersatz.yaml` ersetzt die 11 OpenCCU-Programme durch acht Automationen und ergänzt zwei für die Schlafzimmertasten. Alle zehn Aliase beginnen mit „CCU-Ersatz“. Direktverknüpfungen bleiben in der OpenCCU. Alle Automationen laufen nur, wenn `input_boolean.magguu_ccu_ersatz` an ist; neu angelegt ist er aus. Schalter: System-Seite, Karte **CCU-Programme** (Umschalten im Detaildialog).

**Bad-Leuchtringe** (ersetzt die CCU-Programme 1–4, eine Automation mit Sollzustand). Sie läuft bei Bad-Licht an/aus (`switch.badezimmer_badezimmer_licht`), Sonnenauf- und -untergang (`sun.sun`), HA-Start und beim Einschalten von **CCU-Programme**.

| Bad-Licht | Sonne | Ring oben (Kanal 8) | Ring unten (Kanal 12) |
|---|---|---|---|
| an | egal | Rot 100 % | Rot 100 % |
| aus | unter dem Horizont | 5 % | 5 % |
| aus | über dem Horizont | aus | aus |

Beim Einschalten prüft HA die beiden Ringe nach 300 ms. Nur ausgeschaltete, zu dunkle oder nicht als rot gemeldete Ringe erhalten Rot mit 100 % Helligkeit. Beim Ausschalten regelt HA sofort nach: nachts 5 % ohne Farbvorgabe, tagsüber aus. Die gemeldeten Helligkeitswerte 12 und 13 auf der Skala bis 255 gelten beide als 5 %.

Weil die Direktverknüpfungen ihren Zustand verzögert melden können, prüft HA nach dem ersten Durchgang genau einmal nach: beim Einschalten nach weiteren 900 ms, beim Ausschalten nach 1,2 s. HA prüft je Ring die Freigabe, den aktuellen Schalter, den Ringzustand und bei ausgeschaltetem Hauptlicht den Sonnenstand. Korrekte oder nicht erreichbare Ringe werden übersprungen. Schnelles Umschalten ersetzt den laufenden Abgleich. Bei Sonnenwechsel, HA-Start oder Freigabe erfolgt nur ein Abgleich bei ausgeschaltetem Hauptlicht und bekannten Zuständen beider Ringe.

Die Hue-Lampe „Licht Bad“ hängt am selben Schalter und ist bei Aus nicht erreichbar; das ist normal.

| Nr. | Auslöser | Aktion |
|---|---|---|
| 5 | Kinderzimmer Taste 2 lang | Kinderzimmer-Rollladen auf 100 % (offen) |
| 6 | Kinderzimmer Taste 1 lang | Kinderzimmer-Rollladen auf 0 % (zu) |
| 7 | Esszimmer-Wandtaster T1 kurz | Zuerst Hue in Wohn- und Esszimmer aus, danach beide Homematic-Lichtschalter in Esszimmer und Küche aus – auch bei einem Hue-Fehler |
| 8 | Wandtaster T2 kurz | Hue Wohnzimmer und Esszimmer an, 100 % |
| 9 | Wandtaster T2 lang | Hue Wohnzimmer und Esszimmer 50 % |
| 10 | Wandtaster T3 kurz | Rollläden Küche und Wohnzimmer links, Mitte, rechts: fährt einer, stoppen alle vier, sonst alle zu |
| 11 | Wandtaster T4 kurz | dieselben vier: fährt einer, stoppen alle, sonst alle auf |

**Schlafzimmer:** Ein langer Druck oben (Kanal 2) öffnet beide Rollläden, unten (Kanal 1) schließt er beide. **Die Rollläden schließen auch bei offener Fenstertür.** Fährt bereits einer, stoppt ein neuer langer Druck auf eine der beiden Tasten beide Rollläden. Halten und Loslassen lösen keinen weiteren Befehl aus. Kurzer Druck und Licht bleiben unverändert. Die Zuordnung der Kanäle zu den physischen Tasten ist noch nicht geprüft.

Die beiden Hue-Ziele sind `light.wohnzimmer_wohnzimmer` und `light.esszimmer_esszimmer`.

Lange Drücke lösen auf `press_long_start` aus, einmal pro Druck. Die Fernbedienung (RC8) und die Bad-Tasten sind nicht belegt.

Umstellen und testen:

1. In der OpenCCU die 11 Programme deaktivieren (nicht löschen). Direktverknüpfungen nicht ändern.
2. Auf der System-Seite **CCU-Programme** einschalten.
3. Prüfen: Wandtaster T2 kurz (Hue Wohn- und Esszimmer hell), T2 lang (50 %), T1 kurz (beide Hue-Gruppen sowie Esszimmer- und Küchenlicht aus), T3/T4 kurz, Kinderzimmer Taste 1 und 2 lang, Bad-Licht ein (Rotprüfung nach 300 ms) und aus (sofort nachts 5 %, tagsüber aus). Prüfen, dass die Ringe auch nach der Nachkontrolle richtig leuchten. T3/T4: Küche und alle drei Wohnzimmer-Rollläden fahren gemeinsam; erneut drücken während der Fahrt stoppt alle vier. Jede Automation zeigt unter **Einstellungen → Automationen** ihre Ablaufverfolgung.
4. Sonnenauf- und -untergang am nächsten Tag kontrollieren.

Zurück: **CCU-Programme** ausschalten und die CCU-Programme wieder aktivieren.

## Docs drift

Docs dürfen dem Repo nicht widersprechen. `bash tools/docs-drift.sh` meldet veraltete Begriffe (Regeln: `.github/docs-drift-rules.txt`), `python3 tools/docs-sync.py` prüft, dass in README, AGENTS, TASKS und `docs/design.md` genannte Pfade existieren (Konfiguration: `.github/docs-sync.txt`). Version, `docs/entities.md` und Custom-Card-Liste prüft weiter `validate.py`, gesperrte Namen `tools/drift-check.sh`. Der wöchentliche Workflow `docs-drift.yml` führt beide Skripte aus; die Repository-Variable `DOCS_DRIFT_MODE` wählt `issue` (Standard, wenn nicht gesetzt: ein deduplizierter „Docs-Drift“-Issue, wird bei sauberem Lauf geschlossen), `warn` (Annotationen bei jedem Push/PR, nie ein roter Lauf oder Issue) oder `fail`. Seit 2026-10-26 ist die Variable auf `warn` gesetzt. Beide Skripte laufen auch im Pre-push-Hook.

## Git pre-push hook

Enable the in-repo pre-push checks once per checkout: `git config core.hooksPath .githooks`
