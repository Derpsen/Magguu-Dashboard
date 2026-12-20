"""Lesbarkeit, Theme-Farben und klare Texte bei fehlenden Werten."""
from pathlib import Path
import re
import unittest

import jinja2

from validate import load_resolved

ROOT = Path(__file__).resolve().parents[1]
SHARED = ROOT / "dashboard/magguu-dashboard/shared"
FILES = sorted((ROOT / "dashboard").rglob("*.yaml"))
MISSING = ("unknown", "unavailable", "None")


def cards(node):
    if isinstance(node, dict):
        yield node
        for child in node.values():
            yield from cards(child)
    elif isinstance(node, list):
        for child in node:
            yield from cards(child)


def render(template, entity):
    env = jinja2.Environment()
    env.filters.update(is_number=lambda v: str(v).replace(".", "", 1).isdigit(),
                       regex_match=lambda v, p: re.match(p, str(v)) is not None,
                       timestamp_custom=lambda v, *a: str(v))
    env.globals.update(
        states=lambda e: "unavailable",
        is_state=lambda e, s: False,
        state_attr=lambda e, k: None,
        as_timestamp=lambda v, default=None: default,
    )
    return env.from_string(template).render(entity=entity).strip()


class DesignTests(unittest.TestCase):
    def test_text_is_at_least_12px(self):
        small = [(p.name, int(m[1])) for p in FILES for m in re.finditer(r"font-size:\s*(\d+)px", p.read_text())
                 if int(m[1]) < 12]
        self.assertEqual(small, [])

    def test_status_tints_follow_the_theme(self):
        tint = re.compile(r"rgba\((?:255,107,107|255,159,67|255,209,102)")
        fallback = re.compile(r"var\(--[\w-]+,\s*rgba\([^)]*\)\)")
        self.assertEqual([p.name for p in FILES if tint.search(fallback.sub("", p.read_text()))], [])

    def test_missing_values_read_as_german_text(self):
        checked = 0
        for name in ("system", "sicherheit"):
            for card in cards(load_resolved(SHARED / f"sections/{name}.yaml", ROOT)):
                text = card.get("secondary")
                if card.get("type") != "custom:mushroom-template-card" or not isinstance(text, str):
                    continue
                if "states(entity)" not in text:
                    continue
                checked += 1
                out = render(text, card.get("entity"))
                self.assertFalse(any(m in out for m in MISSING), (name, card.get("primary"), out))
                self.assertNotRegex(out, r"^\s*(%|ms|geöffnet)")
        self.assertGreaterEqual(checked, 10)


def room_tiles():
    for path in sorted((SHARED / "rooms").glob("*.yaml")):
        for card in cards(load_resolved(path, ROOT)):
            if card.get("type") == "tile":
                yield path.stem, card


class ControlTileTests(unittest.TestCase):
    def test_lights_and_switches_are_compact_toggle_tiles(self):
        seen = 0
        for room, card in room_tiles():
            if card["entity"].split(".")[0] not in ("light", "switch"):
                continue
            seen += 1
            where = (room, card["entity"])
            self.assertNotIn("features", card, where)
            self.assertEqual(card["grid_options"], {"columns": 6}, where)
            self.assertEqual(card["tap_action"]["action"], "toggle", where)
            self.assertEqual(card["icon_tap_action"], card["tap_action"], where)
            self.assertEqual(card["hold_action"], {"action": "more-info"}, where)
        self.assertGreaterEqual(seen, 20)

    def test_switch_confirmations_cover_icon_taps(self):
        confirmed = [c for _, c in room_tiles() if "confirmation" in c.get("tap_action", {})]
        self.assertEqual(len(confirmed), 2)
        for card in confirmed:
            self.assertIn("confirmation", card["icon_tap_action"])

    def test_bath_separates_main_and_night_light(self):
        bath = load_resolved(SHARED / "rooms/badezimmer.yaml", ROOT)
        names = {c["entity"]: c.get("name") for c in cards(bath) if c.get("type") == "tile"}
        self.assertEqual(names["light.badezimmer_badezimmer_licht_ch8"], "Nachtlicht oben")
        self.assertEqual(names["light.badezimmer_badezimmer_licht_ch12"], "Nachtlicht unten")
        self.assertEqual(names["switch.badezimmer_badezimmer_licht"], "Hauptlicht")
        text = str(bath)
        self.assertIn("Nachtlicht automatisch", text)
        self.assertNotIn("Farblicht", text)
        group = next(c for c in cards(bath) if c.get("entity") == "light.badezimmer_badezimmer")
        self.assertIn({"condition": "state", "entity": "switch.badezimmer_badezimmer_licht", "state": "on"},
                      group["visibility"])

    def test_climate_tiles_hide_the_overlapping_badge(self):
        tiles = [c for _, c in room_tiles() if c["entity"].startswith("climate.")]
        tiles += [c for c in cards(load_resolved(SHARED / "sections/klima.yaml", ROOT))
                  if c.get("type") == "tile" and c["entity"].startswith("climate.")]
        self.assertGreaterEqual(len(tiles), 10)
        for card in tiles:
            self.assertIn("ha-tile-badge", str(card["card_mod"]), card["entity"])
