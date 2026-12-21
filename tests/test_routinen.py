"""Echte Paket-Templates mit Offline-Zuständen, ohne Home Assistant oder Dienste."""
import ast
import re
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
import unittest
from zoneinfo import ZoneInfo

import jinja2

from validate import load_resolved, load_yaml

import json
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "dashboard/magguu-dashboard"
PACKAGE = load_yaml(ROOT / "packages/magguu_dashboard.yaml")
CCU = load_yaml(ROOT / "packages/magguu_ccu_ersatz.yaml")["automation"]
SCRIPTS = {"script." + key for key in PACKAGE["script"]}
GATE = "input_boolean.magguu_ccu_ersatz"
T3 = "automation.ccu_ersatz_rollade_mitte_hoch_stopp_wandtaster_t3_kurz"
T4 = "automation.ccu_ersatz_rollade_mitte_runter_stopp_wandtaster_t4_kurz"
TEMPLATES = load_yaml(ROOT / "dashboard/magguu-dashboard/shared/templates/button_card.yaml")
HIGH = "magguu_ccu_rollade_mitte_hoch"
LOW = "magguu_ccu_rollade_mitte_runter"


def run_js(template, states, variables, now_ms):
    """Run a button-card JS template like button-card (function body) at a fixed time."""
    body = template.strip()[3:-3]
    script = (
        "const [states, variables, now] = JSON.parse(process.argv[1]); Date.now = () => now;"
        "const hass = {config: {time_zone: 'Europe/Berlin'}};"
        f"const fn = new Function('hass','states','entity','user','variables','html','helpers', {json.dumps(body)});"
        "process.stdout.write(String(fn(hass, states, undefined, {}, variables, () => '', {})));"
    )
    result = subprocess.run([shutil.which("node") or "node", "-e", script, json.dumps([states, variables, now_ms])],
                            check=True, capture_output=True, text=True, timeout=30)
    return result.stdout


def timestamp(value, default=None):
    try:
        return datetime.fromisoformat(str(value)).timestamp()
    except (ValueError, TypeError):
        return default


class States(dict):
    def __call__(self, key):
        return self[key].state if key in self else "unknown"

    @property
    def automation(self):
        return [s for k, s in self.items() if k.startswith("automation.")]

    def put(self, entity_id, state, **attrs):
        self[entity_id] = SimpleNamespace(entity_id=entity_id, state=state, attributes=attrs)


