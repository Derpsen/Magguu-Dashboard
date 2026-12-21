"""CCU-Ersatz: OpenCCU-Programme als HA-Automationen (packages/magguu_ccu_ersatz.yaml)."""
from __future__ import annotations

from datetime import datetime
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
COVERS = [
    "cover.kuche_kuche_rollade",
    "cover.wohnzimmer_wohnzimmer_rollade_links",
    "cover.wohnzimmer_wohnzimmer_rollade_mitte",
    "cover.wohnzimmer_wohnzimmer_rollade_rechts",
]
HUE_ROOMS = ["light.wohnzimmer_wohnzimmer", "light.esszimmer_esszimmer"]

BED_UP = "magguu_ccu_schlafzimmer_rolllaeden_auf"
BED_DOWN = "magguu_ccu_schlafzimmer_rolllaeden_zu"
BED_DOOR = "binary_sensor.schlafzimmer_schlafzimmer_fenstertur"
BED_COVERS = ["cover.schlafzimmer_schlafzimmer_rollade_links", "cover.schlafzimmer_schlafzimmer_rollade_rechts"]

# id -> (trigger entity, expected event_type); CCU program numbers in the comments.
BUTTONS = {
    BED_UP: ("event.schlafzimmer_schlafzimmer_licht_ch2", "press_long_start"),
    BED_DOWN: ("event.schlafzimmer_schlafzimmer_licht_ch1", "press_long_start"),
    "magguu_ccu_kinderzimmer_rollade_auf": ("event.kinderzimmer_kinderzimmer_licht_ch2", "press_long_start"),  # 5
    "magguu_ccu_kinderzimmer_rollade_zu": ("event.kinderzimmer_kinderzimmer_licht_ch1", "press_long_start"),  # 6
    "magguu_ccu_wohn_esszimmer_aus": ("event.esszimmer_esszimmer_wandtaster_ch1", "press_short"),  # 7
    "magguu_ccu_hue_wohn_esszimmer_100": ("event.esszimmer_esszimmer_wandtaster_ch2", "press_short"),  # 8
    "magguu_ccu_hue_wohn_esszimmer_50": ("event.esszimmer_esszimmer_wandtaster_ch2", "press_long_start"),  # 9
    "magguu_ccu_rollade_mitte_hoch": ("event.esszimmer_esszimmer_wandtaster_ch3", "press_short"),  # 10
    "magguu_ccu_rollade_mitte_runter": ("event.esszimmer_esszimmer_wandtaster_ch4", "press_short"),  # 11
}
BAD = {"magguu_ccu_bad_leuchtringe"}  # ersetzt die CCU-Programme 1-4 (Sollzustand)
RINGS = (RING_TOP, RING_BOTTOM)
EVENT_TYPES = ("press_short", "press_long_start", "press_long", "press_long_release")


def event_template(automation: dict) -> str:
    templates = [c["value_template"] for c in automation["condition"] if c.get("condition") == "template"]
    assert len(templates) == 1, automation["id"]
    return templates[0]


class StructureTest(unittest.TestCase):
    def test_automations_with_unique_ids(self) -> None:
        self.assertEqual(len(PACKAGE["automation"]), 10)
        self.assertEqual(set(AUTOMATIONS), set(BUTTONS) | BAD)
        aliases = [a["alias"] for a in PACKAGE["automation"]]
        self.assertEqual(len(set(aliases)), 10)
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


def _as_list(value) -> list:
    return value if isinstance(value, list) else [value]


BAD_RINGS = AUTOMATIONS["magguu_ccu_bad_leuchtringe"]
NIGHT = [{"action": "light.turn_on", "target": {"entity_id": list(RINGS)}, "data": {"brightness_pct": 5}}]
OFF = [{"action": "light.turn_off", "target": {"entity_id": list(RINGS)}}]


