"""Version/commit display and update hint (templates executed with jinja2 when installed)."""
from __future__ import annotations

from pathlib import Path
from typing import Any
import re
import tempfile
import unittest

from validate import load_yaml, validate_update_hint, validate_update_script, validate_updater

try:
    import jinja2
except ImportError:  # CI installs PyYAML only; the structural checks live in validate.py
    jinja2 = None

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = load_yaml(ROOT / "packages" / "magguu_dashboard.yaml")
SYSTEM = load_yaml(ROOT / "dashboard" / "magguu-dashboard" / "shared" / "sections" / "system.yaml")
SHA_A = "a" * 40
SHA_B = "b" * 40


def template_sensor(unique_id: str) -> dict:
    for block in PACKAGE["template"]:
        for sensor in block.get("sensor", []):
            if sensor.get("unique_id") == unique_id:
                return sensor
    raise AssertionError(unique_id)


def version_card() -> dict:
    def walk(node):
        if isinstance(node, dict):
            if node.get("primary") == "Dashboard-Version":
                return node
            node = list(node.values())
        for child in node if isinstance(node, list) else []:
            found = walk(child)
            if found:
                return found
        return None

    found = walk(SYSTEM)
    if found:
        return found
    raise AssertionError("Dashboard-Version card")


def render(template: str, states: dict[str, str], value_json=None) -> str:
    env = jinja2.Environment()
    env.filters["regex_match"] = lambda value, find: re.match(find, str(value)) is not None
    env.tests["regex_match"] = env.filters["regex_match"]
    context = {
        "states": lambda entity_id: states.get(entity_id, "unknown"),
        "is_state": lambda entity_id, value: states.get(entity_id) == value,
        "value_json": value_json,
    }
    context["entity"] = "sensor.magguu_dashboard_update_hinweis"
    return " ".join(env.from_string(template).render(**context).split())


class StructureTest(unittest.TestCase):
    def test_installed_commit_default_is_unknown(self) -> None:
        self.assertEqual(template_sensor("magguu_dashboard_commit")["state"], "unbekannt")

    def test_update_script_refreshes_after_success(self) -> None:
        script = PACKAGE["script"]["magguu_dashboard_aktualisieren"]["sequence"]
        success = next(step for step in script if "if" in step)["then"]
        actions = [step["action"] for step in success]
        self.assertIn("template.reload", actions)
        self.assertIn("homeassistant.update_entity", actions)
        for step in success:
            if step["action"] in {"template.reload", "homeassistant.update_entity"}:
                self.assertTrue(step.get("continue_on_error"))


