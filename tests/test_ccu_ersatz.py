"""CCU-Ersatz: die 11 OpenCCU-Programme als HA-Automationen (packages/magguu_ccu_ersatz.yaml)."""
from __future__ import annotations

from pathlib import Path
import re
import unittest

try:
    import jinja2
except ImportError:  # pragma: no cover - CI installs jinja2 from requirements-dev.txt
    jinja2 = None

from validate import load_yaml

ROOT = Path(__file__).resolve().parent.parent
PACKAGE_PATH = ROOT / "packages" / "magguu_ccu_ersatz.yaml"
PACKAGE = load_yaml(PACKAGE_PATH)
AUTOMATIONS = {a["id"]: a for a in PACKAGE["automation"]}
GATE = {"condition": "state", "entity_id": "input_boolean.magguu_ccu_ersatz", "state": "on"}
MAIN = "switch.badezimmer_badezimmer_licht"
RING_TOP = "light.badezimmer_badezimmer_licht_ch8"
RING_BOTTOM = "light.badezimmer_badezimmer_licht_ch12"
MIDDLE = "cover.wohnzimmer_wohnzimmer_rollade_mitte"
RED = [0, 100]

# id -> (trigger entity, expected event_type); CCU program numbers in the comments.
BUTTONS = {
    "magguu_ccu_kinderzimmer_rollade_auf": ("event.kinderzimmer_kinderzimmer_licht_ch2", "press_long_start"),  # 5
    "magguu_ccu_kinderzimmer_rollade_zu": ("event.kinderzimmer_kinderzimmer_licht_ch1", "press_long_start"),  # 6
    "magguu_ccu_esszimmer_licht_aus": ("event.esszimmer_esszimmer_wandtaster_ch1", "press_short"),  # 7
    "magguu_ccu_licht_fenster_100": ("event.esszimmer_esszimmer_wandtaster_ch2", "press_short"),  # 8
    "magguu_ccu_licht_fenster_50": ("event.esszimmer_esszimmer_wandtaster_ch2", "press_long_start"),  # 9
    "magguu_ccu_rollade_mitte_hoch": ("event.esszimmer_esszimmer_wandtaster_ch3", "press_short"),  # 10
    "magguu_ccu_rollade_mitte_runter": ("event.esszimmer_esszimmer_wandtaster_ch4", "press_short"),  # 11
}
BAD = {
    "magguu_ccu_bad_hauptlicht_korrektur_ein",  # 1
    "magguu_ccu_bad_nachtlicht_aus_sonnenaufgang",  # 2
    "magguu_ccu_bad_nachtlicht_nach_ausschalten",  # 3
    "magguu_ccu_bad_nachtlicht_start_sonnenuntergang",  # 4
}
EVENT_TYPES = ("press_short", "press_long_start", "press_long", "press_long_release")


def event_template(automation: dict) -> str:
    templates = [c["value_template"] for c in automation["condition"] if c.get("condition") == "template"]
    assert len(templates) == 1, automation["id"]
    return templates[0]


class StructureTest(unittest.TestCase):
    def test_eleven_programs_with_unique_ids(self) -> None:
        self.assertEqual(len(PACKAGE["automation"]), 11)
        self.assertEqual(set(AUTOMATIONS), set(BUTTONS) | BAD)
        aliases = [a["alias"] for a in PACKAGE["automation"]]
        self.assertEqual(len(set(aliases)), 11)
        self.assertTrue(all(a.startswith("CCU-Ersatz ") for a in aliases))

    def test_every_automation_is_gated_by_the_helper_first(self) -> None:
        for automation in AUTOMATIONS.values():
            self.assertEqual(automation["condition"][0], GATE, automation["id"])

    def test_helper_keeps_its_state_over_restarts(self) -> None:
        helper = PACKAGE["input_boolean"]["magguu_ccu_ersatz"]
        # `initial` would reset it on every restart; without it, a new helper starts "off".
        self.assertNotIn("initial", helper)

    def test_only_the_belegte_buttons_are_used(self) -> None:
        text = PACKAGE_PATH.read_text(encoding="utf-8")
        self.assertNotIn("event.fernbedienung_", text)  # RC8: heute nicht verwenden
        self.assertNotIn("event.badezimmer_badezimmer_licht_ch", text)
        used = set(re.findall(r"\bevent\.[a-z0-9_]+", text))
        self.assertEqual(used, {entity for entity, _ in BUTTONS.values()})

    def test_button_triggers(self) -> None:
        for automation_id, (entity, event_type) in BUTTONS.items():
            automation = AUTOMATIONS[automation_id]
            self.assertEqual(automation["trigger"], [
                {"platform": "state", "entity_id": entity, "not_from": "unavailable"},
            ], automation_id)
            template = event_template(automation)
            self.assertIn(f"== '{event_type}'", template, automation_id)
            self.assertIn("trigger.from_state is not none", template)
            self.assertEqual(automation["mode"], "single")

    def test_long_press_fires_once_per_press(self) -> None:
        # press_long repeats while the key is held; only press_long_start is used.
        text = PACKAGE_PATH.read_text(encoding="utf-8")
        code = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
        self.assertNotIn("'press_long'", code)
        self.assertNotIn("'press_long_release'", code)