def ring_actions(main="off", sun="below_horizon", gate="on", **after_delay):
    """Evaluate the actual YAML state guards before and after the wait."""
    states = {MAIN: main, "sun.sun": sun, GATE["entity_id"]: gate, RING_TOP: "off", RING_BOTTOM: "on"}

    def matches(c):
        if c["condition"] == "or":
            return any(map(matches, c["conditions"]))
        if c["condition"] == "trigger":
            return c["id"] == "licht_aus"
        assert c["condition"] == "state"
        return all(states[e] in _as_list(c["state"]) for e in _as_list(c["entity_id"]))

    if not all(map(matches, BAD_RINGS["condition"])):
        return []
    states.update(after_delay)
    for step in BAD_RINGS["action"][1:]:
        if "if" in step:  # licht_an is tested separately below
            assert step["if"] == [{"condition": "trigger", "id": "licht_an"}]
            continue
        if "choose" in step:
            for branch in step["choose"]:
                if all(map(matches, branch["conditions"])):
                    return branch["sequence"]
            return step.get("default", [])
        if not matches(step):
            return []
    return []


class BadTest(unittest.TestCase):
    def test_triggers_cover_switch_sun_start_and_helper(self) -> None:
        self.assertEqual(BAD_RINGS["mode"], "restart")
        triggers = {t["id"]: t for t in BAD_RINGS["trigger"]}
        self.assertEqual(set(triggers), {"licht_an", "licht_aus", "sonne", "start", "ersatz_an"})
        self.assertEqual(triggers["licht_an"]["entity_id"], MAIN)
        self.assertEqual(triggers["licht_an"]["to"], "on")
        self.assertEqual(triggers["licht_aus"]["entity_id"], MAIN)
        self.assertEqual(triggers["licht_aus"]["to"], "off")
        # `to` set: attribute-only changes of sun.sun (elevation, ...) do not fire.
        self.assertEqual(triggers["sonne"], {"platform": "state", "entity_id": "sun.sun",
                                              "to": ["above_horizon", "below_horizon"], "id": "sonne"})
        self.assertEqual(triggers["start"], {"platform": "homeassistant", "event": "start", "id": "start"})
        self.assertEqual(triggers["ersatz_an"]["entity_id"], "input_boolean.magguu_ccu_ersatz")

    def test_sun_change_cannot_cancel_pending_red_check_in_restart_mode(self):
        self.assertEqual(BAD_RINGS["condition"], [GATE, {"condition": "or", "conditions": [
            {"condition": "trigger", "id": "licht_an"},
            {"condition": "state", "entity_id": MAIN, "state": "off"},
        ]}])

    def test_waits_one_second_only_after_switching_off(self) -> None:
        first = BAD_RINGS["action"][0]
        self.assertEqual(first, {"if": [{"condition": "trigger", "id": "licht_aus"}],
                                 "then": [{"delay": {"seconds": 1}}]})
        self.assertIn("choose", BAD_RINGS["action"][-1])

    def test_night_both_channels_brightness_only(self) -> None:
        self.assertEqual(ring_actions(), NIGHT)
        self.assertEqual(ring_actions(sun="above_horizon"), OFF)

    def test_sun_start_and_gate_do_not_force_red(self) -> None:
        for sun in ("above_horizon", "below_horizon", "unavailable", "unknown"):
            self.assertEqual(ring_actions("on", sun), [])
        for branch in BAD_RINGS["action"][-1]["choose"]:
            self.assertIn(branch["sequence"], (NIGHT, OFF))

    def test_start_and_activation_require_known_states(self) -> None:
        self.assertEqual(ring_actions(gate="off"), [])
        for missing in ("unavailable", "unknown", None):
            for entity in (MAIN, "sun.sun", GATE["entity_id"], *RINGS):
                with self.subTest(entity=entity, missing=missing):
                    self.assertEqual(ring_actions(**{entity: missing}), [])

    def test_changes_during_delay(self) -> None:
        self.assertEqual(ring_actions(**{GATE["entity_id"]: "off"}), [])
        self.assertEqual(ring_actions(**{MAIN: "on"}), [])
        self.assertEqual(ring_actions(**{"sun.sun": "above_horizon"}), OFF)
        self.assertEqual(ring_actions(sun="above_horizon", **{"sun.sun": "below_horizon"}), NIGHT)