class RoutineTests(unittest.TestCase):
    def setUp(self):
        self.s = States()
        self.s.put(GATE, "on")
        self.env = jinja2.Environment(undefined=jinja2.StrictUndefined)
        self.env.globals.update(states=self.s, entity="sensor.magguu_routinen", as_timestamp=timestamp,
                                state_attr=lambda e, k: self.s[e].attributes.get(k) if e in self.s else None)
        self.env.filters["timestamp_custom"] = lambda ts, fmt, local: datetime.fromtimestamp(
            ts, ZoneInfo("Europe/Berlin" if local else "UTC")).strftime(fmt)
        self.sensors = {s["unique_id"]: s for b in PACKAGE["template"] for s in b.get("sensor", [])}
        self.assertIn("magguu_routinen", self.sensors)

    def render(self, code, **values):
        return self.env.from_string(code).render(**values).strip()

    def rows(self):
        item = self.sensors["magguu_routinen"]
        rows = ast.literal_eval(self.render(item["attributes"]["eintraege"]))
        self.s.put("sensor.magguu_routinen", self.render(item["state"]), eintraege=rows)
        return rows

    def test_inventory_and_cold_start(self):
        expected = {a["id"] for a in CCU} | SCRIPTS
        rows = self.rows()
        self.assertEqual(len(rows), len(expected))
        self.assertEqual({r["key"] for r in rows}, expected)
        self.assertTrue(all(r["name"] and r["raum"] and r["regel"] for r in rows))
        self.assertTrue(all(not r["ts"] and r["status"] == "Nicht verfügbar" for r in rows))

    def test_t1_lists_all_three_rooms_under_the_existing_id(self):
        row = next(r for r in self.rows() if r["key"] == "magguu_ccu_wohn_esszimmer_aus")
        self.assertEqual(row["name"], "Hue und Lichtschalter aus")
        self.assertEqual(row["raum"], "Wohnzimmer, Esszimmer und Küche")
        self.assertEqual(row["regel"], "Wandtaster Esszimmer · T1 kurz")

    def test_bedroom_button_rules(self):
        bedroom = [r for r in self.rows() if r["raum"] == "Schlafzimmer"]
        self.assertEqual({(r["name"], r["regel"]) for r in bedroom}, {
            ("Rollläden hoch oder Stopp", "Taste 2 oben lang"),
            ("Rollläden runter oder Stopp", "Taste 1 unten lang · nur bei Tür zu"),
        })

    def test_old_entity_ids_fresh_ids_and_renames(self):
        self.s.put(T3, "on")
        self.s.put(T4, "on")
        by_key = {r["key"]: r["entity"] for r in self.rows()}
        self.assertEqual((by_key[HIGH], by_key[LOW]), (T3, T4))
        for a in CCU:
            self.s.put("automation.neu_" + a["id"], "on", id=a["id"])
        self.s.put("automation.fremd", "on", id="nicht_im_paket")
        bound = {r["entity"] for r in self.rows() if r["key"] not in SCRIPTS}
        self.assertEqual(bound, {"automation.neu_" + a["id"] for a in CCU})

    def test_gate_off_unknown_running_and_disabled(self):
        self.s.put(T3, "on", id=HIGH)
        self.s.put(T4, "off", id=LOW)
        self.s.put("script.magguu_kochen", "off")
        self.s.put("script.magguu_gaming", "on")
        for gate, expected in (("off", "Gesperrt"), ("unavailable", "Nicht verfügbar"), ("on", "Aktiv")):
            self.s.put(GATE, gate)
            status = {r["key"]: r["status"] for r in self.rows()}
            self.assertEqual(status[HIGH], expected)
            self.assertEqual(status[LOW], "Inaktiv")
            self.assertEqual(status["script.magguu_kochen"], "Bereit")
            self.assertEqual(status["script.magguu_gaming"], "Läuft")
        self.s.put(T3, "on", id=HIGH, current=1)
        self.assertEqual(next(r for r in self.rows() if r["key"] == HIGH)["status"], "Läuft")

    def test_real_dates_descending_and_missing(self):
        self.s.put(T4, "off", id=LOW, last_triggered="2026-03-01T22:04:00+00:00")
        self.s.put(T3, "on", id=HIGH, last_triggered="2026-03-02T00:02:00+02:00")
        self.s.put("script.magguu_kochen", "off", last_triggered=None)
        self.s.put("script.magguu_gaming", "off", last_triggered="unavailable")
        rows = self.rows()
        self.assertEqual([r["key"] for r in rows if r["ts"]], [LOW, HIGH])
        self.assertIn("T4", rows[0]["regel"])
        self.assertIn("T3", rows[1]["regel"])

    def test_only_real_matching_events_enter_the_bounded_history(self):
        blocks = [b for b in PACKAGE["template"] if "triggers" in b]
        self.assertEqual(len(blocks), 1)
        block = blocks[0]
        self.assertEqual({t["event_type"] for t in block["triggers"]}, {"automation_triggered", "script_started"})
        self.s.put(T3, "on", id=HIGH)
        self.rows()
        guard = block["conditions"][0]["value_template"]
        history = self.sensors["magguu_routinen_verlauf"]["attributes"]["starts"]
        trigger = {"event": {"time_fired": "2026-04-03T22:20:00+00:00", "data": {}}}
        for ref, match in [(None, False), ("automation.fremd", False), (T3, True)]:
            trigger["event"]["data"]["entity_id"] = ref
            self.assertEqual(self.render(guard, trigger=trigger), str(match))
        old = [{"ts": n, "entity": T3} for n in range(12)]
        for restored in ({}, {"starts": old}):
            data = ast.literal_eval(self.render(history, trigger=trigger, this={"attributes": restored}))
            self.assertEqual(data[0], {"ts": timestamp(trigger["event"]["time_fired"]), "entity": T3})
            self.assertEqual(data[1:], restored.get("starts", [])[:11])

    def test_routines_are_reachable_and_read_only(self):
        for device in ("mobile", "tablet"):
            views = load_resolved(BASE / device / "dashboard.yaml", ROOT)["views"]
            pages = {v["path"]: v for v in views}
            self.assertIn("routinen", list(pages))
            nav = pages["routinen"]["sections"][0]["cards"][1]
            self.assertIn("routinen", [i.get("url") for i in nav["routes"]])
            self.assertIn("navigation_path': 'routinen'", str(pages["overview"]))
            for section in pages["routinen"]["sections"][1:]:
                for card in section["cards"]:
                    if card["type"] == "heading":
                        continue
                    for key in ("tap_action", "hold_action", "double_tap_action"):
                        merged = card.get(key) or TEMPLATES[card.get("template", "routine_timeline_v1")].get(key)
                        self.assertEqual(merged, {"action": "none"}, (card["type"], key))

    def timeline(self, variables=None, now="2026-04-04T10:00:00+02:00"):
        self.rows()
        states = {k: {"state": v.state, "attributes": v.attributes} for k, v in self.s.items()}
        return run_js(TEMPLATES["routine_timeline_v1"]["custom_fields"]["list"], states,
                      {"source": "last", "limit": 0, "never": True, **(variables or {})}, timestamp(now) * 1000)

    def test_timeline_groups_relative_times_and_never_started(self):
        self.s.put(T3, "on", id=HIGH, last_triggered="2026-04-04T09:48:00+02:00")
        self.s.put(T4, "on", id=LOW, last_triggered="2026-04-03T22:20:00+02:00")
        self.s.put("script.magguu_gute_nacht", "off", last_triggered="2026-03-30T23:00:00+02:00")
        self.s.put(GATE, "off")
        out = self.timeline()
        order = [out.index(x) for x in ("Heute", "Vier Rollläden runter", "Gestern", "Vier Rollläden hoch", "Älter", "Gute Nacht", "Noch nie gestartet")]
        self.assertEqual(order, sorted(order))
        self.assertIn("vor 12 Min", out)
        self.assertIn("22:20", out)
        self.assertIn("30.03. · 23:00", out)
        self.assertIn("rt-warn\">Gesperrt", out)
        self.assertIn("mdi:gesture-tap-button", out)
        self.assertIn("<details", out)
        self.assertNotIn("Keine Startzeit", out)
        self.assertNotIn("erfolgreich", out.lower())
        short = self.timeline({"limit": 3, "never": False})
        self.assertEqual(short.count("rt-item"), 3)
        self.assertNotIn("<details", short)

    def test_timeline_cold_start_history_and_escaping(self):
        out = self.timeline()
        self.assertIn("Noch keine Routine gestartet", out)
        self.assertIn("Noch nie gestartet (22)", out)
        self.assertIn("Keine Starts aufgezeichnet", self.timeline({"source": "history"}))
        self.s.put(T3, "on", id=HIGH)
        self.s.put("sensor.magguu_routinen_verlauf", "x", starts=[
            {"ts": timestamp("2026-04-04T09:00:00+02:00"), "entity": T3},
            {"ts": timestamp("2026-04-04T09:30:00+02:00"), "entity": "automation.<b>weg"},
        ])
        hist = self.timeline({"source": "history"})
        self.assertLess(hist.index("Zuordnung fehlt"), hist.index("Vier Rollläden runter"))
        self.assertNotIn("<b>", hist)
        self.assertIn("rt-chip", hist)  # gleiches Zeilenlayout wie „Letzter Start“ (6.14.0)
        self.assertIn("nicht verfügbar", run_js(TEMPLATES["routine_timeline_v1"]["custom_fields"]["list"], {}, {}, 0))

    def test_home_hides_admin_scripts_and_rows_cannot_overflow(self):
        for key, when in (("script.magguu_dashboard_aktualisieren", "09:58"), ("script.magguu_kochen", "09:40")):
            self.s.put(key, "off", last_triggered=f"2026-04-04T{when}:00+02:00")
        page = self.timeline()
        home = self.timeline({"limit": 3, "never": False, "admin": False})
        self.assertIn("Dashboard aktualisieren", page)
        self.assertNotIn("Dashboard aktualisieren", home)
        self.assertIn("Kochen", home)
        css = TEMPLATES["routine_timeline_v1"]["extra_styles"]
        self.assertRegex(css, r"\.rt-item\{[^}]*grid-template-columns:36px minmax\(0,1fr\) \d+px")
        for cls in ("rt-name", "rt-sub"):
            rule = re.search(r"\." + cls + r"\{([^}]*)\}", css).group(1)
            self.assertIn("text-overflow:ellipsis", rule)
            self.assertIn("white-space:nowrap", rule)
        bath = next(r for r in self.rows() if r["key"] == "magguu_ccu_bad_leuchtringe")
        self.assertEqual(bath["name"], "Leuchtringe")
        self.assertIn("Rot", bath["regel"])
        self.assertLessEqual(len(bath["regel"]), 40)
        self.assertIn("mdi:weather-sunset", self.timeline({"never": True}))
        recent = load_yaml(BASE / "shared/cards/routinen-kurz.yaml")
        self.assertIs(recent["variables"]["admin"], False)
