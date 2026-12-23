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


import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))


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


class GermanFormatTests(unittest.TestCase):
    from test_security import run_template as _run
    run_template = staticmethod(_run)

    def render_with(self, template, value):
        env = jinja2.Environment()
        env.filters.update(is_number=lambda v: str(v).replace(".", "", 1).isdigit())
        values = {"sensor.iphone_von_marco_battery_state": "Not Charging"}
        env.globals.update(states=lambda e: values.get(e, value), is_state=lambda e, s: False,
                           state_attr=lambda e, k: None)
        return env.from_string(template).render(entity="sensor.x").strip()

    def test_system_numbers_use_decimal_comma_and_german_words(self):
        seen = 0
        for name in ("system", "sicherheit"):
            for card in cards(load_resolved(SHARED / f"sections/{name}.yaml", ROOT)):
                text = card.get("secondary")
                if card.get("type") == "custom:mushroom-template-card" and isinstance(text, str) and "is_number" in text:
                    seen += 1
                    for value, shown in (("34.5", "34,5"), ("100.0", "100")):
                        out = self.render_with(text, value)
                        if "geöffnet" not in text and "Alarmmeldung" not in text:  # Anzahl, ganzzahlig
                            self.assertIn(shown, out, (name, card.get("primary")))
                        self.assertNotRegex(out, r"\d\.\d", (name, card.get("primary")))
                    self.assertNotIn("Charging", self.render_with(text, "55"))
        self.assertGreaterEqual(seen, 7)

    def test_radio_values_have_plain_names(self):
        system = str(load_resolved(SHARED / "sections/system.yaml", ROOT))
        for term in ("Funkauslastung", "Funkstörung", "Lädt nicht"):
            self.assertIn(term, system)

    def test_hero_pills_use_decimal_comma(self):
        hero = load_resolved(SHARED / "templates/button_card.yaml", ROOT)["hero_v5"]["custom_fields"]["chips"]
        states = {"sensor.magguu_durchschnittstemperatur": {"state": "23.25"},
                  "sensor.iphone_von_marco_battery_level": {"state": "55.0"}}
        out = self.run_template(hero, {}, {}, states)
        self.assertIn("23,3\u00a0°C", out)
        self.assertIn("55\u00a0%", out)

    def test_calendar_empty_entry_is_shown_once(self):
        templates = load_resolved(SHARED / "templates/button_card.yaml", ROOT)
        for name in ("next_event_v5", "waste_event_v6"):
            tpl = templates[name]
            merged = {**templates["next_event_v5"], **tpl}
            entity = {"state": "off", "attributes": {}}
            texts = [self.run_template(merged["label"], entity, {"empty": "Kein Eintrag"}),
                     self.run_template(templates["next_event_v5"]["custom_fields"]["event"], entity, {"empty": "Kein Eintrag"})]
            self.assertEqual(" ".join(texts).count("Kein Eintrag"), 1, name)


class PlaceholderTests(unittest.TestCase):
    SERVICES = ("sensor.magguu_website_status", "sensor.magguu_bot_status",
                "sensor.magguu_bot_letzter_deploy", "sensor.magguu_website_letzter_deploy")

    def test_services_page_shows_one_notice_when_nothing_is_set_up(self):
        view = load_resolved(SHARED / "views/dienste.yaml", ROOT)
        text = str(view)
        self.assertNotIn("Nicht eingerichtet oder nicht erreichbar", text)
        notices = [s for s in view["sections"] if "Noch nicht eingerichtet" in str(s)]
        self.assertEqual(len(notices), 1)
        # 6.13.1 live: Zustandsbedingungen auf fehlende Entitäten blendeten auch den Hinweis aus.
        # Der Hinweis ist daher immer sichtbar und rechnet seinen Text serverseitig.
        self.assertNotIn("visibility", notices[0])
        card = notices[0]["cards"][0]
        env = jinja2.Environment()
        for known, expected in ((set(), "Noch nicht eingerichtet"), ({"sensor.magguu_bot_status"}, "1 von 4")):
            env.globals.update(states=lambda e, k=known: "ok" if e in k else "unknown")
            text = env.from_string(card["primary"] + " " + card["secondary"]).render().strip()
            self.assertIn(expected, text)
        for entity in self.SERVICES:
            self.assertIn(entity, card["secondary"])
        for section in view["sections"][1:]:
            if section is notices[0]:
                continue
            self.assertIn("visibility", section, section["cards"][0].get("heading"))

    def test_energy_page_has_one_calm_hint(self):
        text = str(load_resolved(SHARED / "sections/energie.yaml", ROOT))
        for gone in ("noch nicht verifiziert", "Geplanter Ausbau", "Keine Werte erfinden"):
            self.assertNotIn(gone, text)
        self.assertEqual(text.count("Noch keine Messquellen"), 1)


