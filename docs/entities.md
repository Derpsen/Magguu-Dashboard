# Verifizierte Home-Assistant-Entitäten

Diese Liste ist die verbindliche Quelle für das Dashboard. Unbekannte Integrationen wie Ring, Nuki, Unraid oder zusätzliche Mediengeräte erst nach Export der echten Entitäts-IDs ergänzen.

## Personen und Smartphone

- `person.magguu`
- `sensor.iphone_von_marco_battery_level`
- `sensor.iphone_von_marco_battery_state`
- `sensor.iphone_von_marco_watch_battery_level`
- `sensor.iphone_von_marco_watch_battery_state`

## Wetter

- `weather.forecast_home`
- `sun.sun` (Sonnenstand-Integration, in HA vorhanden laut Geräteaufnahme 2026-12-20; feste ID der Integration)

## Kalender

- `calendar.abfuhr`
- `calendar.arbeiten`
- `calendar.erinnerungen`
- `calendar.privat`
- `calendar.termine`

## Wohnzimmer

- `climate.wohnzimmer_wohnzimmer_thermostat`
- `sensor.wohnzimmer_wohnzimmer_thermostat_temperatur`
- `sensor.wohnzimmer_wohnzimmer_thermostat_rel_luftfeuchte`
- `binary_sensor.wohnzimmer_wohnzimmer_thermostat_batterie`
- `binary_sensor.wohnzimmer_wohnzimmer_fenster`
- `binary_sensor.wohnzimmer_wohnzimmer_fenster_batterie`
- `binary_sensor.wohnzimmer_wohnzimmer_fenstertur_fensterzustand`
- `binary_sensor.wohnzimmer_wohnzimmer_fenstertur_batterie`
- `sensor.wohnzimmer_wohnzimmer_fenstertur`
- `light.wohnzimmer_wohnzimmer`
- `light.wohnzimmer_hue_play_links`
- `light.wohnzimmer_hue_play_rechts`
- `light.wohnzimmer_licht_fenster`
- `light.wohnzimmer_licht_sideboard`
- `light.computerbereich`
- `switch.wohnzimmer_wohnzimmer_fernseher`
- `switch.wohnzimmer_wohnzimmer_computer`
- `cover.wohnzimmer_wohnzimmer_rollade_links`
- `cover.wohnzimmer_wohnzimmer_rollade_mitte`
- `cover.wohnzimmer_wohnzimmer_rollade_rechts`
- `media_player.av_samsung_soundbar_q90r`

## Esszimmer

- `climate.esszimmer_thermostat`
- `sensor.esszimmer_thermostat_temperatur`
- `sensor.esszimmer_thermostat_rel_luftfeuchte`
- `binary_sensor.esszimmer_thermostat_batterie`
- `binary_sensor.esszimmer_esszimmer_wandtaster_batterie`
- `light.esszimmer_esszimmer`
- `light.esszimmer_signe_gradient`
- `switch.esszimmer_esszimmer_licht`

## Küche

- `binary_sensor.kuche_kuche_fenstertur_fensterzustand`
- `binary_sensor.kuche_kuche_fenstertur_batterie`
- `sensor.kuche_kuche_fenstertur`
- `switch.kuche_kuche_licht`
- `cover.kuche_kuche_rollade`

## Badezimmer

- `climate.badezimmer_badezimmer_thermostat`
- `sensor.badezimmer_badezimmer_thermostat_temperatur`
- `sensor.badezimmer_badezimmer_thermostat_rel_luftfeuchte`
- `binary_sensor.badezimmer_badezimmer_thermostat_batterie`
- `light.badezimmer_badezimmer`
- `light.badezimmer_badezimmer_licht_ch12`
- `light.badezimmer_badezimmer_licht_ch8`
- `light.badezimmer_licht_bad`
- `switch.badezimmer_badezimmer_licht`

## Schlafzimmer

