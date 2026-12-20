# Schnittplan und Abnahme · Dashboard

Ausgang 5bfd895: 158 Tests, 79 YAML-Dateien, Installations- und Dokuprüfungen grün. Der isolierte Badfix 304d9bc ändert keine Views. Inventur per `validate.load_resolved` für beide Hüllen (je 15 Pfade). Keine HA-Livedaten.

| Pfad | Zu erhaltende Bedienung und Informationen |
|---|---|
| overview | Begrüßung, Wetter, Warnpriorität, Statuslinks, Kalender, aktive Medien, drei Räume, Schnellzugriff, Modi |
| raeume | sechs Räume, Flur/Sonstiges, Geräteaktionen und Modi |
| klima | Raumwerte, Heizregler und 48-Stunden-Verlauf |
| kalender | Arbeit, Abfuhr, Privat, Termine, Wochenansichten |
| sicherheit | Hausstatus, Öffnungen, Klingel, Lautstärke, bestätigtes Öffnen, bedingtes Kamerabild |
| medien | Wiedergabe, Steckdosen mit Bestätigung und Szenen |
| energie | Energieansicht in HA, Messquellen ohne Ersatzwerte |
| system | Wartung, Batterien, Geräte, Updates, Sicherungen, CCU-Freigabe, Bereichslinks |
| dienste | optionale Status- und Builddaten, Webhooks, FAQ und geschützter Bericht |
| wohnzimmer | Licht, Heizung/Verlauf, drei Rollläden, Medien und Steckdosen |
| esszimmer | Licht, Heizung und Verlauf |
| kueche | Schaltlicht und Rollladen |
| badezimmer | Raumlicht, Signalleuchten, Heizung und Verlauf |
| schlafzimmer | Raum- und Bettlicht, Heizung/Verlauf, beide Rollläden |
| kinderzimmer | Raum- und Schranklicht, Heizung/Verlauf, Rollladen |

## Reihenfolge

1. Struktur: In sechs Raumdetails und Klima wiederholen sich zwei Kartenstile. Sieben Raumstapel und beide Kalender nutzen denselben Rahmen. Drei Flex-Reihen in Sicherheit und die Statuskarten in System/Dienste sind ebenfalls identisch. Nur diese Blöcke nach shared/styles auslagern. Schranke: SHA-256 des aufgelösten JSON (sortierte Schlüssel) vor und nach dem Schnitt identisch:

   - mobile 29d890e42c8ce343783d05e0ef7124dc6fe3b93c43655ba3010acd67608e2091
   - tablet a937f6ff0ffb46fe473f68f7247a593d9fd992e29d50fb02d76bbf684169954e

2. Routinen: eigenständiger Pfad, eine gemeinsame Datenquelle für zuletzt gestartete Routinen und Details. Keine Aktionsknöpfe im Verlauf. Laufzeitstatus und Freigabe vom Startzeitpunkt trennen.
3. Design: Midnight in beiden Modi, gemeinsame Typografie und Kanten. `mag_card` als Basis, `hero_v5` für den Start, `page_header_v6` und `room_detail_header_v7` für Seiten und Räume. `room_visual_v5`, `room_action_v5`, `room_link_v5` für Raumzugriff, `quick_v5`, `next_event_v5`, `waste_event_v6` für Aktionen und Kalender. Die feste Navigation, Bestätigungen, Admin-Schranken und alle Geräteziele bleiben erhalten.

Nach jedem Schnitt beide Geräte auflösen und die gesamte lokale Prüfung ausführen. Live offen: Umbruch und Touch am kleinen Handy, Tablet quer, helle/dunkle Darstellung, reale Aktualisierung nach HA-Neustart und Recorder-Verfügbarkeit. Offline-Tests ersetzen diese Abnahme nicht.
