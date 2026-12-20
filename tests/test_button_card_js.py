"""Jedes button-card-JS-Template muss so kompilieren, wie button-card es aufruft.

button-card (v7) baut aus `[[[ ... ]]]` eine Funktion mit den Parametern
hass, states, entity, user, variables, html, helpers. Eine eigene Deklaration
eines dieser Namen (const/let/class) ist ein SyntaxError und zeigt live nur
„ButtonCardJSTemplateError“ (6.13.0: `let html` in routine_timeline_v1).
"""
import json
from pathlib import Path
import re
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
PARAMS = ("hass", "states", "entity", "user", "variables", "html", "helpers")
TEMPLATE = re.compile(r"\[\[\[(.*?)\]\]\]", re.S)


def js_templates():
    files = sorted((ROOT / "dashboard").rglob("*.yaml")) + sorted((ROOT / "docs/optional").glob("*.yaml"))
    for path in files:
        text = path.read_text(encoding="utf-8")
        for match in TEMPLATE.finditer(text):
            line = text.count("\n", 0, match.start()) + 1
            yield f"{path.relative_to(ROOT)}:{line}", match.group(1)


class ButtonCardJsTest(unittest.TestCase):
    def test_templates_found(self):
        self.assertGreater(len(list(js_templates())), 40)

    def test_no_redeclared_parameters(self):
        names = "|".join(PARAMS)
        decl = re.compile(rf"\b(?:const|let|var|class|function)\s+({names})\b")
        found = [(where, m.group(0)) for where, body in js_templates() for m in decl.finditer(body)]
        self.assertEqual(found, [])

    @unittest.skipUnless(shutil.which("node"), "node not installed")
    def test_every_template_compiles_with_button_card_parameters(self):
        items = [[where, body] for where, body in js_templates()]
        script = (
            "const items = JSON.parse(require('fs').readFileSync(0, 'utf8'));"
            f"const params = {json.dumps(list(PARAMS))};"
            "const bad = [];"
            "for (const [where, body] of items) {"
            "  try { new Function(...params, `'use strict'; ${body}`); }"
            "  catch (e) { bad.push(`${where}: ${e.message}`); }"
            "}"
            "process.stdout.write(JSON.stringify(bad));"
        )
        result = subprocess.run(["node", "-e", script], input=json.dumps(items), capture_output=True,
                                text=True, check=True, timeout=30)
        self.assertEqual(json.loads(result.stdout), [])
