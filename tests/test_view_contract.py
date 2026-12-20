"""Bestandsschutz beim Umbau: beide Hüllen, Bedienung und gemeinsame Stile."""
from pathlib import Path
import unittest

from validate import load_resolved

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "dashboard/magguu-dashboard"
PATHS = "overview raeume klima system kalender sicherheit medien energie dienste wohnzimmer esszimmer kueche badezimmer schlafzimmer kinderzimmer".split()
# Wohnzimmer 6.13.0: Bestätigung auch beim Tipp aufs Symbol (2 Steckdosen x Karte/Symbol).
CONFIRMS = dict(overview=11, raeume=7, system=1, sicherheit=1, medien=4, wohnzimmer=4)


def nodes(item):
    if isinstance(item, dict):
        yield item
        for child in item.values():
            yield from nodes(child)
    elif isinstance(item, list):
        for child in item:
            yield from nodes(child)


class ViewContract(unittest.TestCase):
    def test_existing_paths_confirmations_and_controls(self):
        for device in ("mobile", "tablet"):
            config = load_resolved(BASE / device / "dashboard.yaml", ROOT)
            views = {v["path"]: v for v in config["views"]}
            self.assertEqual(len(views), len(config["views"]))
            for path in PATHS:
                view = views[path]
                self.assertEqual(view["type"], "sections")
                self.assertEqual(sum("confirmation" in c for c in nodes(view)), CONFIRMS.get(path, 0), path)
                for card in nodes(view):
                    if card.get("type") == "custom:button-card" and "template" in card:
                        self.assertIn(card["template"], config["button_card_templates"])

    def test_room_styles_are_shared(self):
        for path in (BASE / "shared/rooms").glob("*.yaml"):
            self.assertIn("!include ../styles/", path.read_text(), path.name)
