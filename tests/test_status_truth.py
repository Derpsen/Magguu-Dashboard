"""Fehlende Zustände dürfen nicht als sicher, geschlossen oder ruhig erscheinen."""
from __future__ import annotations

import json
import shutil
import subprocess
import unittest
from pathlib import Path

import jinja2

from validate import load_resolved, load_yaml

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = load_yaml(ROOT / "packages/magguu_dashboard.yaml")
SHARED = ROOT / "dashboard/magguu-dashboard/shared"
CLOSED = {
    "binary_sensor.wohnzimmer_wohnzimmer_fenster": "off",
    "sensor.wohnzimmer_wohnzimmer_fenstertur": "closed",
    "binary_sensor.wohnzimmer_wohnzimmer_fenstertur_fensterzustand": "off",
    "sensor.kuche_kuche_fenstertur": "closed",
    "binary_sensor.kuche_kuche_fenstertur_fensterzustand": "off",
    "binary_sensor.schlafzimmer_schlafzimmer_fenstertur": "off",
    "binary_sensor.kinderzimmer_kinderzimmer_fenster": "off",
}
RINGS = (
    "light.badezimmer_badezimmer_licht_ch8",
    "light.badezimmer_badezimmer_licht_ch12",
)


def entry(unique_id: str) -> dict:
    for block in PACKAGE["template"]:
        for kind in ("sensor", "binary_sensor"):
            for item in block.get(kind, []):
                if item.get("unique_id") == unique_id:
                    return item
    raise AssertionError(unique_id)


def is_number(value) -> bool:
    if isinstance(value, bool) or value is None:
        return False
    try:
        float(value)
    except (TypeError, ValueError):
        return False
    return True


class Box:
    def __init__(self, entity_id: str, state: str) -> None:
        self.entity_id = entity_id
        self.state = state


def render(template: str, values: dict, groups: dict | None = None, entity: str | None = None) -> str:
    groups = groups or {}

    def states(entity_id: str) -> str:
        raw = values.get(entity_id, "unknown")
        return raw if isinstance(raw, str) else "unknown"

    def expand(target):
        ids = [target] if isinstance(target, str) else list(target)
        found = []
        pending = list(ids)
        while pending:
            entity_id = pending.pop(0)
            if entity_id in groups:
                pending = groups[entity_id] + pending
                continue
            if entity_id in values and isinstance(values[entity_id], str):
                found.append(Box(entity_id, values[entity_id]))
        return found

    env = jinja2.Environment(undefined=jinja2.StrictUndefined)
    env.filters["is_number"] = is_number
    env.globals.update(
        states=states,
        is_state=lambda entity_id, expected: states(entity_id) == expected,
        state_attr=lambda entity_id, key: values[entity_id].get(key) if isinstance(values.get(entity_id), dict) else None,
        expand=expand,
    )
    return env.from_string(template).render(entity=entity).strip()


def run_js(template: str, states: dict) -> str:
    body = template.strip()[3:-3]
    script = (
        "const [states] = JSON.parse(process.argv[1]);"
        "const fn = new Function('hass','states','entity','user','variables','html','helpers', "
        + json.dumps(body)
        + ");"
        "process.stdout.write(String(fn({config:{time_zone:'Europe/Berlin'}}, states, undefined, {}, {}, () => '', {})));"
    )
    result = subprocess.run(
        [shutil.which("node") or "node", "-e", script, json.dumps([states])],
        check=True, capture_output=True, text=True, timeout=30,
    )
    return result.stdout


def walk(node):
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from walk(value)
    elif isinstance(node, list):
        for item in node:
            yield from walk(item)


class SecurityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.sensor = entry("magguu_sicherheitsstatus")

    def values(self, **overrides) -> dict:
        base = {
            "sensor.openccu_alarmmeldungen": "0",
            "sensor.magguu_openccu_meldungstext": "0",
            "sensor.magguu_offene_fenster": "0",
            "binary_sensor.magguu_abwesenheitswarnung": "off",
        }
        base.update(overrides)
        return base

    def test_missing_alarm_is_not_reported_as_safe(self) -> None:
        values = self.values(**{"sensor.openccu_alarmmeldungen": "unavailable"})
        self.assertEqual(render(self.sensor["state"], values), "pruefen")
        summary = render(self.sensor["attributes"]["summary"], values)
        self.assertIn("Alarmmeldungen sind nicht verfügbar", summary)
        self.assertNotIn("alle überwachten Öffnungen geschlossen", summary)
        self.assertEqual(render(self.sensor["icon"], values), "mdi:shield-half-full")

    def test_missing_opening_count_is_not_reported_as_safe(self) -> None:
        values = self.values(**{"sensor.magguu_offene_fenster": "unavailable"})
        self.assertEqual(render(self.sensor["state"], values), "pruefen")
        self.assertIn("Öffnungen sind nicht verfügbar", render(self.sensor["attributes"]["summary"], values))

    def test_known_clear_state_stays_safe(self) -> None:
        values = self.values()
        self.assertEqual(render(self.sensor["state"], values), "sicher")
        self.assertIn("geschlossen", render(self.sensor["attributes"]["summary"], values))
        self.assertEqual(render(self.sensor["icon"], values), "mdi:shield-check-outline")

    def test_known_alarm_stays_critical(self) -> None:
        values = self.values(**{"sensor.openccu_alarmmeldungen": "2"})
        self.assertEqual(render(self.sensor["state"], values), "kritisch")
        self.assertIn("2 Alarmmeldung", render(self.sensor["attributes"]["summary"], values))

    def test_opening_count_is_unavailable_while_a_source_is_unknown(self) -> None:
        sensor = entry("magguu_offene_fenster")
        unknown_door = dict(CLOSED)
        unknown_door["sensor.wohnzimmer_wohnzimmer_fenstertur"] = "unknown"
        unknown_door["binary_sensor.wohnzimmer_wohnzimmer_fenstertur_fensterzustand"] = "unavailable"
        self.assertEqual(render(sensor["availability"], unknown_door), "False")
        self.assertEqual(render(sensor["availability"], CLOSED), "True")
        self.assertEqual(render(sensor["state"], CLOSED), "0")

    def test_security_cards_do_not_turn_green_without_a_number(self) -> None:
        section = load_resolved(SHARED / "sections/sicherheit.yaml", ROOT)
        cards = [c for c in walk(section) if c.get("type") == "custom:mushroom-template-card"]
        openings = next(c for c in cards if c["entity"] == "sensor.magguu_offene_fenster")
        openccu = next(c for c in cards if c["entity"] == "sensor.openccu_servicemeldungen")
        self.assertNotEqual(render(openings["icon_color"], {"sensor.magguu_offene_fenster": "unavailable"}, entity=openings["entity"]), "green")
        self.assertNotEqual(
            render(openccu["icon_color"], {
                "sensor.openccu_alarmmeldungen": "unavailable",
                "sensor.magguu_openccu_meldungstext": "unavailable",
            }),
            "green",
        )
        text = render(openccu["secondary"], {
            "sensor.openccu_alarmmeldungen": "unavailable",
            "sensor.magguu_openccu_meldungstext": "0",
        })
        self.assertNotIn("Keine Meldungen", text)
        system = load_resolved(SHARED / "sections/system.yaml", ROOT)
        service = next(c for c in walk(system) if c.get("entity") == "sensor.openccu_servicemeldungen")
        self.assertNotEqual(render(service["icon_color"], {"sensor.magguu_openccu_meldungstext": "unavailable"}), "green")

    def test_hero_does_not_call_an_unknown_opening_count_closed(self) -> None:
        templates = load_yaml(SHARED / "templates/button_card.yaml")
        chips = templates["hero_v5"]["custom_fields"]["chips"]
        out = run_js(chips, {"sensor.magguu_offene_fenster": {"state": "unavailable"},
                             "sensor.magguu_lichter_an": {"state": "0"}})
        self.assertNotIn("Alles zu", out)
        self.assertNotIn("NaN", out)
        self.assertIn("—", out)