@unittest.skipUnless(jinja2, "jinja2 not installed")
class RingCorrectionTest(unittest.TestCase):
    RED = ("on", 255, (0, 100))
    DARK = ("off", None, None)

    def corrections(self, top, bottom, main="on", gate="on", between=None):
        # Feed the actual Jinja predicate the states *after* the delay, not at trigger time.
        branch = BAD_RINGS["action"][1]
        self.assertEqual(branch.get("if"), [{"condition": "trigger", "id": "licht_an"}])
        wait, loop, end = branch["then"]
        self.assertEqual(wait, {"delay": {"milliseconds": 1500}})
        self.assertEqual(set(end), {"stop"})  # no fall-through into the night path
        repeat = loop["repeat"]
        self.assertEqual(repeat["for_each"], list(RINGS))
        step, = repeat["sequence"]
        check_gate, check_main, check_ring = step["if"]
        self.assertEqual(check_gate, GATE)
        self.assertEqual(check_main, {"condition": "state", "entity_id": MAIN, "state": "on"})
        self.assertEqual(check_ring["condition"], "template")
        self.assertEqual(step["then"], [{
            "action": "light.turn_on", "continue_on_error": True,
            "target": {"entity_id": "{{ repeat.item }}"},
            "data": {"brightness_pct": 100, "hs_color": [0, 100]},
        }])
        self.assertNotIn("else", step)
        env = jinja2.Environment(undefined=jinja2.StrictUndefined)
        check = env.from_string(check_ring["value_template"])
        rings = dict(zip(RINGS, (top, bottom)))
        live = {MAIN: main, GATE["entity_id"]: gate}
        writes = []
        for ring in repeat["for_each"]:
            if all(live[c["entity_id"]] == c["state"] for c in (check_gate, check_main)):
                value = check.render(repeat={"item": ring}, states=lambda e: rings[e][0],
                                     state_attr=lambda e, k: rings[e][{"brightness": 1, "hs_color": 2}[k]])
                if value.strip() == "True":
                    writes.append(ring)
            live.update(between or {})
        return writes

    def test_direct_links_win_when_both_rings_are_already_red(self):
        self.assertEqual(self.corrections(self.RED, ("on", 255, [0.0, 100.0])), [])
        self.assertEqual(self.corrections(("on", 255, (360, 100)), self.RED), [])
        self.assertEqual(self.corrections(self.DARK, self.DARK), list(RINGS))

    def test_only_the_wrong_ring_is_corrected_once(self):
        for wrong in (self.DARK, ("on", 12, (0, 100)), ("on", 255, None),
                      ("on", 255, [120, 100]), ("on", 255, [0, 0])):
            self.assertEqual(self.corrections(wrong, self.RED), [RING_TOP])
            self.assertEqual(self.corrections(self.RED, wrong), [RING_BOTTOM])
        for state in ("unavailable", "unknown", None):
            missing = (state, None, None)
            self.assertEqual(self.corrections(missing, self.DARK), [RING_BOTTOM])
            self.assertEqual(self.corrections(self.DARK, missing), [RING_TOP])

    def test_recheck_after_wait_and_before_each_channel(self):
        for state in ("off", "unknown", "unavailable"):
            self.assertEqual(self.corrections(self.DARK, self.DARK, main=state), [])
            self.assertEqual(self.corrections(self.DARK, self.DARK, gate=state), [])
            for key in (MAIN, GATE["entity_id"]):
                self.assertEqual(self.corrections(self.DARK, self.DARK, between={key: state}), [RING_TOP])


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

    def test_t1_turns_off_hue_then_dining_and_kitchen_even_on_hue_error(self) -> None:
        # Hue first while still powered. Only this step may fail without aborting.
        self.assertEqual(AUTOMATIONS["magguu_ccu_wohn_esszimmer_aus"]["action"], [
            {"action": "light.turn_off", "continue_on_error": True, "target": {"entity_id": HUE_ROOMS}},
            {"action": "switch.turn_off", "target": {"entity_id": [
                "switch.esszimmer_esszimmer_licht", "switch.kuche_kuche_licht",
            ]}},
        ])

    def test_t2_sets_both_hue_rooms(self) -> None:
        for automation_id, level in (
            ("magguu_ccu_hue_wohn_esszimmer_100", 100),
            ("magguu_ccu_hue_wohn_esszimmer_50", 50),
        ):
            self.assertEqual(self.single_action(automation_id), {
                "action": "light.turn_on",
                "target": {"entity_id": HUE_ROOMS},
                "data": {"brightness_pct": level},
            })

    def test_no_single_hue_lamps_or_ccu_virtuals(self) -> None:
        text = PACKAGE_PATH.read_text(encoding="utf-8")
        for lamp in ("light.wohnzimmer_licht_fenster", "light.wohnzimmer_hue_play", "light.wohnzimmer_licht_sideboard",
                     "light.computerbereich", "light.esszimmer_signe_gradient"):
            self.assertNotIn(lamp, text)

    def test_four_covers_stop_together_if_any_moves(self) -> None:
        for automation_id, otherwise in (
            ("magguu_ccu_rollade_mitte_hoch", "cover.close_cover"),  # T3
            ("magguu_ccu_rollade_mitte_runter", "cover.open_cover"),  # T4
        ):
            step = self.single_action(automation_id)
            self.assertEqual(step["if"], [{
                "condition": "state", "entity_id": COVERS, "match": "any", "state": ["opening", "closing"],
            }])
            self.assertEqual(step["then"], [{"action": "cover.stop_cover", "target": {"entity_id": COVERS}}])
            self.assertEqual(step["else"], [{"action": otherwise, "target": {"entity_id": COVERS}}])

    def test_any_moving_cover_means_stop(self) -> None:
        """match: any = OR over the four covers (simulated like HA's state condition)."""
        cond = self.single_action("magguu_ccu_rollade_mitte_hoch")["if"][0]

        def moving(states: dict[str, str]) -> bool:
            hits = [states[e] in cond["state"] for e in cond["entity_id"]]
            return any(hits) if cond["match"] == "any" else all(hits)

        idle = dict.fromkeys(COVERS, "open")
        self.assertFalse(moving(idle))
        for cover in COVERS:
            for state in ("opening", "closing"):
                self.assertTrue(moving({**idle, cover: state}), (cover, state))

    def test_covers_are_documented(self) -> None:
        documented = (ROOT / "docs" / "entities.md").read_text(encoding="utf-8")
        for entity in (*COVERS, *BED_COVERS, BED_DOOR, BUTTONS[BED_UP][0], BUTTONS[BED_DOWN][0]):
            self.assertIn(f"`{entity}`", documented)

    def test_bedroom_stop_precedes_door_guard_and_both_directions(self):
        for key in (BED_UP, BED_DOWN):
            self.assertIn(key, AUTOMATIONS)
            step = self.single_action(key)
            self.assertEqual(step["if"], [{"condition": "state", "entity_id": BED_COVERS,
                                           "match": "any", "state": ["opening", "closing"]}])
            self.assertEqual(step["then"], [{"action": "cover.stop_cover", "target": {"entity_id": BED_COVERS}}])
            self.assertEqual(len(AUTOMATIONS[key]["condition"]), 2)  # gate and event only, never the door
            idle = step["else"]
            if key == BED_DOWN:
                self.assertEqual(idle[0], {"condition": "state", "entity_id": BED_DOOR, "state": "off"})
                idle = idle[1:]
            self.assertEqual(idle, [{"action": "cover.open_cover" if key == BED_UP else "cover.close_cover",
                                     "target": {"entity_id": BED_COVERS}}])
            for door in ("on", "off", "unknown", "unavailable", None):
                for left, right in (("open", "closed"), ("opening", "closed"), ("open", "closing")):
                    moving = any(s in step["if"][0]["state"] for s in (left, right))
                    sent = []
                    for action in step["then" if moving else "else"]:
                        if "condition" in action:
                            if door != action["state"]:
                                break
                        else:
                            sent.append(action["action"])
                    expected = ["cover.open_cover"] if key == BED_UP else ["cover.close_cover"] if door == "off" else []
                    self.assertEqual(sent, ["cover.stop_cover"] if moving else expected, (key, left, right, door))


