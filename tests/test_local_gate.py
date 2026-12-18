from __future__ import annotations

from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class LocalGateTest(unittest.TestCase):
    def test_pre_push_runs_the_ci_pieces_that_used_to_be_missing(self) -> None:
        hook = (ROOT / ".githooks" / "pre-push").read_text(encoding="utf-8")
        script = (ROOT / "tools" / "check.sh").read_text(encoding="utf-8")
        self.assertIn("tools/check.sh", hook)
        self.assertIn("tools/drift-check.sh", script)
        self.assertIn("tests/test-install.sh", script)
        self.assertIn("validate.py", script)
        self.assertIn("unittest discover -s tests", script)
