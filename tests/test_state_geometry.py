"""Integration tests for geometry comparisons in native web-state traces."""

import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "designed" / "scripts" / "measure-web.cjs"
MAIN = ":root > :nth-child(2) > :nth-child(1)"


class StateGeometryTests(unittest.TestCase):
    def measure(self, html, *options):
        browser = os.environ.get("DESIGNED_CHROMIUM_EXECUTABLE")
        browser_option = ["--executable", browser] if browser else []
        with TemporaryDirectory() as directory:
            fixture = Path(directory) / "private-state-fixture.html"
            fixture.write_text(html, encoding="utf-8")
            result = subprocess.run(
                ["node", RUNNER, *browser_option, fixture, "--explore-states",
                 "--sizes", "400x640", *options],
                cwd=ROOT, capture_output=True, text=True, timeout=90,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("private-state", result.stdout)
        run, = json.loads(result.stdout)["runs"]
        return run["stateExploration"]

    def test_disclosure_compares_persistent_peers_and_restores_geometry(self):
        data = self.measure("""<!doctype html>
<style>
  body { margin: 0; }
  summary { line-height: 24px; }
  .private-state-disclosed { height: 80px; }
  button { display: block; }
</style>
<main aria-label="private-state-label">
  <button>Above</button>
  <details><summary>private-state-summary</summary>
    <div class="private-state-disclosed">private-state-disclosed</div>
  </details>
  <button>Below</button>
</main>
<button id="private-state-outside-scope">Outside</button>
""", "--selector", "main")
        trace, = data["traces"]
        initial, expanded, collapsed, restored = trace["steps"]
        self.assertNotIn("geometryComparison", initial)
        opening = expanded["geometryComparison"]
        self.assertEqual(opening["fromState"], "initial")
        self.assertEqual(opening["comparedCount"], 5)
        self.assertEqual(opening["newlyMeasurableCount"], 1)
        self.assertEqual(opening["changedCount"], 3)

        details, container, below = opening["changes"]
        self.assertEqual(details["selector"], trace["selector"])
        self.assertEqual(details["before"], initial["rect"])
        self.assertEqual(details["after"], expanded["rect"])
        self.assertEqual(details["delta"], {"x": 0, "y": 0, "width": 0, "height": 80})
        self.assertFalse(details["moved"])
        self.assertTrue(details["resized"])
        self.assertEqual(container["selector"], MAIN)
        self.assertEqual(below["selector"], MAIN + " > :nth-child(3)")
        self.assertTrue(below["moved"])
        self.assertFalse(below["resized"])
        self.assertEqual(below["delta"]["y"], 80)

        closing = collapsed["geometryComparison"]
        self.assertEqual(closing["fromState"], "expanded")
        self.assertEqual(closing["noLongerMeasurableCount"], 1)
        self.assertEqual(closing["changes"][-1]["delta"]["y"], -80)
        self.assertEqual(restored["geometryComparison"]["changes"], [])
        self.assertTrue(restored["restored"])

    def test_field_separates_focus_outline_from_movement_and_resizing(self):
        data = self.measure("""<!doctype html>
<style>
  main { display: flex; gap: 8px; }
  input { width: 80px; }
  input:focus { outline: 4px solid blue; }
  input:focus:valid { width: 120px; }
  button { flex: none; }
</style>
<main><input required type="email" aria-label="private-state-field">
  <button>Next</button></main>
""", "--selector", "main")
        trace, = data["traces"]
        steps = {step["state"]: step for step in trace["steps"]}
        for state in ("focused", "invalid", "restored"):
            with self.subTest(state=state):
                comparison = steps[state]["geometryComparison"]
                self.assertEqual(comparison["comparedCount"], 3)
                self.assertEqual(comparison["changedCount"], 0)
                self.assertEqual(comparison["changes"], [])
        corrected = steps["corrected"]["geometryComparison"]
        self.assertEqual(corrected["fromState"], "invalid")
        self.assertEqual(corrected["changedCount"], 2)
        field, button = corrected["changes"]
        self.assertEqual(field["selector"], trace["selector"])
        self.assertEqual(field["delta"]["width"], 40)
        self.assertEqual(button["delta"]["x"], 40)
        self.assertEqual(steps["cleared"]["geometryComparison"]["changes"][-1]["delta"]["x"], -40)

    def test_geometry_respects_scope_deduplication_and_element_limit(self):
        data = self.measure("""<!doctype html>
<style>
  input:focus { transform: translateX(.25px); }
  main:focus-within button { transform: translateX(20px); }
</style>
<main><section><input><button>Peer</button></section></main>
""", "--selector", "main, section", "--limit", "3")
        self.assertEqual(data["inspected"], 3)
        self.assertTrue(data["truncated"])
        trace, = data["traces"]
        focused = trace["steps"][1]["geometryComparison"]
        self.assertEqual(focused["comparedCount"], 3)
        self.assertEqual(focused["changes"], [])

    def test_geometry_report_bounds_changed_rectangles_per_step(self):
        peers = "<button>Peer</button>" * 25
        data = self.measure(f"""<!doctype html>
<style>
  main:focus-within button, input:focus {{ transform: translateX(20px); }}
</style>
<main>{peers}<input></main>
""", "--selector", "main")
        trace, = data["traces"]
        focused = trace["steps"][1]["geometryComparison"]
        self.assertEqual(focused["changedCount"], 26)
        self.assertEqual(len(focused["changes"]), data["geometryChangeLimit"])
        self.assertEqual(focused["changes"][0]["selector"], trace["selector"])


if __name__ == "__main__":
    unittest.main()
