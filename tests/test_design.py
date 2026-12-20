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