class HomeLayoutTests(unittest.TestCase):
    def setUp(self):
        self.tpl = load_resolved(SHARED / "templates/button_card.yaml", ROOT)

    def min_height(self, name):
        card = self.tpl[name]["styles"]["card"]
        return int(next(v["min-height"] for v in card if "min-height" in v).rstrip("px"))

    def test_cards_are_compact(self):
        self.assertLessEqual(self.min_height("room_visual_v5"), 120)
        self.assertLessEqual(self.min_height("next_event_v5"), 88)
        self.assertLessEqual(self.min_height("quick_v5"), 74)
        self.assertNotIn("orb", str(self.tpl["room_visual_v5"]["styles"]))
        self.assertFalse(self.tpl["room_visual_v5"]["show_icon"])

    def test_security_shortcut_is_one_short_line_when_safe(self):
        card = load_resolved(SHARED / "cards/status-shortcuts.yaml", ROOT)["cards"][0]
        env = jinja2.Environment()
        env.globals.update(states=lambda e: "sicher", state_attr=lambda e, k: "Keine Alarmmeldung und alle überwachten Öffnungen geschlossen")
        out = env.from_string(card["secondary"]).render(entity=card["entity"]).strip()
        self.assertLessEqual(len(out), 24, out)

    def test_tablet_uses_the_width_and_keeps_room_below_the_navbar(self):
        nav = load_resolved(SHARED / "navbar.yaml", ROOT)
        self.assertGreaterEqual(nav["layout"]["auto_padding"]["desktop_px"], 136)
        overview = load_resolved(ROOT / "dashboard/magguu-dashboard/tablet/views/01-overview.yaml", ROOT)[0]
        grids = [c for s in overview["sections"] for c in s["cards"] if c.get("type") == "grid"]
        rooms = [g for g in grids if "room_visual_v5" in str(g)]
        self.assertEqual(len(rooms), 1)
        self.assertEqual(rooms[0]["columns"], 2)
        self.assertEqual(len(rooms[0]["cards"]), 4)  # 2×2 ohne Lücke

    def test_cover_sliders_use_the_calm_style(self):
        for _, card in room_tiles():
            if card["entity"].startswith("cover."):
                self.assertEqual(card.get("color"), "blue-grey", card["entity"])


def room_cards():
    for path in sorted((SHARED / "cards").glob("room-*.yaml")):
        yield path.stem, load_resolved(path, ROOT)