class BadTest(unittest.TestCase):
    def test_program_1_main_light_on_sets_bottom_ring_red_full(self) -> None:
        automation = AUTOMATIONS["magguu_ccu_bad_hauptlicht_korrektur_ein"]
        self.assertEqual(automation["trigger"], [
            {"platform": "state", "entity_id": MAIN, "from": "off", "to": "on"},
        ])
        self.assertEqual(automation["action"], [{
            "action": "light.turn_on",
            "target": {"entity_id": RING_BOTTOM},
            "data": {"brightness_pct": 100, "hs_color": RED, "effect": "ON"},
        }])

    def test_program_2_sunrise_turns_top_ring_off_unless_main_light_on(self) -> None:
        automation = AUTOMATIONS["magguu_ccu_bad_nachtlicht_aus_sonnenaufgang"]
        self.assertEqual(automation["trigger"], [{"platform": "sun", "event": "sunrise"}])
        self.assertIn({"condition": "state", "entity_id": MAIN, "state": "off"}, automation["condition"])
        self.assertEqual(automation["action"], [
            {"action": "light.turn_off", "target": {"entity_id": RING_TOP}},
        ])

    def test_program_3_dims_after_one_second_if_main_light_stays_off(self) -> None:
        automation = AUTOMATIONS["magguu_ccu_bad_nachtlicht_nach_ausschalten"]
        self.assertEqual(automation["trigger"], [
            {"platform": "state", "entity_id": MAIN, "from": "on", "to": "off"},
        ])
        self.assertEqual(automation["mode"], "restart")
        delay, recheck, light = automation["action"]
        self.assertEqual(delay, {"delay": {"seconds": 1}})
        self.assertEqual(recheck, {"condition": "state", "entity_id": MAIN, "state": "off"})
        self.assertEqual(light, {
            "action": "light.turn_on",
            "target": {"entity_id": RING_BOTTOM},
            "data": {"brightness_pct": 5, "hs_color": RED, "effect": "ON", "transition": 1},
        })

    def test_program_4_sunset_same_night_light_when_main_light_off(self) -> None:
        automation = AUTOMATIONS["magguu_ccu_bad_nachtlicht_start_sonnenuntergang"]
        self.assertEqual(automation["trigger"], [{"platform": "sun", "event": "sunset"}])
        self.assertIn({"condition": "state", "entity_id": MAIN, "state": "off"}, automation["condition"])
        night = AUTOMATIONS["magguu_ccu_bad_nachtlicht_nach_ausschalten"]["action"][-1]
        self.assertEqual(automation["action"], [night])