- `climate.schlafzimmer_schlafzimmer_thermostat`
- `sensor.schlafzimmer_schlafzimmer_thermostat_temperatur`
- `sensor.schlafzimmer_schlafzimmer_thermostat_rel_luftfeuchte`
- `binary_sensor.schlafzimmer_schlafzimmer_fenstertur`
- `binary_sensor.schlafzimmer_schlafzimmer_thermostat_batterie`
- `binary_sensor.schlafzimmer_schlafzimmer_fenstertur_batterie`
- `light.schlafzimmer_schlafzimmer`
- `light.schlafzimmer_bett_links`
- `light.schlafzimmer_bett_rechts`
- `switch.schlafzimmer_schlafzimmer_licht`
- `cover.schlafzimmer_schlafzimmer_rollade_links`
- `cover.schlafzimmer_schlafzimmer_rollade_rechts`

## Kinderzimmer

- `climate.kinderzimmer_kinderzimmer_thermostat`
- `sensor.kinderzimmer_kinderzimmer_thermostat_temperatur`
- `sensor.kinderzimmer_kinderzimmer_thermostat_rel_luftfeuchte`
- `binary_sensor.kinderzimmer_kinderzimmer_fenster`
- `binary_sensor.kinderzimmer_kinderzimmer_thermostat_batterie`
- `binary_sensor.kinderzimmer_kinderzimmer_fenster_batterie`
- `light.kinderzimmer_kinderzimmer`
- `light.kinderzimmer_schrank_licht`
- `switch.kinderzimmer_kinderzimmer_licht`
- `cover.kinderzimmer_kinderzimmer_rollade`

## Flur und Sonstiges

- `switch.flur_flur_licht`
- `light.sonstiges_festavia_string_lights`
- `light.sonstiges_sonstiges`
- `binary_sensor.fernbedienung_batterie`

## Homematic-Tasten (Ereignisse)

Belegt durch eine Template-Abfrage in Home Assistant (2026-12-20): 40 echte Tasten, jede mit `press_short`, `press_long_start`, `press_long`, `press_long_release` im Attribut `event_type`. Verwendet von `packages/magguu_ccu_ersatz.yaml`. Die virtuellen Fernbedienungen der Zentrale (RCV-50) sind keine Tasten und fehlen hier bewusst.

Wandtaster Esszimmer (HmIP-WRC6):

- `event.esszimmer_esszimmer_wandtaster_ch1`
- `event.esszimmer_esszimmer_wandtaster_ch2`
- `event.esszimmer_esszimmer_wandtaster_ch3`
- `event.esszimmer_esszimmer_wandtaster_ch4`
- `event.esszimmer_esszimmer_wandtaster_ch5`
- `event.esszimmer_esszimmer_wandtaster_ch6`

Schlafzimmer Licht (beide Ereignisse in HA bestätigt am 2026-12-21; Zuordnung oben/unten konfiguriert, am Gerät noch ungeprüft):

- `event.schlafzimmer_schlafzimmer_licht_ch2` (oben)
- `event.schlafzimmer_schlafzimmer_licht_ch1` (unten)

Kinderzimmer Licht (HmIP-BSM, lokale Tasten):

- `event.kinderzimmer_kinderzimmer_licht_ch1`
- `event.kinderzimmer_kinderzimmer_licht_ch2`

Badezimmer Licht (HmIP-BSL, lokale Tasten; heute ungenutzt):

- `event.badezimmer_badezimmer_licht_ch1`
- `event.badezimmer_badezimmer_licht_ch2`

Fernbedienung (HmIP-RC8; heute ungenutzt):

- `event.fernbedienung_ch1`
- `event.fernbedienung_ch2`
- `event.fernbedienung_ch3`
- `event.fernbedienung_ch4`
- `event.fernbedienung_ch5`
- `event.fernbedienung_ch6`
- `event.fernbedienung_ch7`
- `event.fernbedienung_ch8`

Die übrigen lokalen Aktortasten (BSM, BROLL) liefern ebenfalls Ereignisse; ihre IDs sind hier nicht übertragen und werden erst nach Export ergänzt.

## OpenCCU und Home Assistant

- `sensor.openccu_servicemeldungen`
- `sensor.openccu_alarmmeldungen`
- `sensor.openccu_systemzustand`
- `sensor.openccu_verbindungslatenz`
- `sensor.homematic_ip_zentrale_duty_cycle_level`
- `sensor.homematic_ip_zentrale_carrier_sense_level`
- `sensor.backup_backup_manager_state`
- `sensor.backup_last_successful_automatic_backup`
- `update.home_assistant_core_update`
- `update.home_assistant_operating_system_update`
- `update.home_assistant_supervisor_update`
- `update.hacs_update`
- `update.mushroom_update`
- `update.openccu_system_update`

