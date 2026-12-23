"""Browser regressions for responsive grids and native disclosure displacement."""

import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "designed" / "scripts" / "measure-web.cjs"


class FlowGeometryTests(unittest.TestCase):
    def measure(self, source, *args):
        with TemporaryDirectory(prefix="private-flow-") as directory:
            fixture = Path(directory) / "fixture.html"
            fixture.write_text("<!doctype html><title>private-flow-title</title>" + source, encoding="utf-8")
            command = ["node", RUNNER, *args]
            executable = os.environ.get("DESIGNED_CHROMIUM_EXECUTABLE")
            if executable:
                command.extend(["--executable", executable])
            result = subprocess.run(command + [fixture], cwd=ROOT, capture_output=True, text=True, timeout=90)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("private-flow", result.stdout)
        self.assertNotIn("responsiveGridSamples", result.stdout)
        return json.loads(result.stdout)["runs"]

    def test_grid_reports_breaks_only_where_they_are_observed(self):
        runs = self.measure("""
<style>
  body { margin: 0; }
  section { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); margin-bottom: 8px; }
  article { min-height: 40px; }
  @media (max-width: 400px) and (prefers-color-scheme: light) {
    .private-flow-overflows { grid-template-columns: repeat(2, minmax(200px, 1fr)); }
    .private-flow-overlaps article:first-child { width: 200px; }
  }
</style>
<section class="private-flow-overflows"><article>A</article><article>B</article></section>
<section class="private-flow-overlaps"><article>C</article><article>D</article></section>
""", "--sizes", "640x480,320x480", "--scheme", "both")
        signals = [run["reviewSignals"]["responsiveGridBreaks"] for run in runs]
        self.assertEqual([len(items) for items in signals], [0, 0, 2, 0])
        overflow, overlap = signals[2]
        self.assertEqual(overflow["kind"], "horizontal-overflow")
        self.assertEqual(overflow["overflow"], {"left": 0, "right": 80})
        self.assertEqual(overlap["kind"], "item-overlap")
        self.assertEqual(overlap["overlap"], {"width": 40, "height": 40})
        for finding in (overflow, overlap):
            self.assertEqual(finding["baseline"], {"width": 640, "height": 480, "gridWidth": 640})
            self.assertEqual(finding["observed"], {"width": 320, "height": 480, "gridWidth": 320})

    def test_grid_allows_intentional_reflow_scroll_and_explicit_overlay(self):
        runs = self.measure("""
<style>
  body { margin: 0; }
  section { display: grid; gap: 8px; grid-template-columns: repeat(2, minmax(0,1fr)); }
  article { min-height: 40px; }
  @media (max-width: 400px) {
    .healthy { grid-template-columns: minmax(0, 1fr); }
    .scroll { overflow-x: auto; grid-template-columns: repeat(2, 200px); }
    .overlay article { grid-area: 1 / 1; }
    .excluded { grid-template-columns: repeat(2, 200px); }
  }
</style>
<main>
  <section class="healthy"><article>A</article><article>B</article><article>C</article></section>
  <section class="scroll"><article>D</article><article>E</article></section>
  <section class="overlay"><article>F</article><article>G</article></section>
</main>
<section class="excluded"><article>H</article><article>I</article></section>
""", "--sizes", "320x480,640x480", "--selector", "main")
        self.assertEqual([run["reviewSignals"]["responsiveGridBreaks"] for run in runs], [[], []])

    def test_grid_requires_a_comparable_healthy_width_and_complete_scope(self):
        source = """
<style>
  body { margin: 0; }
  section { display: grid; grid-template-columns: repeat(2, minmax(200px, 1fr)); }
  article { min-height: 40px; }
</style>
<section><article>A</article><article>B</article></section>
"""
        persistent = self.measure(source, "--sizes", "320x480,360x480")
        self.assertEqual([run["reviewSignals"]["responsiveGridBreaks"] for run in persistent], [[], []])
        limited = self.measure(source, "--sizes", "320x480,640x480", "--selector", "section", "--limit", "2")
        self.assertEqual([run["reviewSignals"]["responsiveGridBreaks"] for run in limited], [[], []])

    def test_disclosure_reports_excess_shift_and_keeps_natural_flow_quiet(self):
        [run] = self.measure("""
<style>
  body { margin: 0; }
  summary { line-height: 24px; }
  .content { height: 80px; }
  button { display: block; }
  .broken:has(details[open]) button:first-child { transform: translateX(12px); }
  .broken:has(details[open]) button:last-child { transform: translateY(24px); }
</style>
<section class="healthy">
  <button>Above</button>
  <details><summary>private-flow-healthy</summary><div class="content"></div></details>
  <button>Below</button>
</section>
<section class="broken">
  <button>Above</button>
  <details open><summary>private-flow-broken</summary><div class="content"></div></details>
  <button>Below</button>
</section>
""", "--sizes", "400x440", "--explore-states")
        above, below = run["reviewSignals"]["disclosureSiblingDisplacement"]
        healthy, broken = run["stateExploration"]["traces"]
        self.assertEqual(above["disclosureSelector"], broken["selector"])
        self.assertEqual(below["disclosureSelector"], broken["selector"])
        self.assertNotEqual(above["disclosureSelector"], healthy["selector"])
        self.assertEqual(above["position"], "before")
        self.assertEqual(above["excess"], {"x": 12, "y": 0})
        self.assertEqual(below["position"], "after")
        self.assertEqual(below["delta"], {"x": 0, "y": 104})
        self.assertEqual(below["expected"], {"x": 0, "y": 80})
        self.assertEqual(below["excess"], {"x": 0, "y": 24})
        self.assertTrue(broken["steps"][-1]["restored"])

    def test_disclosure_signal_uses_exploration_opt_in_and_scope(self):
        source = """
<style>
  section:has(details[open]) button { transform: translateX(20px); }
  button { display: block; }
</style>
<section><button>Above</button><details><summary>Reveal</summary>Content</details></section>
"""
        [default] = self.measure(source, "--sizes", "400x440")
        self.assertNotIn("disclosureSiblingDisplacement", default["reviewSignals"])
        self.assertNotIn("stateExploration", default)
        [scoped] = self.measure(source, "--sizes", "400x440", "--explore-states", "--selector", "details")
        self.assertEqual(scoped["reviewSignals"]["disclosureSiblingDisplacement"], [])