class UniformRoomTests(unittest.TestCase):
    from test_security import run_template as _run
    js = staticmethod(_run)

    def setUp(self):
        self.tpl = load_resolved(SHARED / "templates/button_card.yaml", ROOT)

    def label(self, name, entity, variables=None, states=None):
        merged = {**self.tpl.get(self.tpl[name].get("template", ""), {}), **self.tpl[name]}
        return self.js(merged["label"], entity, variables or {}, states or {}).strip()

    def test_room_cards_share_one_structure(self):
        seen = 0
        for name, card in room_cards():
            seen += 1
            kinds = [c.get("template") or c["type"] for c in card["cards"]]
            # Kopf, 2-Spalten-Raster, bei ungerader Anzahl eine volle Zeile darunter (keine halbe Lücke).
            self.assertIn(kinds, (["room_visual_v5", "grid"], ["room_visual_v5", "grid", "room_action_v5"]), name)
            self.assertEqual(card["cards"][1]["columns"], 2, name)
            self.assertIn("height: 100%", str(card["card_mod"]), name)
        self.assertEqual(seen, 7)

    def test_room_header_has_one_status_line(self):
        visual = self.tpl["room_visual_v5"]
        self.assertNotIn("meta", visual.get("custom_fields", {}))
        states = {"sensor.l": {"state": "2"}, "binary_sensor.o": {"state": "on"}}
        variables = {"light_count_entity": "sensor.l", "opening_entity": "binary_sensor.o"}
        self.assertEqual(self.js(visual["label"], {}, variables, states).strip(), "2 Lichter an · Fenster offen")
        one = {"light_count_entity": "sensor.l"}
        self.assertEqual(self.js(visual["label"], {}, one, {"sensor.l": {"state": "0"}}).strip(), "Licht aus")
        # Ohne Wert nicht „Licht aus“ behaupten (6.14.10), Wortlaut wie „Fensterstatus fehlt“.
        for gone in ({}, {"sensor.l": {"state": "unknown"}}, {"sensor.l": {"state": "unavailable"}}):
            self.assertEqual(self.js(visual["label"], {}, one, gone).strip(), "Lichtstatus fehlt")
        self.assertNotIn("Raumklima", str(visual))

    def test_cover_and_opening_wording(self):
        cover = lambda state, pos=None: {"entity_id": "cover.x", "state": state, "attributes": {"current_position": pos}}
        cases = [(cover("closed", 0), "Geschlossen"), (cover("open", 100), "Offen"), (cover("open", 40), "Teilweise offen"),
                 (cover("opening", 30), "Öffnet"), (cover("closing", 30), "Schließt")]
        for entity, text in cases:
            self.assertEqual(self.label("room_action_v5", entity), text)
        opening = {"entity_id": "binary_sensor.o", "state": "on", "attributes": {}}
        tilted = {"sensor.t": {"state": "tilted"}}
        self.assertEqual(self.label("room_action_v5", opening, {"tilt_entity": "sensor.t", "active_label": "Offen"}, tilted), "Gekippt")
        self.assertEqual(self.label("room_action_v5", opening, {"tilt_entity": "sensor.t", "active_label": "Offen"}, {}), "Offen")
        group = ["cover.a", "cover.b", "cover.c"]
        mk = lambda *s: {e: {"state": v, "attributes": {"current_position": 0 if v == "closed" else 100}} for e, v in zip(group, s)}
        for states, text in ((mk("closed", "closed", "closed"), "3 geschlossen"), (mk("open", "open", "open"), "3 offen"),
                             (mk("open", "closed", "closed"), "Teilweise offen"), ({}, "Nicht verfügbar")):
            self.assertEqual(self.label("room_link_v5", {}, {"cover_entities": group}, states), text)

    def test_same_words_everywhere(self):
        text = "\n".join(p.read_text() for p in FILES)
        for gone in ("Geöffnet", "Farblicht", "Raumsteuerung", "link_label"):
            self.assertNotIn(gone, text)

    def test_all_rooms_link_is_compact_and_below_the_grid(self):
        for device in ("mobile", "tablet"):
            text = (ROOT / f"dashboard/magguu-dashboard/{device}/views/01-overview.yaml").read_text()
            self.assertIn("- !include ../../shared/cards/alle-raeume.yaml", text)
            self.assertNotIn("Alle Räume öffnen", text)
        link = load_resolved(SHARED / "cards/alle-raeume.yaml", ROOT)
        self.assertEqual(link["template"], "quick_v5")
        self.assertEqual(link["tap_action"], {"action": "navigate", "navigation_path": "raeume"})


class KlimaLayoutTests(unittest.TestCase):
    def test_stats_row_and_even_heater_grid(self):
        sections = load_resolved(SHARED / "sections/klima.yaml", ROOT)
        head = sections[0]
        self.assertEqual(head["column_span"], 3)
        row = head["cards"][2]
        self.assertEqual(row["type"], "horizontal-stack")
        self.assertEqual([c["name"] for c in row["cards"]], ["Durchschnitt", "Luftfeuchte"])
        heaters = next(s for s in sections if s["cards"][0].get("heading") == "Heizungen")
        self.assertEqual(heaters["column_span"], 3)
        tiles = [c for c in heaters["cards"] if c["type"] == "tile"]
        self.assertEqual(len(tiles), 5)
        self.assertTrue(all(t["grid_options"]["columns"] == 12 for t in tiles))
        self.assertEqual(len(sections), 4)


