"""Browser regressions for label overflow, fixed actions, and decorative rules."""

import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "designed" / "scripts" / "measure-web.cjs"


class Static15Tests(unittest.TestCase):
    def measure(self, fixture):
        with TemporaryDirectory() as directory:
            file = Path(directory) / "fixture.html"
            file.write_text("<!doctype html><title>private-static-title</title>" + fixture, encoding="utf-8")
            executable = os.environ.get("DESIGNED_CHROMIUM_EXECUTABLE")
            browser_option = ["--executable", executable] if executable else []
            result = subprocess.run(
                ["node", RUNNER, *browser_option, file, "--sizes", "400x420"],
                cwd=ROOT, capture_output=True, text=True, timeout=90,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn(directory, result.stdout)
            self.assertNotIn("private-static-", result.stdout)
            return json.loads(result.stdout)["runs"][0]["reviewSignals"]

    def test_button_label_overflow_uses_text_geometry_and_deduplicates(self):
        results = self.measure("""
<style>
  button, [role=button] { display: block; box-sizing: border-box; width: 130px; margin: 4px;
    padding: 4px; text-align: left; font: 16px/24px monospace; border: 1px solid; }
  .plain { white-space: nowrap; overflow: visible; }
  .ellipsis { display: block; overflow: hidden; white-space: nowrap; text-overflow: ellipsis; }
  .small-height { height: 36px; overflow: hidden; }
  .scroller { overflow: auto; white-space: nowrap; }
  .icon { display: inline-block; width: 150px; height: 10px; }
</style>
<button class="plain">private-static-label-too-wide</button>
<button><span class="ellipsis">private-static-ellipsis-no-recovery</span></button>
<button><span class="ellipsis" title="private-static-recoverable">private-static-recoverable</span></button>
<button>Wrap this label normally</button>
<button class="small-height">Wrap this label into a clipped second line</button>
<div role="button" class="scroller">private-static-user-scrollable</div>
<button aria-label="Icon"><span class="icon" aria-hidden="true"></span></button>
""")
        spill, ellipsis, vertical = results["buttonLabelOverflow"]
        for finding, axis, clipped in [(spill, "x", False), (ellipsis, "x", True), (vertical, "y", True)]:
            overflow, = finding["overflow"]
            self.assertEqual(overflow["axis"], axis)
            self.assertEqual(overflow["clipped"], clipped)
            self.assertGreater(overflow["excess"], 10)
        self.assertNotEqual(ellipsis["selector"], ellipsis["overflow"][0]["boundarySelector"])
        self.assertEqual(results["truncatedText"], [])
        self.assertEqual(results["componentOverflow"], [])
        self.assertEqual(results["fixedSizeContentOverflow"], [])

    def test_fixed_cta_requires_obstruction_at_every_usable_scroll_position(self):
        fixture = """
<style>
  body { margin: 0; font: 16px/24px sans-serif; }
  main { padding-bottom: RESERVE; }
  p { margin: 0; }
  aside { position: fixed; inset: auto 0 0; height: 64px; background: PAINT; z-index: STACK; }
  aside button { margin: 12px; }
  main button { display: block; height: 32px; margin-left: 120px; }
</style>
<main>
  <div style="height: 380px"></div>
  <p>private-static-scrollable-content</p>
  <div style="height: 230px"></div>
  <button>private-static-end-content</button>
</main>
<aside><button>Continue</button></aside>
"""
        def render(reserve="0", paint="white", stack="2"):
            return fixture.replace("RESERVE", reserve).replace("PAINT", paint).replace("STACK", stack)

        obstructed, = self.measure(render())["fixedCtaObstruction"]
        self.assertEqual(obstructed["coveredCount"], 1)
        covered, = obstructed["covered"]
        self.assertEqual(covered["minimumOverlapHeight"], 32)
        self.assertEqual(covered["kind"], "control")
        self.assertFalse(covered["currentlyCovered"])
        for passing in [render(reserve="64px"), render(paint="transparent"), render(stack="-1")]:
            with self.subTest(passing=passing):
                self.assertEqual(self.measure(passing)["fixedCtaObstruction"], [])

        nav = self.measure(render().replace("<aside>", '<aside role="navigation">'))
        self.assertEqual(nav["fixedCtaObstruction"], [])
        self.assertEqual(len(nav["fixedBottomNavigation"]), 1)

    def test_fixed_cta_can_obscure_text_in_an_independent_scrollport(self):
        fixture = """
<style>
  body { margin: 0; font: 16px/24px sans-serif; }
  section { height: 420px; overflow: auto; }
  p { margin: 0; padding-bottom: RESERVE; }
  button { position: fixed; bottom: 0; right: 0; width: 175px; height: 50px; background: white; }
</style>
<section><div style="height: 650px"></div><p style="text-align: right">End notes</p></section>
<button>Continue</button>
"""
        obstruction, = self.measure(fixture.replace("RESERVE", "0"))["fixedCtaObstruction"]
        covered, = obstruction["covered"]
        self.assertEqual(covered["kind"], "text")
        self.assertIsNotNone(covered["scrollRegionSelector"])
        self.assertEqual(self.measure(fixture.replace("RESERVE", "50px"))["fixedCtaObstruction"], [])

    def test_decorative_underlines_measure_a_single_visible_line(self):
        results = self.measure("""
<style>
  div { font: 16px/24px monospace; }
  a, h2, .label { display: block; position: relative; width: max-content; margin: 8px 0;
    color: black; font: inherit; text-decoration: none; }
  .mismatch::after, .matched::after, .accent::after { content: ""; position: absolute;
    top: 100%; left: 0; height: 2px; background: black; }
  .mismatch::after { width: 160px; }
  .matched::after { width: 100%; }
  .accent::after { width: 16px; }
  .native { text-decoration: underline; }
  .multiline { width: 70px; }
  .strip { position: absolute; top: 100%; left: 0; width: 55px; height: 2px; background: black; }
  .border { width: 160px; border-bottom: 2px solid black; }
</style>
<div>
  <a href="#" class="mismatch"><span>Open notes</span></a>
  <a href="#" class="matched">Matched</a>
  <a href="#" class="native mismatch">Native</a>
  <h2 class="accent">Section heading</h2>
  <h2 class="mismatch multiline">Multiline heading</h2>
  <nav><a href="#" class="mismatch" aria-current="page">Active</a></nav>
  <span class="label" data-underline>Order notes<i class="strip" aria-hidden="true"></i></span>
  <a href="#" class="border" data-underline>Invoices</a>
</div>
""")
        pseudo, element, border = results["decorativeUnderlineMismatch"]
        self.assertEqual([pseudo["source"], element["source"], border["source"]], ["::after", "element", "border-bottom"])
        self.assertEqual(pseudo["underlineWidth"], 160)
        self.assertGreater(pseudo["delta"], 20)
        self.assertEqual(element["underlineWidth"], 55)
        self.assertLess(element["delta"], -20)
        self.assertIn("underlineSelector", element)
        self.assertGreater(border["delta"], 20)


if __name__ == "__main__":
    unittest.main()
