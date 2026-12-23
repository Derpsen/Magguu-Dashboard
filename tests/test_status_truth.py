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
        return raw if isinstance(raw, str) else raw.get("state", "unknown")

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
        is_number=is_number,
        as_timestamp=lambda value, default=None: default,
        today_at=lambda *args: None,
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


def evaluate(unique_id: str, values: dict, groups: dict | None = None) -> dict:
    """Wie Home Assistant: nicht verfügbar heißt auch keine Attribute."""
    item = entry(unique_id)
    if render(item.get("availability", "True"), values, groups) != "True":
        return {"state": "unavailable"}
    state = render(item["state"], values, groups)
    result = {"state": {"True": "on", "False": "off"}.get(state, state)}
    for key, template in item.get("attributes", {}).items():
        result[key] = render(template, values, groups)
    return result


SERVICE_SOURCE = "sensor.openccu_servicemeldungen"
# Maßgeblich für die Wartung: ohne diese Meldungen ist „0“ keine ehrliche Aussage.
BATTERIES = (
    "binary_sensor.badezimmer_badezimmer_thermostat_batterie",
    "binary_sensor.esszimmer_thermostat_batterie",
    "binary_sensor.kinderzimmer_kinderzimmer_fenster_batterie",
    "binary_sensor.kinderzimmer_kinderzimmer_thermostat_batterie",
    "binary_sensor.kuche_kuche_fenstertur_batterie",
    "binary_sensor.schlafzimmer_schlafzimmer_fenstertur_batterie",
    "binary_sensor.schlafzimmer_schlafzimmer_thermostat_batterie",
    "binary_sensor.wohnzimmer_wohnzimmer_fenster_batterie",
    "binary_sensor.wohnzimmer_wohnzimmer_fenstertur_batterie",
    "binary_sensor.wohnzimmer_wohnzimmer_thermostat_batterie",
)
# Zählen nur, wenn sie warnen: mobil, akkubetrieben oder nur beim Tastendruck aktiv.
OPTIONAL = (
    "binary_sensor.esszimmer_esszimmer_wandtaster_batterie",
    "binary_sensor.fernbedienung_batterie",
    "binary_sensor.magguu_iphone_akkuwarnung",
    "binary_sensor.magguu_watch_akkuwarnung",
    "binary_sensor.magguu_klingel_akkuwarnung",
    "binary_sensor.magguu_kamera_akkuwarnung",
)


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
        self.assertIn("Nicht alle Öffnungen bekannt", render(self.sensor["attributes"]["summary"], values))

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


class House(unittest.TestCase):
    """Rechnet das Haus von den Rohquellen bis zu den Sammelsensoren durch."""

    GROUPS = {"group.magguu_alle_lichter": [*RINGS, "switch.kuche_kuche_licht"]}
    LOST = {"binary_sensor.kinderzimmer_kinderzimmer_fenster": "unavailable"}
    OPEN = {"binary_sensor.schlafzimmer_schlafzimmer_fenstertur": "on"}
    LIGHT = {"switch.kuche_kuche_licht": "on"}

    def house(self, *changes: dict, person: str = "not_home") -> dict:
        values = {
            **CLOSED,
            "person.magguu": person,
            "sensor.openccu_alarmmeldungen": "0",
            SERVICE_SOURCE: "0",
            "sensor.magguu_nicht_verfuegbar": "0",
            "sensor.magguu_updates_verfuegbar": "0",
            "switch.kuche_kuche_licht": "off",
            **{battery: "off" for battery in BATTERIES},
            # Normalbetrieb: zeitweise abwesende Geräte liefern keinen Wert.
            **{battery: "unavailable" for battery in OPTIONAL},
            **{ring: "on" for ring in RINGS},
        }
        for change in changes:
            values.update(change)
        for entity_id in ("sensor.magguu_offene_fenster", "sensor.magguu_openccu_meldungstext",
                          "sensor.magguu_wartung_offen", "binary_sensor.magguu_abwesenheitswarnung",
                          "sensor.magguu_sicherheitsstatus", "sensor.magguu_wichtigster_hinweis"):
            values[entity_id] = self.evaluate(entity_id.split(".")[1], values)
        return values

    def evaluate(self, unique_id: str, values: dict) -> dict:
        return evaluate(unique_id, values, self.GROUPS)