class ConsistencyTests(unittest.TestCase):
    def test_units_use_a_no_break_space(self):
        pat = re.compile(r"(\}\}?|')( )(°C|%|ms)(?=[`'\"\s<]|$)")
        bad = [(p.name, i) for p in FILES for i, line in enumerate(p.read_text().splitlines(), 1) if pat.search(line)]
        self.assertEqual(bad, [])

    def test_view_order_matches_the_bottom_navigation(self):
        nav = [r["url"] for r in load_resolved(SHARED / "navbar.yaml", ROOT)["routes"]]
        for device in ("mobile", "tablet"):
            views = load_resolved(ROOT / f"dashboard/magguu-dashboard/{device}/dashboard.yaml", ROOT)["views"]
            main = [v["path"] for v in views if not v.get("subview")]
            self.assertEqual(main, nav, device)
            self.assertTrue(all(v.get("subview") for v in views[len(main):]), device)

    def test_icons_are_unique_per_page(self):
        nav = load_resolved(SHARED / "navbar.yaml", ROOT)["routes"]
        icons = [r["icon"] for r in nav]
        self.assertEqual(len(icons), len(set(icons)))
        self.assertIn("mdi:lightning-bolt-outline", icons)
        self.assertNotIn("mdi:home-lightning-bolt-outline", "\n".join(p.read_text() for p in FILES))

    def test_page_header_is_compact_and_documented(self):
        tpl = load_resolved(SHARED / "templates/button_card.yaml", ROOT)["page_header_v6"]["styles"]["card"]
        height = int(next(v["min-height"] for v in tpl if "min-height" in v).rstrip("px"))
        self.assertLessEqual(height, 100)
        design = (ROOT / "docs/design.md").read_text()
        self.assertIn("## Gestaltungssystem", design)
        for page in ("Zuhause", "Räume", "Routinen", "Klima", "Medien", "Kalender", "Sicherheit", "Energie", "System"):
            self.assertIn(f"| {page} |", design)


class WideLayoutTests(unittest.TestCase):
    """6.14.1: keine leeren Spalten auf Tablet/Desktop (Live-Abnahme 1640/1180 px)."""

    def view(self, name):
        return load_resolved(ROOT / f"dashboard/magguu-dashboard/tablet/views/{name}.yaml", ROOT)[0]

    def test_routines_two_equal_columns(self):
        view = self.view("03-routinen")
        self.assertEqual(view["max_columns"], 2)
        spans = [s.get("column_span", 1) for s in view["sections"][1:]]
        self.assertEqual(spans, [1, 1])

    def test_klima_window_column_is_never_empty(self):
        sections = load_resolved(SHARED / "sections/klima.yaml", ROOT)
        hints = sections[-1]
        self.assertEqual([c["type"] for c in hints["cards"][:2]], ["heading", "heading"])
        calm = [c for c in hints["cards"] if c.get("type") == "conditional"
                and c["conditions"] == [{"entity": "sensor.magguu_offene_fenster", "state": "0"}]]
        self.assertEqual(len(calm), 1)
        self.assertIn("Alle Fenster und Türen geschlossen", str(calm[0]))

    def test_home_rows_are_full_and_top_aligned(self):
        sections = self.view("01-overview")["sections"]
        nxt = next(s for s in sections if "Als Nächstes" in str(s["cards"][0]))
        self.assertEqual(nxt["column_span"], 3)
        row = [c for c in nxt["cards"] if c["type"] == "grid"]
        self.assertEqual(len(row), 1)
        self.assertEqual((row[0]["columns"], len(row[0]["cards"])), (4, 4))
        attention = next(s for s in sections if "Jetzt wichtig" in str(s))
        self.assertEqual(attention["column_span"], 3)
        living = next(s for s in sections if "Wohnbereiche" in str(s["cards"][0]))
        right = sections[sections.index(living) + 1]
        self.assertEqual(living.get("column_span", 1) + right.get("column_span", 1), 3)
        for section in (living, right):
            self.assertEqual([c["type"] for c in section["cards"][:2]], ["heading", "heading"])
            self.assertEqual([c["heading_style"] for c in section["cards"][:2]], ["title", "subtitle"])
