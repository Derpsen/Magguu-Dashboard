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
RED = ("on", 255, (0, 100))
DARK = ("off", None, None)
DIM = ("on", 12, None)
SUN = "sun.sun"
ENABLE = GATE["entity_id"]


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

    def test_fast_first_pass_and_one_bounded_switch_recheck(self):
        actions = BAD_RINGS["action"]
        self.assertEqual(len(actions), 1)
        branch = actions[0]
        self.assertEqual(branch["if"], [{"condition": "trigger", "id": "licht_an"}])
        first, red, wait, again = branch["then"]
        self.assertEqual(first, {"delay": {"milliseconds": 300}})
        self.assertEqual(wait, {"delay": {"milliseconds": 900}})
        self.assertEqual(again, red)
        dim, retry = branch["else"]
        self.assertIn("repeat", dim)  # no delay before the first night/day check
        self.assertEqual(retry, {"if": [{"condition": "trigger", "id": "licht_aus"}],
                                 "then": [{"delay": {"milliseconds": 1200}}, dim]})

    def test_only_bsl_targets_and_no_night_color_commands(self):
        self.assertEqual(len(BAD_RINGS["action"]), 1)
        branch, = BAD_RINGS["action"]
        target = {"entity_id": "{{ repeat.item }}"}
        for path, state in ((branch["then"][1], "on"), (branch["else"][0], "off")):
            loop = path["repeat"]
            self.assertEqual(set(loop), {"for_each", "sequence"})
            self.assertEqual(loop["for_each"], list(RINGS))
            step, = loop["sequence"]
            self.assertEqual(step["if"][:2], [GATE, {"condition": "state", "entity_id": MAIN, "state": state}])
            self.assertNotIn("else", step)
        red, = branch["then"][1]["repeat"]["sequence"][0]["then"]
        night, day = branch["else"][0]["repeat"]["sequence"][0]["then"][0]["choose"]
        self.assertEqual(red, {"action": "light.turn_on", "continue_on_error": True,
                               "target": target, "data": {"brightness_pct": 100, "hs_color": [0, 100]}})
        self.assertEqual(night["sequence"], [{"action": "light.turn_on", "continue_on_error": True,
                                               "target": target, "data": {"brightness_pct": 5}}])
        self.assertEqual(day["sequence"], [{"action": "light.turn_off", "continue_on_error": True, "target": target}])