class PartialOutageTests(House):
    """Von den Kontakten bis zur Karte: bekannt offen schlägt unbekannt."""

    def test_every_single_contact_may_fail_without_hiding_an_open_one(self) -> None:
        contacts = {
            "wz_fenster": ["binary_sensor.wohnzimmer_wohnzimmer_fenster"],
            "wz_tuer": ["sensor.wohnzimmer_wohnzimmer_fenstertur",
                        "binary_sensor.wohnzimmer_wohnzimmer_fenstertur_fensterzustand"],
            "kueche": ["sensor.kuche_kuche_fenstertur", "binary_sensor.kuche_kuche_fenstertur_fensterzustand"],
            "schlafzimmer": ["binary_sensor.schlafzimmer_schlafzimmer_fenstertur"],
            "kinderzimmer": ["binary_sensor.kinderzimmer_kinderzimmer_fenster"],
        }
        for lost, ids in contacts.items():
            for gone in ("unknown", "unavailable"):
                missing = {entity_id: gone for entity_id in ids}
                counter = self.house(missing)["sensor.magguu_offene_fenster"]
                self.assertEqual(counter, {"state": "unavailable"}, (lost, gone))
                for other, other_ids in contacts.items():
                    if other == lost:
                        continue
                    value = "on" if other_ids[0].startswith("binary_sensor") else "tilted"
                    counter = self.house(missing, {other_ids[0]: value})["sensor.magguu_offene_fenster"]
                    self.assertEqual(counter, {"state": "1", "unbekannt": "1"}, (lost, gone, other))

    def test_one_of_two_door_channels_is_enough(self) -> None:
        values = self.house({"sensor.kuche_kuche_fenstertur": "unavailable"})
        self.assertEqual(values["sensor.magguu_offene_fenster"], {"state": "0", "unbekannt": "0"})

    def test_open_contact_warns_while_another_is_unknown(self) -> None:
        values = self.house(self.LOST, self.OPEN)
        warning = values["binary_sensor.magguu_abwesenheitswarnung"]
        self.assertEqual(warning["state"], "on")
        self.assertEqual(warning["summary"], "1 Öffnung(en) offen · nicht alle Öffnungen bekannt")
        self.assertEqual(values["sensor.magguu_sicherheitsstatus"]["state"], "kritisch")
        self.assertEqual(values["sensor.magguu_wichtigster_hinweis"]["state"], "abwesend")

    def test_light_warns_while_a_contact_is_unknown(self) -> None:
        values = self.house(self.LOST, self.LIGHT)
        warning = values["binary_sensor.magguu_abwesenheitswarnung"]
        self.assertEqual(warning["state"], "on")
        self.assertEqual(warning["summary"], "1 Licht(er) an · nicht alle Öffnungen bekannt")
        self.assertEqual(values["sensor.magguu_sicherheitsstatus"]["state"], "kritisch")

    def test_unknown_contact_alone_is_never_all_clear(self) -> None:
        for person in ("home", "not_home"):
            values = self.house(self.LOST, person=person)
            security = values["sensor.magguu_sicherheitsstatus"]
            self.assertEqual(security["state"], "pruefen", person)
            self.assertIn("Nicht alle Öffnungen bekannt", security["summary"])
            hint = values["sensor.magguu_wichtigster_hinweis"]
            self.assertEqual(hint["state"], "oeffnungen", person)
            self.assertEqual(hint["summary"], "Nicht alle Öffnungen bekannt")
        self.assertEqual(values["binary_sensor.magguu_abwesenheitswarnung"], {"state": "unavailable"})

    def test_at_home_the_absence_warning_is_simply_off(self) -> None:
        values = self.house(self.LOST, self.LIGHT, person="home")
        self.assertEqual(values["binary_sensor.magguu_abwesenheitswarnung"]["state"], "off")

    def test_unknown_person_keeps_the_warning_unavailable(self) -> None:
        values = self.house(self.OPEN, person="unknown")
        self.assertEqual(values["binary_sensor.magguu_abwesenheitswarnung"], {"state": "unavailable"})

    def test_healthy_house_is_unchanged(self) -> None:
        values = self.house()
        self.assertEqual(values["binary_sensor.magguu_abwesenheitswarnung"], {"state": "off", "summary": ""})
        self.assertEqual(values["sensor.magguu_sicherheitsstatus"]["state"], "sicher")
        self.assertEqual(values["sensor.magguu_wichtigster_hinweis"]["state"], "alles_ok")
        values = self.house(self.OPEN, person="home")
        self.assertEqual(values["sensor.magguu_sicherheitsstatus"]["summary"], "1 Fenster oder Türen geöffnet")
        self.assertEqual(values["sensor.magguu_wichtigster_hinweis"]["summary"], "1 Fenster oder Türen geöffnet")

    def test_partial_count_is_marked_as_partial_everywhere(self) -> None:
        values = self.house(self.LOST, self.OPEN, person="home")
        text = "1 Fenster oder Türen geöffnet · nicht alle Öffnungen bekannt"
        self.assertEqual(values["sensor.magguu_sicherheitsstatus"]["summary"], text)
        self.assertEqual(values["sensor.magguu_wichtigster_hinweis"]["summary"], text)
        section = load_resolved(SHARED / "sections/sicherheit.yaml", ROOT)
        tile = next(c for c in walk(section) if c.get("entity") == "sensor.magguu_offene_fenster"
                    and c.get("primary") == "Öffnungen")
        self.assertEqual(render(tile["secondary"], values, entity=tile["entity"]), "Mindestens 1 geöffnet")
        healthy = self.house(self.OPEN, person="home")
        self.assertEqual(render(tile["secondary"], healthy, entity=tile["entity"]), "1 geöffnet")

    def test_hero_pill_marks_a_partial_count(self) -> None:
        chips = load_yaml(SHARED / "templates/button_card.yaml")["hero_v5"]["custom_fields"]["chips"]
        for unknown, shown in ((1, "mind. 1 offen"), (0, ">1 offen"), (None, ">1 offen")):
            out = run_js(chips, {"sensor.magguu_offene_fenster": {"state": "1", "attributes": {"unbekannt": unknown}}})
            self.assertIn(shown, out.replace("</ha-icon>", ">"))

    def test_attention_card_does_not_claim_an_open_window(self) -> None:
        section = load_resolved(SHARED / "sections/attention.yaml", ROOT)
        card = next(c for c in walk(section) if c.get("entity") == "sensor.magguu_offene_fenster")
        self.assertEqual(render(card["primary"], self.house(self.LOST), entity=card["entity"]), "Öffnungen prüfen")
        self.assertEqual(render(card["primary"], self.house(self.OPEN), entity=card["entity"]),
                         "Fenster oder Türen geöffnet")

    def test_window_column_names_the_missing_contact_state(self) -> None:
        section = load_resolved(SHARED / "sections/hinweise.yaml", ROOT)
        shown = [c["card"] for c in walk(section) if c.get("type") == "conditional"
                 and c["conditions"] == [{"entity": "sensor.magguu_offene_fenster", "state": "unavailable"}]]
        self.assertEqual(len(shown), 1)
        self.assertEqual(shown[0]["primary"], "Nicht alle Öffnungen bekannt")
        self.assertNotEqual(shown[0]["icon_color"], "green")


