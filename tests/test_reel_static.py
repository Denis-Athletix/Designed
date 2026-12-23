"""Browser regressions for input labels, row actions, and popup hit testing."""

import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "designed" / "scripts" / "measure-web.cjs"


class StaticSignalsTests(unittest.TestCase):
    def measure(self, html):
        with TemporaryDirectory() as directory:
            fixture = Path(directory) / "fixture.html"
            fixture.write_text("<!doctype html><title>private-reel-title</title>" + html, encoding="utf-8")
            executable = os.environ.get("DESIGNED_CHROMIUM_EXECUTABLE")
            browser_option = ["--executable", executable] if executable else []
            result = subprocess.run(
                ["node", RUNNER, *browser_option, fixture, "--sizes", "380x420"],
                cwd=ROOT, capture_output=True, text=True, timeout=90,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn(directory, result.stdout)
            self.assertNotIn("private-reel-", result.stdout)
            return json.loads(result.stdout)["runs"][0]["reviewSignals"]

    def test_floating_label_requires_populated_value_and_intersecting_ink(self):
        signals = self.measure("""
<style>
  .field { position: relative; margin-bottom: 15px; }
  input { box-sizing: border-box; height: 40px; padding: 6px 14px;
          font: 18px Arial, sans-serif; width: 240px; }
  label { font: 16px Arial, sans-serif; position: absolute; top: 11px; left: 17px; }
  .above label { top: -8px; }
  .far label { left: 140px; }
</style>
<div class="field">
  <input id="private-reel-bad"><label for="private-reel-bad"><span>Address</span></label>
</div>
<div class="field above">
  <input id="private-reel-good" value="private-reel-value"><label for="private-reel-good">Address</label>
</div>
<div class="field far">
  <input id="private-reel-far" value="34"><label for="private-reel-far">Short code</label>
</div>
<div class="field">
  <input id="private-reel-empty" placeholder="private-reel-hint">
  <label for="private-reel-empty">Address</label>
</div>
<script>
  document.querySelector("input").value = "private-reel-value";
  document.querySelector("input").focus();
</script>
""")
        overlap, = signals["floatingLabelOverlap"]
        self.assertGreater(overlap["overlapWidth"], 20)
        self.assertGreater(overlap["overlapHeight"], 6)
        self.assertNotEqual(overlap["selector"], overlap["labelSelector"])

    def test_row_action_checks_horizontal_escape_and_skips_independent_scroll(self):
        signals = self.measure("""
<style>
  article { display: flex; align-items: center; width: 153px; margin-bottom: 10px; white-space: nowrap; }
  .record-title { flex: 0 0 132px; }
  button { flex: 0 0 48px; }
  .fitting .record-title { flex-basis: 105px; }
  .scrolling { overflow-x: auto; }
  .positioned { position: relative; }
  .outside-record { position: absolute; inset-inline-start: 136px; }
</style>
<article><span class="record-title">private-reel-entry</span><button>Edit</button></article>
<article class="fitting"><span class="record-title">Record</span><button>Edit</button></article>
<article class="scrolling"><span class="record-title">Record</span><button>Edit</button></article>
<article class="positioned"><span class="record-title">Record</span>
  <button class="outside-record" style="width: 48px">Open</button>
</article>
<article class="positioned"><span class="record-title">Record</span>
  <div role="menu" class="outside-record"><button>Open</button></div>
</article>
<div role="row"><span>Unconstrained</span><button>Open</button></div>
""")
        overflow, positioned = signals["rowActionOverflow"]
        self.assertEqual(overflow["outsideLeft"], 0)
        self.assertEqual(overflow["outsideRight"], 27)
        self.assertNotEqual(overflow["selector"], overflow["actionSelector"])
        self.assertEqual(positioned["outsideRight"], 31)

    def test_expanded_menu_requires_foreign_hit_target_in_front_of_action(self):
        signals = self.measure("""
<style>
  body { margin: 0; }
  .fixture { position: relative; height: 75px; }
  .menu { position: absolute; top: 20px; left: 10px; z-index: 1; }
  .action { display: block; width: 100px; height: 25px; }
  .overlay { position: absolute; top: 20px; left: 60px; width: 60px; height: 25px;
             z-index: 2; background: white; }
  .behind { z-index: 0; }
  .click-through { pointer-events: none; }
</style>
<div class="fixture">
  <button aria-expanded="true" aria-controls="private-reel-menu">Options</button>
  <div class="menu" id="private-reel-menu"><button class="action">Edit</button></div>
  <div class="overlay">private-reel-layer</div>
</div>
<div class="fixture">
  <div class="menu" role="menu"><button class="action" role="menuitem">Edit</button></div>
  <div class="overlay behind"></div>
</div>
<div class="fixture">
  <div class="menu" role="menu"><button class="action" role="menuitem">Edit</button></div>
  <div class="overlay click-through"></div>
</div>
<div class="fixture">
  <div class="menu" role="menu" hidden><button class="action" role="menuitem">Edit</button></div>
  <div class="overlay"></div>
</div>
<div class="fixture">
  <button aria-expanded="false" aria-controls="private-reel-collapsed">Options</button>
  <div class="menu" id="private-reel-collapsed"><button class="action">Edit</button></div>
  <div class="overlay"></div>
</div>
""")
        obstruction, = signals["expandedMenuObstruction"]
        self.assertEqual(obstruction["sampleCount"], 5)
        self.assertEqual(obstruction["blockedCount"], 3)
        self.assertEqual(len(obstruction["blockerSelectors"]), 1)
        self.assertNotEqual(obstruction["selector"], obstruction["actionSelector"])


if __name__ == "__main__":
    unittest.main()