class LivingRoomOpeningTests(unittest.TestCase):
    def setUp(self) -> None:
        self.sensor = entry("magguu_wohnzimmer_oeffnung")

    def test_unknown_door_is_not_available_as_closed(self) -> None:
        values = {
            "binary_sensor.wohnzimmer_wohnzimmer_fenster": "off",
            "sensor.wohnzimmer_wohnzimmer_fenstertur": "unknown",
            "binary_sensor.wohnzimmer_wohnzimmer_fenstertur_fensterzustand": "unavailable",
        }
        self.assertEqual(render(self.sensor["availability"], values), "False")

    def test_known_closed_openings_are_off(self) -> None:
        values = {
            "binary_sensor.wohnzimmer_wohnzimmer_fenster": "off",
            "sensor.wohnzimmer_wohnzimmer_fenstertur": "closed",
            "binary_sensor.wohnzimmer_wohnzimmer_fenstertur_fensterzustand": "off",
        }
        self.assertEqual(render(self.sensor["availability"], values), "True")
        self.assertEqual(render(self.sensor["state"], values), "False")

    def test_open_window_stays_open_when_the_door_is_unknown(self) -> None:
        values = {
            "binary_sensor.wohnzimmer_wohnzimmer_fenster": "on",
            "sensor.wohnzimmer_wohnzimmer_fenstertur": "unknown",
            "binary_sensor.wohnzimmer_wohnzimmer_fenstertur_fensterzustand": "unavailable",
        }
        self.assertEqual(render(self.sensor["availability"], values), "True")
        self.assertEqual(render(self.sensor["state"], values), "True")

    def test_cover_scripts_only_close_when_the_opening_is_off(self) -> None:
        scripts = PACKAGE["script"]
        for name in ("magguu_gute_nacht", "magguu_filmabend"):
            text = str(scripts[name])
            self.assertIn("is_state('binary_sensor.magguu_wohnzimmer_oeffnung', 'off')", text)


class AbsenceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.sensor = entry("magguu_abwesenheitswarnung")
        self.groups = {"group.magguu_alle_lichter": [
            "light.badezimmer_badezimmer_licht_ch8",
            "light.badezimmer_badezimmer_licht_ch12",
            "switch.kuche_kuche_licht",
        ]}

    def test_night_rings_alone_do_not_warn_while_away(self) -> None:
        values = {
            "person.magguu": "not_home",
            "sensor.magguu_offene_fenster": "0",
            "light.badezimmer_badezimmer_licht_ch8": "on",
            "light.badezimmer_badezimmer_licht_ch12": "on",
            "switch.kuche_kuche_licht": "off",
        }
        self.assertEqual(render(self.sensor["state"], values, self.groups), "False")
        self.assertEqual(render(self.sensor["attributes"]["summary"], values, self.groups), "")

    def test_another_light_still_warns_while_away(self) -> None:
        values = {
            "person.magguu": "not_home",
            "sensor.magguu_offene_fenster": "0",
            "light.badezimmer_badezimmer_licht_ch8": "on",
            "light.badezimmer_badezimmer_licht_ch12": "off",
            "switch.kuche_kuche_licht": "on",
        }
        self.assertEqual(render(self.sensor["state"], values, self.groups), "True")
        self.assertEqual(render(self.sensor["attributes"]["summary"], values, self.groups), "1 Licht(er) an")

    def test_group_still_contains_the_rings(self) -> None:
        entities = PACKAGE["group"]["magguu_alle_lichter"]["entities"]
        for ring in RINGS:
            self.assertIn(ring, entities)


class MaintenanceTests(unittest.TestCase):
    def test_homematic_battery_is_named_in_the_summary(self) -> None:
        sensor = entry("magguu_wartung_offen")
        values = {
            "sensor.magguu_updates_verfuegbar": "0",
            "sensor.magguu_nicht_verfuegbar": "0",
            "sensor.magguu_openccu_meldungstext": "0",
            "binary_sensor.magguu_iphone_akkuwarnung": "off",
            "binary_sensor.magguu_watch_akkuwarnung": "off",
            "binary_sensor.magguu_klingel_akkuwarnung": "off",
            "binary_sensor.magguu_kamera_akkuwarnung": "off",
            "binary_sensor.fernbedienung_batterie": "on",
            "binary_sensor.badezimmer_badezimmer_thermostat_batterie": "off",
        }
        self.assertEqual(render(sensor["state"], values), "1")
        summary = render(sensor["attributes"]["summary"], values)
        self.assertIn("1 Homematic-Batterie(n) niedrig", summary)
        self.assertNotIn("Keine Wartung nötig", summary)


if __name__ == "__main__":
    unittest.main()