class ValidatorEnforcesUpdateHintTest(unittest.TestCase):
    """validate.py rejects a tampered update-hint setup (mutated copies of the real files)."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.package = (ROOT / "packages" / "magguu_dashboard.yaml").read_text(encoding="utf-8")
        self.system = (ROOT / "dashboard" / "magguu-dashboard" / "shared" / "sections" / "system.yaml").read_text(encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def errors(self, package: str | None = None, system: str | None = None) -> list[str]:
        (self.root / "packages").mkdir(exist_ok=True)
        (self.root / "packages" / "magguu_dashboard.yaml").write_text(package or self.package, encoding="utf-8")
        card = self.root / "dashboard" / "magguu-dashboard" / "shared" / "sections" / "system.yaml"
        card.parent.mkdir(parents=True, exist_ok=True)
        card.write_text(system or self.system, encoding="utf-8")
        return validate_update_hint(self.root)

    def assert_rejected(self, package: str | None, fragment: str, system: str | None = None) -> None:
        errors = self.errors(package, system)
        self.assertTrue(any(fragment in e for e in errors), (fragment, errors))

    def mutate(self, old: str, new: str) -> str:
        self.assertIn(old, self.package)
        return self.package.replace(old, new, 1)

    def test_repo_is_accepted(self) -> None:
        self.assertEqual(self.errors(), [])
        self.assertEqual(validate_update_hint(ROOT), [])

    def test_rest_url_must_be_fixed(self) -> None:
        url = "https://api.github.com/repos/Derpsen/Magguu-Dashboard/releases/latest"
        self.assert_rejected(self.mutate(url, "https://example.invalid/x"), "GitHub-Release-URL")
        main = "https://api.github.com/repos/Derpsen/Magguu-Dashboard/commits/main"
        self.assert_rejected(self.mutate(url, main), "GitHub-Release-URL")

    def test_polling_at_most_hourly(self) -> None:
        self.assert_rejected(self.mutate("scan_interval: 3600", "scan_interval: 60"), "scan_interval")

    def test_no_secrets_or_auth(self) -> None:
        self.assert_rejected(self.mutate("User-Agent: magguu-dashboard", "Authorization: !secret x"), "ohne Secrets")
        self.assert_rejected(self.mutate("    timeout: 15\n", "    timeout: 15\n    authentication: basic\n"), "ohne Secrets")

    def test_extra_rest_keys_and_headers_rejected(self) -> None:
        self.assert_rejected(self.mutate("    timeout: 15\n", "    timeout: 15\n    verify_ssl: false\n"), "verify_ssl")
        self.assert_rejected(self.mutate("User-Agent: magguu-dashboard", "X-Evil: 1"), "headers")

    def test_main_commit_only_reads_sha_with_fallback(self) -> None:
        self.assert_rejected(
            self.mutate("value_json.target_commitish | string", "value_json.body | string"), "value_json.target_commitish"
        )
        self.assert_rejected(self.mutate("else 'unbekannt' }}", "else 'x' }}"), "Fallback")

    def test_installed_commit_sensor_state_validated(self) -> None:
        self.assert_rejected(self.mutate('state: "unbekannt"', 'state: "abc; rm -rf /"'), "40-stellige SHA")
        self.assertEqual(self.errors(self.mutate('state: "unbekannt"', f'state: "{SHA_A}"')), [])

    def test_hint_must_validate_both_shas(self) -> None:
        self.assert_rejected(self.mutate("not (main | regex_match('^[0-9a-f]{40}$'))", "false"), "regex_match")

    def test_missing_sensors_rejected(self) -> None:
        self.assert_rejected(self.mutate("unique_id: magguu_dashboard_commit", "unique_id: other"), "magguu_dashboard_commit fehlt")
        self.assert_rejected(self.mutate("unique_id: magguu_dashboard_update_hinweis", "unique_id: other"), "update_hinweis fehlt")

    def test_card_must_show_sensors(self) -> None:
        self.assert_rejected(None, "Versionskarte", self.system.replace("sensor.magguu_dashboard_commit", "sensor.x"))


class UpdaterHardeningTest(unittest.TestCase):
    def test_download_must_stay_https_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixed = (ROOT / "update-ha.sh").read_text(encoding="utf-8")
            for old in ("CURL_PROTO='=https'", '--proto "$CURL_PROTO"', "--max-time 20"):
                self.assertIn(old, fixed)
                (root / "update-ha.sh").write_text(fixed.replace(old, "", 1), encoding="utf-8")
                self.assertTrue(validate_updater(root), old)


    def test_release_pin_is_enforced(self) -> None:
        fixed = (ROOT / "update-ha.sh").read_text(encoding="utf-8")
        url_line = next(line for line in fixed.splitlines() if line.startswith("ARCHIVE_URL="))
        sha_line = next(line for line in fixed.splitlines() if line.startswith("ARCHIVE_SHA256="))
        branch = "ARCHIVE_URL=https://github.com/Derpsen/Magguu-Dashboard/archive/refs/heads/main.tar.gz"
        mutations = (
            (url_line, branch),
            (url_line, url_line.replace("magguu-dashboard-", "magguu-dashboard-9.9.9-x-", 1)),
            (sha_line, "ARCHIVE_SHA256="),
            (sha_line, sha_line + "\n" + sha_line),
            ('[ "$ARCHIVE_ACTUAL_SHA256" != "$ARCHIVE_SHA256" ]', "false"),
            ('cp -p "$UPDATER_KEEP" "$UPDATER_PATH"', ":"),
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "update-ha.sh").write_text(fixed, encoding="utf-8")
            self.assertEqual(validate_updater(root), [])
            for old, new in mutations:
                self.assertIn(old, fixed)
                (root / "update-ha.sh").write_text(fixed.replace(old, new, 1), encoding="utf-8")
                self.assertTrue(validate_updater(root), new)

    def test_hash_is_checked_before_unpacking(self) -> None:
        fixed = (ROOT / "update-ha.sh").read_text(encoding="utf-8")
        unpack = '  tar -xzf "$ARCHIVE" -C "$WORK_DIR"\n'
        self.assertIn(unpack, fixed)
        moved = fixed.replace(unpack, "", 1).replace('  ARCHIVE_ACTUAL_SHA256=', unpack + '  ARCHIVE_ACTUAL_SHA256=', 1)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "update-ha.sh").write_text(moved, encoding="utf-8")
            self.assertTrue(any("vor dem Entpacken" in e for e in validate_updater(root)))

    def test_download_stays_within_ha_timeout(self) -> None:
        fixed = (ROOT / "update-ha.sh").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "update-ha.sh").write_text(fixed, encoding="utf-8")
            self.assertEqual(validate_updater(root), [])
            for old, new in (
                ("--max-time 20", "--max-time 120"),
                ("--retry 1 ", "--retry 3 "),
                ("--retry-delay 2 ", ""),
            ):
                self.assertIn(old, fixed)
                (root / "update-ha.sh").write_text(fixed.replace(old, new, 1), encoding="utf-8")
                self.assertTrue(validate_updater(root), old)


class UpdateScriptTimeoutTest(unittest.TestCase):
    def errors(self, text: str) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "packages" / "magguu_dashboard.yaml"
            path.parent.mkdir()
            path.write_text(text, encoding="utf-8")
            return validate_update_script({path: load_yaml(path)}, root)

    def test_real_package_passes(self) -> None:
        text = (ROOT / "packages" / "magguu_dashboard.yaml").read_text(encoding="utf-8")
        self.assertEqual(self.errors(text), [])

    def test_restart_must_clear_stuck_update_status(self) -> None:
        text = (ROOT / "packages" / "magguu_dashboard.yaml").read_text(encoding="utf-8")
        self.assertEqual(self.errors(text), [])
        without = text.replace("event: start\n", "event: shutdown\n", 1)
        self.assertTrue(any("Neustart" in error for error in self.errors(without)))

    def test_mutations_rejected(self) -> None:
        text = (ROOT / "packages" / "magguu_dashboard.yaml").read_text(encoding="utf-8")
        for old in ("        continue_on_error: true\n      - if:", "update_result is defined and "):
            self.assertIn(old, text)
            mutated = text.replace(old, "      - if:" if old.endswith("if:") else "", 1)
            self.assertTrue(self.errors(mutated), old)


@unittest.skipUnless(jinja2, "jinja2 not installed")
class UpdateScriptTemplateTest(unittest.TestCase):
    """The if/else templates render without update_result (shell_command timed out)."""

    def render(self, template: str, **variables: Any) -> str:
        env = jinja2.Environment()
        return " ".join(env.from_string(template).render(**variables).split())

    def test_missing_result_goes_to_error_branch(self) -> None:
        steps = PACKAGE["script"]["magguu_dashboard_aktualisieren"]["sequence"]
        branch = next(step for step in steps if "if" in step)
        self.assertEqual(self.render(branch["if"]), "False")
        self.assertEqual(self.render(branch["if"], update_result={"returncode": 0}), "True")
        self.assertEqual(self.render(branch["if"], update_result={"returncode": 1}), "False")
        message = next(s for s in branch["else"] if s["action"] == "persistent_notification.create")["data"]["message"]
        self.assertIn("Zeitlimit", self.render(message))
        self.assertIn("boom", self.render(message, update_result={"returncode": 1, "stderr": "boom"}))


@unittest.skipUnless(jinja2, "jinja2 not installed")
class TemplateTest(unittest.TestCase):
    hint = None

    @classmethod
    def setUpClass(cls) -> None:
        cls.hint = template_sensor("magguu_dashboard_update_hinweis")["state"]
        cls.rest = PACKAGE["rest"][0]["sensor"][0]["value_template"]

    def hint_for(self, installed: str, main: str) -> str:
        return render(
            self.hint,
            {"sensor.magguu_dashboard_commit": installed, "sensor.magguu_dashboard_main_commit": main},
        )

    def test_hint_states(self) -> None:
        self.assertEqual(self.hint_for(SHA_A, SHA_A), "aktuell")
        self.assertEqual(self.hint_for(SHA_A, SHA_B), "verfuegbar")

    def test_hint_unknown_is_fail_safe(self) -> None:
        for installed, main in (
            ("unbekannt", SHA_A),
            (SHA_A, "unbekannt"),
            (SHA_A, "unavailable"),
            ("unknown", "unavailable"),
            (SHA_A, "<img src=x onerror=alert(1)>"),
            (SHA_A, SHA_A[:7]),
        ):
            self.assertEqual(self.hint_for(installed, main), "unbekannt", (installed, main))

    def test_rest_value_template(self) -> None:
        self.assertEqual(render(self.rest, {}, {"target_commitish": SHA_B}), SHA_B)
        self.assertEqual(render(self.rest, {}, {"target_commitish": SHA_B + "x" * 300}), SHA_B)
        # A release created without --target <sha> names a branch: no SHA, hint "unbekannt".
        self.assertEqual(self.hint_for(SHA_A, render(self.rest, {}, {"target_commitish": "main"})), "unbekannt")
        for bad in ({"message": "API rate limit exceeded"}, {"sha": SHA_B}, [], "x", None):
            self.assertEqual(render(self.rest, {}, bad), "unbekannt", bad)

    def card_text(self, installed: str, main: str, hint: str, version: str = "6.10.1-dev") -> str:
        return render(
            version_card()["secondary"],
            {
                "sensor.magguu_dashboard_commit": installed,
                "sensor.magguu_dashboard_main_commit": main,
                "sensor.magguu_dashboard_update_hinweis": hint,
                "sensor.magguu_dashboard_version": version,
            },
        )

    def test_card_shows_version_sha_and_hint(self) -> None:
        self.assertEqual(self.card_text(SHA_A, SHA_A, "aktuell"), "6.10.1-dev · aaaaaaa · aktuell mit Release")
        out = self.card_text(SHA_A, SHA_B, "verfuegbar")
        self.assertIn("6.10.1-dev · aaaaaaa", out)
        self.assertIn("Neues Release (bbbbbbb)", out)
        out = self.card_text("unbekannt", "unavailable", "unbekannt")
        self.assertIn("Commit unbekannt", out)
        self.assertIn("Update-Prüfung unbekannt", out)


if __name__ == "__main__":
    unittest.main()