MISSING = {"unknown": "unknown", "unavailable": "unavailable", "Entität fehlt": None}


class GreenNeedsProofTests(unittest.TestCase):
    """Grün nur bei ausdrücklich gutem Wert, ohne Wert grau mit Text (6.14.9)."""

    SECURITY = "sensor.magguu_sicherheitsstatus"
    CARE = "sensor.magguu_wartung_offen"
    SERVICE = "sensor.openccu_servicemeldungen"
    COUNT = "sensor.magguu_openccu_meldungstext"
    ALARM = "sensor.openccu_alarmmeldungen"

    def card(self, path: str, entity: str) -> dict:
        found = [c for c in walk(load_resolved(SHARED / path, ROOT))
                 if c.get("entity") == entity and c.get("type") == "custom:mushroom-template-card"]
        self.assertEqual(len(found), 1, (path, entity))
        return found[0]

    def shown(self, card: dict, values: dict) -> tuple[str, str]:
        text = " | ".join(render(card[key], values, entity=card["entity"]) for key in ("primary", "secondary"))
        self.assertNotIn("None", text)
        return render(card["icon_color"], values, entity=card["entity"]), text

    def without(self, values: dict, entity: str, gone: str | None) -> dict:
        rest = {key: value for key, value in values.items() if key != entity}
        return rest if gone is None else {**rest, entity: gone}

    def test_security_cards(self) -> None:
        safe = {self.SECURITY: {"state": "sicher", "summary": "Keine Alarmmeldung"}}
        check = {self.SECURITY: {"state": "pruefen", "summary": "1 Fenster oder Türen geöffnet"}}
        alarm = {self.SECURITY: {"state": "kritisch", "summary": "1 Alarmmeldung(en) – sofort prüfen"}}
        for path in ("sections/sicherheit.yaml", "sections/system.yaml", "cards/status-shortcuts.yaml"):
            card = self.card(path, self.SECURITY)
            self.assertEqual(self.shown(card, safe)[0], "green", path)
            for values, color, text in ((check, "orange", "1 Fenster"), (alarm, "red", "1 Alarmmeldung")):
                self.assertEqual(self.shown(card, values)[0], color, path)
                self.assertIn(text, self.shown(card, values)[1], path)
            for label, gone in MISSING.items():
                color, text = self.shown(card, self.without(safe, self.SECURITY, gone))
                self.assertEqual(color, "grey", (path, label))
                self.assertIn("Status nicht verfügbar", text, (path, label))
                self.assertNotRegex(text, "grünen Bereich|alles zu", (path, label))

    def test_maintenance_cards(self) -> None:
        good = {self.CARE: {"state": "0", "summary": "Keine Wartung nötig"}}
        due = {self.CARE: {"state": "2", "summary": "2 Updates"}}
        for path in ("sections/system.yaml", "cards/status-shortcuts.yaml"):
            card = self.card(path, self.CARE)
            self.assertEqual(self.shown(card, good)[0], "green", path)
            self.assertEqual(render(card["icon"], good, entity=self.CARE), "mdi:check-decagram-outline")
            self.assertEqual(self.shown(card, due)[0], "orange", path)
            self.assertIn("2 Updates", self.shown(card, due)[1])
            self.assertEqual(render(card["icon"], due, entity=self.CARE), "mdi:tools")
            for label, gone in MISSING.items():
                values = self.without(good, self.CARE, gone)
                color, text = self.shown(card, values)
                self.assertEqual(color, "grey", (path, label))
                self.assertIn("Status nicht verfügbar", text, (path, label))
                self.assertNotIn("System gepflegt", text, (path, label))
                self.assertEqual(render(card["icon"], values, entity=self.CARE), "mdi:help-circle-outline")

    def test_radio_cards(self) -> None:
        for entity, levels in (
            ("sensor.homematic_ip_zentrale_duty_cycle_level", (("0", "green"), ("50", "orange"), ("80", "red"))),
            ("sensor.homematic_ip_zentrale_carrier_sense_level", (("0", "green"), ("20", "orange"), ("50", "red"))),
        ):
            card = self.card("sections/system.yaml", entity)
            for value, color in levels:
                self.assertEqual(self.shown(card, {entity: value})[0], color, (entity, value))
            for label, gone in MISSING.items():
                color, text = self.shown(card, self.without({}, entity, gone))
                self.assertEqual(color, "grey", (entity, label))
                self.assertIn("Nicht verfügbar", text, (entity, label))

    def test_openccu_message_cards(self) -> None:
        clear = {self.ALARM: "0", self.SERVICE: "0",
                 self.COUNT: {"state": "0", "summary": "Keine Servicemeldungen"}}
        service = {**clear, self.SERVICE: "1", self.COUNT: {"state": "1", "summary": "Batterie schwach"}}
        for path, warning in (("sections/sicherheit.yaml", "orange"), ("sections/system.yaml", "red")):
            card = self.card(path, self.SERVICE)
            self.assertEqual(self.shown(card, clear)[0], "green", path)
            color, text = self.shown(card, service)
            self.assertEqual((color, "Batterie schwach" in text), (warning, True), path)
            for label, gone in MISSING.items():
                values = self.without(clear, self.SERVICE, gone)
                for lost in (self.without(clear, self.COUNT, gone),
                             {**values, self.COUNT: evaluate("magguu_openccu_meldungstext", values)}):
                    color, text = self.shown(card, lost)
                    self.assertEqual(color, "grey", (path, label))
                    self.assertIn("Meldungen nicht verfügbar", text, (path, label))
                    self.assertNotIn("Keine", text, (path, label))
            values = {self.ALARM: "0", self.SERVICE: {"state": "unknown", "message_1": "Batterie schwach"}}
            values[self.COUNT] = evaluate("magguu_openccu_meldungstext", values)
            color, text = self.shown(card, values)
            self.assertEqual((color, "Batterie schwach" in text), (warning, True), path)

    def test_known_alarm_is_named_while_service_messages_are_missing(self) -> None:
        card = self.card("sections/sicherheit.yaml", self.SERVICE)
        color, text = self.shown(card, {self.ALARM: "2", self.SERVICE: "unavailable"})
        self.assertEqual(color, "red")
        self.assertIn("2 Alarmmeldung(en)", text)

    def test_no_card_turns_green_without_any_value(self) -> None:
        """Wächter für alle Karten, auch künftige: ohne jeden Wert nie grün."""
        class Every(dict):
            def __init__(self, state): self.state = state
            def get(self, key, default=None): return self.state
            def __getitem__(self, key): return self.state
        seen = set()
        for path in sorted(SHARED.rglob("*.yaml")):
            for card in walk(load_resolved(path, ROOT)):
                color = card.get("icon_color")
                if not isinstance(color, str) or "green" not in color or "{" not in color:
                    continue
                seen.add((card.get("entity"), color))
                for gone in ("unknown", "unavailable"):
                    self.assertNotEqual(render(color, Every(gone), entity=card.get("entity")), "green",
                                        (path.name, card.get("primary"), gone))
        self.assertGreaterEqual(len(seen), 15)