## Routinen: belegte Bestandsnamen (Fallback, kein Zwang zur Umbenennung)

- `automation.ccu_ersatz_rollade_mitte_hoch_stopp_wandtaster_t3_kurz`
- `automation.ccu_ersatz_rollade_mitte_runter_stopp_wandtaster_t4_kurz`

## Durch dieses Repository erzeugt

- `sensor.magguu_routinen_verlauf` (bis zu zwölf reale Start-Ereignisse, Attribut `starts`)
- `sensor.magguu_routinen` (Status der CCU-Freigabe, Attribut `eintraege` aus YAML-ID und Skript-IDs)

- `shell_command.magguu_dashboard_update`
- `input_text.magguu_dashboard_update_status`
- `input_datetime.magguu_dashboard_letzte_aktualisierung`
- `input_boolean.magguu_ungesehen_bericht_offen`
- `input_boolean.magguu_ccu_ersatz` (`packages/magguu_ccu_ersatz.yaml`)
- `group.magguu_alle_lichter`
- `script.magguu_dashboard_aktualisieren`
- `script.magguu_ungesehen_bericht_anzeigen`
- `script.magguu_alle_lichter_aus`
- `script.magguu_alle_rollladen_auf`
- `script.magguu_alle_rollladen_zu`
- `script.magguu_gute_nacht`
- `script.magguu_haus_verlassen`
- `script.magguu_filmabend`
- `script.magguu_guten_morgen`
- `script.magguu_kochen`
- `script.magguu_besuch`
- `script.magguu_gaming`
- `sensor.magguu_lichter_an`
- `sensor.magguu_offene_fenster`
- `sensor.magguu_updates_verfuegbar`
- `sensor.magguu_nicht_verfuegbar` – Anzahl nicht erreichbarer Lichter/Schalter/Thermostate/Rollläden/Mediaplayer (`unavailable`, ohne Bad-Licht und Festavia); Attribut `entity_ids` ist genau die Liste „Nicht erreichbar“ auf der System-Seite (eine Quelle für Liste, Wartung, Navbar-Badge und „Jetzt wichtig“)
- `sensor.magguu_dashboard_version`
- `sensor.magguu_dashboard_commit` (installierter Commit, vom Installer gestempelt)
- `sensor.magguu_dashboard_main_commit` (REST, öffentliche GitHub-API, stündlich, ohne Token)
- `sensor.magguu_dashboard_update_hinweis` (`aktuell` / `verfuegbar` / `unbekannt`)
- `sensor.magguu_wohnzimmer_temperatur_c`
- `sensor.magguu_esszimmer_temperatur_c`
- `sensor.magguu_badezimmer_temperatur_c`
- `sensor.magguu_schlafzimmer_temperatur_c`
- `sensor.magguu_kinderzimmer_temperatur_c`
- `sensor.magguu_durchschnittstemperatur`
- `sensor.magguu_durchschnitt_luftfeuchtigkeit`
- `sensor.magguu_wohnzimmer_lichter_an`
- `sensor.magguu_esszimmer_lichter_an`
- `sensor.magguu_badezimmer_lichter_an`
- `sensor.magguu_schlafzimmer_lichter_an`
- `sensor.magguu_kinderzimmer_lichter_an`
- `sensor.magguu_kueche_lichter_an`
- `sensor.magguu_flur_lichter_an`
- `sensor.magguu_openccu_meldungstext` – Anzahl der Servicemeldungen ohne Sabotage, Text im Attribut `summary`; nicht verfügbar, wenn die Quelle `sensor.openccu_servicemeldungen` keinen Wert hat und keine Meldung bekannt ist
- `sensor.magguu_wartung_offen` – 0 nur, wenn Updates, nicht erreichbare Geräte, OpenCCU-Meldungen und die zehn Batteriemelder der Thermostate und Fensterkontakte bekannt sind; Attribut `unbekannt` über 0 heißt Mindestwert; Wandtaster, Fernbedienung, iPhone, Watch, Klingel und Kamera zählen nur, wenn sie warnen
- `sensor.magguu_wichtigster_hinweis`
- `sensor.magguu_sicherheitsstatus`
- `sensor.magguu_tageszeit`
- `binary_sensor.magguu_wohnzimmer_oeffnung`
- `binary_sensor.magguu_kueche_oeffnung`
- `binary_sensor.magguu_schlafzimmer_oeffnung`
- `binary_sensor.magguu_kinderzimmer_oeffnung`
- `binary_sensor.magguu_wohnzimmer_heizwarnung`
- `binary_sensor.magguu_schlafzimmer_heizwarnung`
- `binary_sensor.magguu_kinderzimmer_heizwarnung`
- `binary_sensor.magguu_wetterwarnung`
- `binary_sensor.magguu_iphone_akkuwarnung`
- `binary_sensor.magguu_klingel_akkuwarnung`
- `binary_sensor.magguu_kamera_akkuwarnung`
- `binary_sensor.magguu_watch_akkuwarnung`
- `binary_sensor.magguu_abwesenheitswarnung`
- `binary_sensor.magguu_medien_aktiv`