class _State:
    def __init__(self, state: str, event_type: str | None = None) -> None:
        self.state = state
        self.attributes = {"event_type": event_type} if event_type else {}


@unittest.skipUnless(jinja2, "jinja2 not installed")
class EventTemplateTest(unittest.TestCase):
    def fires(self, automation_id: str, from_state, to_state) -> bool:
        template = event_template(AUTOMATIONS[automation_id])
        def as_timestamp(value, default=None):
            try:
                return datetime.fromisoformat(str(value)).timestamp()
            except ValueError:
                return default

        out = jinja2.Environment(undefined=jinja2.StrictUndefined).from_string(template).render(
            as_timestamp=as_timestamp, trigger={"from_state": from_state, "to_state": to_state}
        )
        return out.strip() == "True"

    def test_bedroom_only_new_long_start_not_restore_or_release(self):
        for key in (BED_UP, BED_DOWN):
            self.assertIn(key, AUTOMATIONS)
            previous = _State("unknown")  # first real press after startup
            previous.last_changed = "2026-12-21T08:03:00+00:00"
            for event in EVENT_TYPES:
                current = _State("2026-12-21T08:04:24+00:00", event)
                self.assertEqual(self.fires(key, previous, current), event == "press_long_start")
            current = _State("2026-12-21T08:04:24+00:00", "press_long_start")
            for old in (None, _State("unavailable")):
                self.assertFalse(self.fires(key, old, current))
            for stale in ("2026-12-20T08:04:24+00:00", "unknown", "unavailable"):
                self.assertFalse(self.fires(key, previous, _State(stale, "press_long_start")))
            previous.state = "2026-12-21T08:03:00+00:00"
            self.assertTrue(self.fires(key, previous, current))
            self.assertFalse(self.fires(key, previous, None))
            self.assertFalse(self.fires(key, previous, _State(current.state)))
            current.attributes["restored"] = True
            self.assertFalse(self.fires(key, previous, current))

    def test_short_press_fires_only_on_press_short(self) -> None:
        pressed = "2026-12-20T10:00:00.000+00:00"
        for event_type in EVENT_TYPES:
            to_state = _State(pressed, event_type)
            # "unknown" = never pressed since start; the first press must count.
            self.assertEqual(self.fires("magguu_ccu_wohn_esszimmer_aus", _State("unknown"), to_state),
                             event_type == "press_short", event_type)
            self.assertEqual(self.fires("magguu_ccu_hue_wohn_esszimmer_50", _State("unknown"), to_state),
                             event_type == "press_long_start", event_type)

    def test_restored_or_returning_state_is_not_a_press(self) -> None:
        to_state = _State("2026-12-20T10:00:00.000+00:00", "press_short")
        self.assertFalse(self.fires("magguu_ccu_wohn_esszimmer_aus", None, to_state))
        self.assertFalse(self.fires("magguu_ccu_wohn_esszimmer_aus", _State("unavailable"), to_state))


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