@unittest.skipUnless(jinja2, "jinja2 not installed")
class RingCorrectionTest(unittest.TestCase):
    def replay(self, trigger, top, bottom, *, sun="below_horizon", changes=(), between=None, initial=None):
        """Walk the actual YAML and Jinja with a virtual clock; apply feedback at its reported time."""
        live = {MAIN: "on" if trigger == "licht_an" else "off", ENABLE: "on", SUN: sun,
                RING_TOP: top, RING_BOTTOM: bottom, **(initial or {})}
        pending = list(changes)
        writes = []
        clock = 0
        env = jinja2.Environment(undefined=jinja2.StrictUndefined)

        def matches(c, ring):
            kind = c["condition"]
            if kind == "trigger":
                return c["id"] == trigger
            if kind == "or":
                return any(matches(part, ring) for part in c["conditions"])
            if kind == "state":
                for entity in _as_list(c["entity_id"]):
                    value = live[entity][0] if entity in RINGS else live[entity]
                    if value not in _as_list(c["state"]):
                        return False
                return True
            self.assertEqual(kind, "template")
            return env.from_string(c["value_template"]).render(
                repeat={"item": ring}, states=lambda e: live[e][0],
                state_attr=lambda e, k: live[e][{"brightness": 1, "hs_color": 2}[k]],
            ).strip() == "True"

        def visit(steps, ring=None):
            nonlocal clock
            for step in steps:
                if "delay" in step:
                    clock += step["delay"].get("milliseconds", 0) + 1000 * step["delay"].get("seconds", 0)
                    while pending and pending[0][0] <= clock:
                        live.update(pending.pop(0)[1])
                elif "repeat" in step:
                    loop = step["repeat"]
                    for entity in loop["for_each"]:
                        visit(loop["sequence"], entity)
                        live.update(between or {})
                elif "if" in step:
                    passed = all(matches(c, ring) for c in step["if"])
                    visit(step.get("then" if passed else "else", []), ring)
                elif "choose" in step:
                    for option in step["choose"]:
                        if all(matches(c, ring) for c in option["conditions"]):
                            visit(option["sequence"], ring)
                            break
                elif "condition" in step:
                    if not matches(step, ring):
                        return
                elif "stop" in step:
                    return
                else:
                    self.assertIn(step["action"], ("light.turn_on", "light.turn_off"))
                    level = step.get("data", {}).get("brightness_pct", 0)
                    writes.append((clock, ring, level))
                    live[ring] = {0: DARK, 5: DIM, 100: RED}[level]

        if all(matches(c, None) for c in BAD_RINGS["condition"]):
            visit(BAD_RINGS["action"])
        return writes

    def test_red_at_300_then_repair_only_late_off(self):
        self.assertEqual(self.replay("licht_an", DARK, DIM, changes=[(944, {RING_TOP: DARK})]),
                         [(300, RING_TOP, 100), (300, RING_BOTTOM, 100), (1200, RING_TOP, 100)])
        self.assertEqual(self.replay("licht_an", DARK, DARK, changes=[(290, {RING_TOP: RED, RING_BOTTOM: RED})]), [])
        self.assertEqual(self.replay("licht_an", RED, RED, changes=[(609, {RING_BOTTOM: DARK})]),
                         [(1200, RING_BOTTOM, 100)])

    def test_night_immediate_then_repair_direct_link_reports(self):
        self.assertEqual(self.replay("licht_aus", RED, RED, changes=[(348, {RING_TOP: DARK}), (686, {RING_BOTTOM: DARK})]),
                         [(0, RING_TOP, 5), (0, RING_BOTTOM, 5), (1200, RING_TOP, 5), (1200, RING_BOTTOM, 5)])
        self.assertEqual(self.replay("licht_aus", DIM, DIM, changes=[(913, {RING_TOP: DARK})]), [(1200, RING_TOP, 5)])
        self.assertEqual(self.replay("licht_aus", DARK, RED), [(0, RING_TOP, 5), (0, RING_BOTTOM, 5)])

    def test_skip_correct_rings_and_handle_brightness_rounding(self):
        self.assertEqual(self.replay("licht_aus", DIM, ("on", 13, (0, 100))), [])
        self.assertEqual(self.replay("licht_an", RED, ("on", 255, (360, 100))), [])
        for wrong in (DARK, ("on", 12, (0, 100)), ("on", 255, None), ("on", 255, [120, 100]), ("on", 255, [0, 0])):
            self.assertEqual(self.replay("licht_an", wrong, RED), [(300, RING_TOP, 100)])
            self.assertEqual(self.replay("licht_an", RED, wrong), [(300, RING_BOTTOM, 100)])

    def test_day_and_changed_sun_are_evaluated_per_pass(self):
        self.assertEqual(self.replay("licht_aus", RED, DARK, sun="above_horizon", changes=[(913, {RING_BOTTOM: RED})]),
                         [(0, RING_TOP, 0), (1200, RING_BOTTOM, 0)])
        self.assertEqual(self.replay("licht_aus", DIM, DIM, changes=[(500, {SUN: "above_horizon"})]),
                         [(1200, RING_TOP, 0), (1200, RING_BOTTOM, 0)])
        self.assertEqual(self.replay("licht_aus", DARK, DARK, sun="above_horizon", changes=[(500, {SUN: "below_horizon"})]),
                         [(1200, RING_TOP, 5), (1200, RING_BOTTOM, 5)])

    def test_start_sun_and_activation_only_reconcile_once_with_known_states(self):
        for trigger in ("sonne", "start", "ersatz_an"):
            self.assertEqual(self.replay(trigger, DARK, DIM, changes=[(600, {RING_TOP: DARK})]), [(0, RING_TOP, 5)])
            self.assertEqual(self.replay(trigger, DARK, DARK, initial={MAIN: "on"}), [])
            for key in (MAIN, SUN, ENABLE, *RINGS):
                self.assertEqual(self.replay(trigger, RED, RED, initial={key: ("unknown", None, None) if key in RINGS else "unknown"}), [])

    def test_recheck_gate_and_direction_at_each_delay_and_between_rings(self):
        for trigger, switched, level in (("licht_an", "off", 100), ("licht_aus", "on", 5)):
            for change in ({MAIN: switched}, {ENABLE: "off"}, {MAIN: "unknown"}, {ENABLE: "unavailable"}):
                self.assertEqual(self.replay(trigger, DARK, DARK, initial=change), [])
                self.assertEqual(self.replay(trigger, DARK, DARK, between=change), [(300 if level == 100 else 0, RING_TOP, level)])
                correct = RED if level == 100 else DIM
                self.assertEqual(self.replay(trigger, correct, correct, changes=[(944, {RING_TOP: DARK, **change})]), [])
        self.assertEqual(self.replay("licht_an", DARK, DARK, changes=[(150, {ENABLE: "off"})]), [])
        self.assertEqual(self.replay("licht_an", DARK, DARK, changes=[(150, {MAIN: "off"})]), [])

    def test_unavailable_ring_or_sun_never_written(self):
        for state in ("unknown", "unavailable", None):
            missing = (state, None, None)
            self.assertEqual(self.replay("licht_an", missing, DARK), [(300, RING_BOTTOM, 100)])
            self.assertEqual(self.replay("licht_aus", DARK, missing), [(0, RING_TOP, 5)])
            self.assertEqual(self.replay("licht_aus", RED, RED, sun=state), [])
            self.assertEqual(self.replay("licht_aus", DIM, DIM, changes=[(900, {SUN: state, RING_TOP: DARK})]), [])
            self.assertEqual(self.replay("licht_an", RED, RED, changes=[(900, {RING_BOTTOM: missing})]), [])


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

    def test_bedroom_stop_precedes_both_directions_without_door_guard(self):
        for key, direction in ((BED_UP, "cover.open_cover"), (BED_DOWN, "cover.close_cover")):
            with self.subTest(key=key):
                # No door state, including open or unavailable, may block either button.
                self.assertNotIn(BED_DOOR, str(AUTOMATIONS[key]))
                self.assertEqual(len(AUTOMATIONS[key]["condition"]), 2)  # gate and long start
                self.assertEqual(self.single_action(key), {
                    "if": [{"condition": "state", "entity_id": BED_COVERS,
                            "match": "any", "state": ["opening", "closing"]}],
                    "then": [{"action": "cover.stop_cover", "target": {"entity_id": BED_COVERS}}],
                    "else": [{"action": direction, "target": {"entity_id": BED_COVERS}}],
                })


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