class TargetTest(unittest.TestCase):
    def single_action(self, automation_id: str) -> dict:
        actions = AUTOMATIONS[automation_id]["action"]
        self.assertEqual(len(actions), 1)
        return actions[0]

    def test_children_room_cover_positions(self) -> None:
        for automation_id, position in (
            ("magguu_ccu_kinderzimmer_rollade_auf", 100),
            ("magguu_ccu_kinderzimmer_rollade_zu", 0),
        ):
            self.assertEqual(self.single_action(automation_id), {
                "action": "cover.set_cover_position",
                "target": {"entity_id": "cover.kinderzimmer_kinderzimmer_rollade"},
                "data": {"position": position},
            })

    def test_dining_room_light_off(self) -> None:
        self.assertEqual(self.single_action("magguu_ccu_esszimmer_licht_aus"), {
            "action": "switch.turn_off",
            "target": {"entity_id": "switch.esszimmer_esszimmer_licht"},
        })

    def test_window_light_levels(self) -> None:
        for automation_id, level in (("magguu_ccu_licht_fenster_100", 100), ("magguu_ccu_licht_fenster_50", 50)):
            self.assertEqual(self.single_action(automation_id), {
                "action": "light.turn_on",
                "target": {"entity_id": "light.wohnzimmer_licht_fenster"},
                "data": {"brightness_pct": level},
            })

    def test_middle_cover_stops_while_moving(self) -> None:
        for automation_id, otherwise in (
            ("magguu_ccu_rollade_mitte_hoch", "cover.open_cover"),
            ("magguu_ccu_rollade_mitte_runter", "cover.close_cover"),
        ):
            step = self.single_action(automation_id)
            self.assertEqual(step["if"], [
                {"condition": "state", "entity_id": MIDDLE, "state": ["opening", "closing"]},
            ])
            self.assertEqual(step["then"], [{"action": "cover.stop_cover", "target": {"entity_id": MIDDLE}}])
            self.assertEqual(step["else"], [{"action": otherwise, "target": {"entity_id": MIDDLE}}])


class _State:
    def __init__(self, state: str, event_type: str | None = None) -> None:
        self.state = state
        self.attributes = {"event_type": event_type} if event_type else {}


@unittest.skipUnless(jinja2, "jinja2 not installed")
class EventTemplateTest(unittest.TestCase):
    def fires(self, automation_id: str, from_state, to_state) -> bool:
        template = event_template(AUTOMATIONS[automation_id])
        out = jinja2.Environment().from_string(template).render(
            trigger={"from_state": from_state, "to_state": to_state}
        )
        return out.strip() == "True"

    def test_short_press_fires_only_on_press_short(self) -> None:
        pressed = "2026-12-20T10:00:00.000+00:00"
        for event_type in EVENT_TYPES:
            to_state = _State(pressed, event_type)
            # "unknown" = never pressed since start; the first press must count.
            self.assertEqual(self.fires("magguu_ccu_esszimmer_licht_aus", _State("unknown"), to_state),
                             event_type == "press_short", event_type)
            self.assertEqual(self.fires("magguu_ccu_licht_fenster_50", _State("unknown"), to_state),
                             event_type == "press_long_start", event_type)

    def test_restored_or_returning_state_is_not_a_press(self) -> None:
        to_state = _State("2026-12-20T10:00:00.000+00:00", "press_short")
        self.assertFalse(self.fires("magguu_ccu_esszimmer_licht_aus", None, to_state))
        self.assertFalse(self.fires("magguu_ccu_esszimmer_licht_aus", _State("unavailable"), to_state))


class WiringTest(unittest.TestCase):
    def test_installer_ships_and_backs_up_the_package(self) -> None:
        installer = (ROOT / "scripts" / "install-dashboard.sh").read_text(encoding="utf-8")
        self.assertIn("    packages/magguu_ccu_ersatz.yaml \\", installer)
        self.assertIn('magguu_backup_if_exists "$magguu_ccu_package_target"', installer)
        self.assertIn('cp -a "$magguu_source_dir/packages/magguu_ccu_ersatz.yaml" "$magguu_ccu_package_target"',
                      installer)

    def test_system_page_shows_the_helper_without_direct_toggle(self) -> None:
        system = load_yaml(ROOT / "dashboard" / "magguu-dashboard" / "shared" / "sections" / "system.yaml")
        cards = [c for grid in system for c in grid.get("cards", [])
                 if isinstance(c, dict) and c.get("entity") == "input_boolean.magguu_ccu_ersatz"]
        self.assertEqual(len(cards), 1)
        self.assertEqual(cards[0]["tap_action"], {"action": "more-info"})


if __name__ == "__main__":
    unittest.main()