class UnknownSourceTests(House):
    """Ausgefallene Quellen zählen nicht als 0 (6.14.10)."""

    COUNT = "sensor.magguu_openccu_meldungstext"
    CARE = "sensor.magguu_wartung_offen"
    SECURITY = "sensor.magguu_sicherheitsstatus"
    HINT = "sensor.magguu_wichtigster_hinweis"
    MESSAGE = {SERVICE_SOURCE: {"state": "1", "message_1": "Batterie schwach"}}

    def test_normal_day_without_phone_and_remote_is_all_clear(self) -> None:
        for gone in ("unavailable", "unknown"):
            values = self.house({battery: gone for battery in OPTIONAL})
            self.assertEqual(values[self.CARE], {"state": "0", "unbekannt": "0", "summary": "Keine Wartung nötig"})
            self.assertEqual(values[self.SECURITY]["state"], "sicher")
            self.assertEqual(values[self.HINT]["state"], "alles_ok")

    def test_optional_devices_still_count_when_they_warn(self) -> None:
        for battery in OPTIONAL:
            values = self.house({battery: "on"})
            self.assertEqual((values[self.CARE]["state"], values[self.CARE]["unbekannt"]), ("1", "0"), battery)
            self.assertNotIn("Keine Wartung", values[self.CARE]["summary"], battery)

    def test_missing_service_messages(self) -> None:
        for gone in ("unknown", "unavailable"):
            values = self.house({SERVICE_SOURCE: gone})
            self.assertEqual(values[self.COUNT], {"state": "unavailable"})
            self.assertEqual(values[self.CARE], {"state": "unavailable"})
            self.assertEqual(values[self.SECURITY]["state"], "pruefen")
            self.assertEqual(values[self.SECURITY]["summary"], "Servicemeldungen sind nicht verfügbar")
            self.assertEqual(render(entry("magguu_sicherheitsstatus")["icon"], values), "mdi:shield-half-full")
            self.assertEqual(values[self.HINT], {"state": "ccu", "summary": "OpenCCU-Meldungen nicht verfügbar"})

    def test_known_messages_beat_unknown_ones(self) -> None:
        values = self.house(self.MESSAGE)
        self.assertEqual(values[self.COUNT], {"state": "1", "summary": "Batterie schwach"})
        self.assertEqual(values[self.SECURITY]["state"], "kritisch")
        self.assertEqual(values[self.CARE]["summary"], "Batterie schwach")
        restored = self.house({SERVICE_SOURCE: {"state": "unknown", "message_1": "Batterie schwach"}})
        self.assertEqual(restored[self.COUNT]["state"], "1")

    def test_alarm_and_absence_stay_critical_without_service_messages(self) -> None:
        lost = {SERVICE_SOURCE: "unavailable"}
        values = self.house(lost, {"sensor.openccu_alarmmeldungen": "1"})
        self.assertEqual(values[self.SECURITY]["state"], "kritisch")
        self.assertIn("1 Alarmmeldung", values[self.SECURITY]["summary"])
        self.assertEqual(self.house(lost, self.LIGHT)[self.SECURITY]["state"], "kritisch")

    def test_missing_alarm_count_reaches_the_hint(self) -> None:
        values = self.house({"sensor.openccu_alarmmeldungen": "unavailable"})
        self.assertEqual(values[self.SECURITY]["state"], "pruefen")
        self.assertEqual(values[self.HINT]["state"], "ccu")

    def test_known_hint_comes_before_the_missing_source(self) -> None:
        values = self.house({SERVICE_SOURCE: "unavailable", "sensor.magguu_updates_verfuegbar": "2"})
        self.assertEqual(values[self.HINT]["state"], "updates")
        values = self.house({SERVICE_SOURCE: "unavailable"}, self.OPEN, person="home")
        self.assertEqual(values[self.HINT]["state"], "oeffnungen")

    def test_each_required_battery_decides_whether_zero_is_honest(self) -> None:
        for battery in BATTERIES:
            for gone in ("unknown", "unavailable"):
                self.assertEqual(self.house({battery: gone})[self.CARE], {"state": "unavailable"}, battery)
                care = self.house({battery: gone, "sensor.magguu_updates_verfuegbar": "2"})[self.CARE]
                self.assertEqual(care, {"state": "2", "unbekannt": "1",
                                        "summary": "2 Update(s) verfügbar · nicht alle Quellen bekannt"}, battery)
            care = self.house({battery: "on"})[self.CARE]
            self.assertEqual(care, {"state": "1", "unbekannt": "0", "summary": "1 Homematic-Batterie(n) niedrig"})

    def test_all_batteries_are_documented_and_listed_once(self) -> None:
        template = entry("magguu_wartung_offen")
        for text in (template["availability"], template["state"], *template["attributes"].values()):
            for battery in (*BATTERIES, *OPTIONAL[:2]):
                self.assertEqual(text.count(battery), 1, battery)

    def test_maintenance_cards_show_the_partial_count(self) -> None:
        values = self.house({BATTERIES[0]: "unavailable", "sensor.magguu_updates_verfuegbar": "2"})
        for path in ("sections/system.yaml", "cards/status-shortcuts.yaml"):
            card = next(c for c in walk(load_resolved(SHARED / path, ROOT)) if c.get("entity") == self.CARE)
            self.assertIn("nicht alle Quellen bekannt", render(card["secondary"], values, entity=self.CARE))
            self.assertEqual(render(card["icon_color"], values, entity=self.CARE), "orange")

    def test_navbar_badge(self) -> None:
        nav = load_resolved(SHARED / "navbar.yaml", ROOT)
        badge = next(node["badge"] for node in walk(nav) if "badge" in node)
        for state, unknown, show, count in (("0", 0, "false", None), ("2", 0, "true", "2"), ("2", 1, "true", "2+"),
                                            ("unavailable", None, "false", None), ("unknown", None, "false", None)):
            values = {self.CARE: {"state": state, "attributes": {"unbekannt": unknown}}}
            self.assertEqual(run_js(badge["show"], values), show, state)
            self.assertNotIn("NaN", run_js(badge["count"], values), state)
            if count:
                self.assertEqual(run_js(badge["count"], values), count)
        self.assertEqual(run_js(badge["show"], {}), "false")

    def test_attention_card_for_missing_openccu_messages(self) -> None:
        section = load_resolved(SHARED / "sections/attention.yaml", ROOT)
        card = next(c for c in walk(section) if c.get("entity") == SERVICE_SOURCE)
        self.assertEqual(render(card["primary"], self.house({SERVICE_SOURCE: "unavailable"})), "OpenCCU prüfen")
        self.assertEqual(render(card["primary"], self.house(self.MESSAGE)), "OpenCCU-Meldung")

    def test_hero_names_a_missing_light_count(self) -> None:
        chips = load_yaml(SHARED / "templates/button_card.yaml")["hero_v5"]["custom_fields"]["chips"]
        for state, shown in (("0", "0 an"), ("3", "3 an"), ("unknown", "Licht unbekannt"),
                             ("unavailable", "Licht unbekannt"), (None, "Licht unbekannt")):
            out = run_js(chips, {} if state is None else {"sensor.magguu_lichter_an": {"state": state}})
            self.assertIn(f"</ha-icon>{shown}</span>", out)
            self.assertNotIn("NaN", out)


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
