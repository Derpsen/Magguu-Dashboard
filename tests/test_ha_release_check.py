from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
_SPEC = importlib.util.spec_from_file_location(
    "ha_release_check", ROOT / "tools" / "ha-release-check.py"
)
if _SPEC is None or _SPEC.loader is None:
    raise RuntimeError("tools/ha-release-check.py")
check = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(check)


class HaReleaseCheckTest(unittest.TestCase):
    def test_reads_the_researched_version(self) -> None:
        text = "Stabile Home-Assistant-Version in der Recherche: **2026.12.2** (Release)."
        self.assertEqual(check.researched_version(text), "2026.12.2")

    def test_rejects_a_missing_line(self) -> None:
        with self.assertRaises(SystemExit):
            check.researched_version("keine Angabe")

    def test_release_tag_must_be_stable(self) -> None:
        self.assertEqual(check.latest_release('{"tag_name": "2026.12.2"}'), "2026.12.2")
        with self.assertRaises(SystemExit):
            check.latest_release('{"tag_name": "2026.12.0b1"}')