## Ring

Doorbell Vordereingang (keine `camera.*`, kein `binary_sensor` für Klingeln/Bewegung – Home Assistant liefert `event.*`; deaktivierte WiFi-Sensoren bewusst nicht übernommen):

- `button.vordereingang_tur_offnen`
- `event.vordereingang_klingeln`
- `event.vordereingang_gegensprechanlage_entsperren`
- `number.vordereingang_turklingel_lautstarke`
- `number.vordereingang_mikrofon_lautstarke`
- `number.vordereingang_sprach_lautstarke`
- `sensor.vordereingang_batterie`
- `sensor.vordereingang_letzte_aktivitat`

Kinderzimmer-Kamera:

- `camera.kinderzimmer_live_ansicht`
- `number.kinderzimmer_lautstarke`
- `sensor.kinderzimmer_batterie`
- `sensor.kinderzimmer_letzte_aktivitat`

## Magguu-Dienste (TODO: optionales Paket, in HA noch nicht angelegt)

Definiert in `docs/optional/magguu_dienste.yaml` (REST-Sensoren, URLs/Tokens nur per !secret; die GitHub-Deploy-Abfragen auf die öffentlichen Repos laufen ohne Token). Erst aktiv, wenn Homebase das Paket nach /config/packages/ kopiert und die Secrets setzt; bis dahin zeigt die Seite „Magguu-Dienste“ „nicht eingerichtet“.

- `sensor.magguu_bot_status` – MagguuBot GET /api/status (Bearer-Token STATUS_API_TOKEN); Attribute uptimeSeconds, build, webhooks, faq (anonyme FAQ-Nutzung der letzten 7 Tage: windowDays, total, bySource, top mit id/title/count; nur Zähler, keine Nutzerdaten), unseen (Bericht über große ungesehene Plex-Medien: generatedAt, minAgeDays, staleDays, partial, items mit title/library/type/sizeBytes/lastPlayedAt/addedAt; nur Titel, Größe, Bibliothek, letzte Sicht; keine Nutzerdaten, rein lesend)
- `sensor.magguu_website_status` – liest /api/health (status, timestamp); TODO: /api/v1/status ist seit 2026-10-25 öffentlich, hat aber anderes JSON und ist noch nicht angebunden
- `sensor.magguu_bot_letzter_deploy` – letzter `docker.yml`-Run von Derpsen/MagguuBot auf `main` (GitHub API)
- `sensor.magguu_website_letzter_deploy` – letzter `docker.yml`-Run von Derpsen/MagguuUI-Website auf `main` (GitHub API)

## Noch zu ergänzen (nicht verdrahtet, im UI ausgeblendet)

Platzhalter ohne echte IDs – bewusst **nicht** als Live-Widgets im Dashboard gezeigt. Homebase liefert die IDs später; bis dahin keine erfundenen Entity-IDs.

- Nuki-Schloss, Türsensor und Batterie (Entriegeln nur mit Bestätigungsdialog; UI ausgeblendet)
- Unraid- und Docker-Sensoren
- Plex-/Musik-Entitäten (nur `media_player.av_samsung_soundbar_q90r` ist verdrahtet)
- AdGuard-Sensoren
- Strom-, Leistungs- und Kostenentitäten für die Verbrauchsansicht
